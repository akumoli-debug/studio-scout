"""Local research decisions. No network requests, delivery, negotiation or outreach."""

from collections import defaultdict
from html.parser import HTMLParser
import math
import re
import unicodedata
from urllib.parse import urlsplit
from datetime import date

from . import clock, offers
from .eligibility import suppressed

# These rank the available evidence. They never represent conversion probabilities.
WEIGHTS = {
    "catalog": 25, "code": 16, "art": 14, "contact": 15,
    "licensing": 18, "independent": 5, "evidence": 7,
}
_STORES = {"store.steampowered.com": "Steam", "store.epicgames.com": "Epic"}
_EMAIL = re.compile(r"[a-zA-Z0-9._%+\-]+@(?:[a-zA-Z0-9\-]+\.)+[a-zA-Z]{2,}")
_BUSINESS = ("licensing", "licenses", "business", "bizdev", "partnerships",
             "commercial", "sales", "contact", "hello", "info")


def _company(value):
    text = unicodedata.normalize("NFKC", str(value or "")).casefold()
    text = re.sub(r"[^\w]+", " ", text.replace("&", " and ")).strip()
    text = re.sub(r"(?:\s+(?:incorporated|inc|llc|limited|ltd|corp|corporation|gmbh|plc))+$", "", text)
    return text.replace(" ", "")


def _host(url):
    if not isinstance(url, str) or re.search(r"[\s\\\x00-\x1f]", url):
        return ""
    try:
        p = urlsplit(url)
        if p.scheme != "https" or p.username is not None or p.port not in (None, 443):
            return ""
        host = (p.hostname or "").casefold().removeprefix("www.")
        return host if re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}", host) else ""
    except ValueError:
        return ""


def _links(row):
    return {s["url"] for s in row.get("sources", [])
            if isinstance(s, dict) and _host(s.get("url"))}


def route(row: dict) -> dict:
    """Check the structure of a public route. A human must verify actual authority."""
    contact = str(row.get("contact") or "").strip()
    page = str(row.get("source_contact") or "").strip()
    host = _host(page)
    status = "hold"
    if suppressed(row):
        reason = "Resolve suppression and permission before considering this route."
        contact = ""
    elif not contact or not host or page not in _links(row):
        reason = "Find a contact on a cited, official HTTPS page."
    elif host in _STORES:
        reason = "Find the studio’s own business page beyond the store."
    elif row.get("official_url") and _host(row["official_url"]) != host:
        reason = "Contact page and stated studio site differ. Check ownership."
    elif _EMAIL.fullmatch(contact):
        if contact.rsplit("@", 1)[1].lower() != host:
            reason = "Inbox and cited page use different domains. Verify the published alias manually."
        elif contact.split("@")[0].casefold() in ("press", "careers", "privacy", "jobs", "support"):
            reason = "Look for a business or licensing route outside this department."
        else:
            status = "unverified"
            reason = "Cited domain matches. Verify the public inbox and ask who can sign."
    elif contact == page:
        status = "unverified"
        reason = "Cited contact page. Check the form and ask for a licensing decision-maker."
    else:
        reason = "The contact is malformed or points outside its cited page."
    return dict(person=row.get("person", ""), role=row.get("role", ""), contact=contact,
                source_url=page, status=status, reason=reason)


def _signals(row, shared):
    lookup = " ".join([str(row.get(k, "")) for k in ("signal", "why", "route")] +
                      [s.get("label", "") for s in row.get("sources", [])]).casefold()
    licensing = lookup + " " + str(row.get("role", "")).casefold()
    publisher = _company(row.get("publisher"))
    studio = _company(row.get("studio"))
    return {
        "catalog": float(row.get("route", "").casefold() in ("direct catalog", "catalog")),
        "code": float(bool(re.search(r"\b(code|source|engine|scripts?)\b", lookup))),
        "art": float(bool(re.search(r"\b(graphics|art|artwork|assets?|sprites?|texture|animation|models?)\b", lookup))),
        "contact": float(route(row)["status"] == "unverified"),
        "licensing": float(bool(re.search(r"\blicen[cs](?:e|ing|es|ed)\b", licensing))),
        "independent": 0.0 if shared else (float(publisher == studio) if publisher else 0.5),
        "evidence": min(1.0, len(_links(row)) / 3),
    }


def priority(features, scoring):
    """Use the same rounded queue score in scouting and held-out ranking checks."""
    points = {k: (v * features[k] if v >= 0 else -v * (1 - features[k]))
              for k, v in scoring.items()}
    scale = sum(abs(v) for v in scoring.values())
    return round(100 * sum(points.values()) / scale, 2), points


def source(studios: list[dict], weights: dict | None = None, *, profile=None) -> list[dict]:
    """Score evidence, group aliases or known entities, and flag shared publishers."""
    brief = offers.load(profile)
    scoring = {**WEIGHTS, **(weights or {})}
    if set(scoring) - set(WEIGHTS):
        raise ValueError("Unknown scoring feature")
    if not all(math.isfinite(v) for v in scoring.values()):
        raise ValueError("Nonfinite score weight")
    scale = sum(abs(v) for v in scoring.values())
    if not scale or not math.isfinite(scale):
        raise ValueError("Use at least one nonzero finite weight")
    if brief["id"] != offers.LEGACY:
        # A learned catalog premium cannot override a studio exclusion or add
        # credit for source code to an artwork-only brief (and vice versa).
        for feature in ("catalog", "art", "code"):
            if feature not in brief["required_kinds"]:
                scoring[feature] = 0
        if not any(scoring.values()):
            scoring["evidence"] = WEIGHTS["evidence"]

    # Union aliases and explicitly identified counterparties. Never infer a legal
    # merger from storefront publisher overlap alone.
    parents = {}

    def find(key):
        while parents.setdefault(key, key) != key:
            parents[key] = parents[parents[key]]
            key = parents[key]
        return key

    records = []
    for row in studios:
        primary = _company(row.get("studio"))
        if not primary:
            raise ValueError("Supply a named studio")
        aliases = row.get("studio_aliases") or []
        if not isinstance(aliases, list):
            raise ValueError("studio_aliases must be a list")
        for alias in [row.get("legal_entity")] + aliases:
            if other := _company(alias):
                parents[find(other)] = find(primary)
        records.append((primary, row))
    publishers = defaultdict(set)
    for key, row in records:
        if publisher := _company(row.get("publisher")):
            publishers[find(publisher)].add(find(key))
    groups = defaultdict(list)
    for key, row in records:
        publisher = _company(row.get("publisher"))
        shared = bool(publisher and len(publishers[find(publisher)]) > 1)
        f = _signals(row, shared)
        score, points = priority(f, scoring)
        contributors = sorted((k for k, x in points.items() if x > 0),
                              key=lambda k: -points[k])[:3]
        phrases = {"catalog": "commercial catalog", "code": "code mentioned",
                   "art": "visual files mentioned", "licensing": "licensing language",
                   "contact": "cited contact route", "independent": "publisher check",
                   "evidence": "source coverage"}
        factors = [phrases[k] if scoring[k] > 0 else "discounted " + k for k in contributors]
        reasons = "Ranked by " + ", ".join(factors) if factors else "Weak evidence"
        if shared:
            reasons += ". Shared publisher, verify contracting parties"
        if not f["contact"]:
            reasons += ". Contact needs manual review"
        record = dict(row, features=f, priority_score=score,
                      shared_publisher=shared, rationale=reasons + ".")
        if brief["id"] != offers.LEGACY:
            excluded = offers.exclusion(row, profile)
            record["profile_exclusion"] = excluded
            if excluded:
                record.update(priority_score=0, rationale=excluded)
            elif brief["id"] in offers.STUDIO_PROFILES:
                record["fit_points"] = offers.fit_points(row, profile)
                fit_limit = 15 + 2 * len(offers.ownership(profile))
                record["priority_score"] = round(score * ((100-fit_limit)/100) + record["fit_points"], 2)
                record["rationale"] += f" Reviewed studio fit contributes {record['fit_points']} of {fit_limit} points."
        groups[find(key)].append(record)
    results = []
    for rows in groups.values():
        winner = max(rows, key=lambda r: (not r.get("profile_exclusion"), r["priority_score"]))
        if any(suppressed(r) for r in rows):
            # Merging a second title must never discard a recorded veto.
            winner["suppressed"] = True
        winner["matched_titles"] = sorted({r["game"] for r in rows if r.get("game")})
        winner["merged_rows"] = len(rows) - 1
        if any(r["shared_publisher"] for r in rows) and not winner["shared_publisher"]:
            winner["shared_publisher"] = True
            winner["rationale"] += " Another title shares a publisher."
        results.append(winner)
    return sorted(results, key=lambda r: (bool(r.get("profile_exclusion")), -r["priority_score"], r["studio"].casefold()))


_GATES = {
    "authority": "Verify the legal entity and authority to sign.",
    "executed": "Obtain an executed agreement covering this package.",
    "third_party": "Clear or exclude third-party files and obtain required publisher approvals.",
    "access": "Document recipients, access limits, retention and deletion.",
    "automated_use": "Confirm the proposed automated use is expressly covered.",
    "commercial_terms": "Agree on price, acceptance, correction and payment milestones.",
}
_KINDS = {"code", "art", "layout", "trace"}
_USES = {"evaluation", "training", "client_transfer"}
_DEMO_RECIPIENT = "Example internal team"
_LABEL = offers.LABELS


def sample_manifest(row: dict | None = None) -> dict:
    """Fictitious references chosen to make the offline tests deterministic."""
    row = row or {"studio": "Example Studio", "game": "Test Puzzle"}
    return {
        "simulation": True, "studio": row["studio"], "game": row["game"],
        "legal_entity": row.get("legal_entity") or (row["studio"] + " (fictional entity)"),
        "signer": "Fictional representative", "authority_ref": "DEMO-BOARD-1",
        "agreement_id": "SYNTHETIC-001", "recipient": _DEMO_RECIPIENT,
        "agreement_expires": "2099-03-24", "uses": ["evaluation"],
        **dict.fromkeys(_GATES, True),
        "approvals": {k: {"status": "approved", "reference": "DEMO-" + k.upper()}
                      for k in ("publisher", "contractor")},
        "dependencies": [{"name": "Optional music", "status": "excluded", "reference": "DEMO-OMIT-01"}],
        "files": [{"id": "fixture-" + k, "kind": k, "uses": ["evaluation"],
                   "evidence_ref": "SCHEDULE-1/" + k, "expires": "2099-03-24",
                   "cleared": True, "revision": "demo-r1"} for k in sorted(_KINDS)],
    }


def _present(value):
    return isinstance(value, str) and bool(value.strip())


def _current(value, as_of):
    try:
        return date.fromisoformat(value) >= as_of
    except (TypeError, ValueError):
        return False


def buyer_scope_valid(scope, use, *, limited=False, profile=None):
    """Validate an independently supplied buyer brief, separate from the seller's manifest."""
    fields = {"request_ref", "recipient", "buyer_role", "use", "access", "duration_days"}
    if not isinstance(scope, dict) or set(scope) != fields:
        return False
    name = scope["recipient"]
    if (not _present(name) or name != name.strip() or len(name) > 180
            or re.search(r"[\x00-\x1f@<>]", name)
            or name.casefold() in ("unknown", "none", "pending", "replace", "placeholder")
            or not offers.reviewed_ref(scope["request_ref"])
            or not isinstance(use, str) or use not in _USES or scope["use"] != use
            or scope["buyer_role"] not in ("direct_licensee", "referral_only", "not_involved")
            or scope["access"] != "recipient_only"
            or type(scope["duration_days"]) is not int or scope["duration_days"] <= 0):
        return False
    brief = offers.load(profile)
    return ((brief["id"] != offers.PILOT or scope["buyer_role"] == "direct_licensee")
            and scope["access"] == brief["access"] and use in brief["allowed_uses"]
            and brief["min_days"] <= scope["duration_days"] <= brief["max_days"])


def matches_buyer(row, manifest, use, *, profile=None):
    scope = row.get("buyer_scope")
    if manifest.get("simulation") is True and scope is None and profile != offers.PILOT:
        # Keep the generic, explicitly synthetic rights drill. A named profile
        # always constrains the use, including when rehearsed with test data.
        return (manifest.get("recipient") == _DEMO_RECIPIENT
                and (profile is None or use in offers.load(profile)["allowed_uses"]))
    return (type(manifest.get("simulation")) is bool and buyer_scope_valid(scope, use, profile=profile)
            and manifest.get("buyer_scope") == scope and manifest.get("recipient") == scope["recipient"]
            and manifest.get("uses") == [use])


def rights(row: dict, manifest: dict | None = None, use="evaluation", *, as_of=None, profile=None) -> dict:
    """Review operator assertions only. No approval state, transfer or purchase."""
    at = as_of or clock.today()
    if profile is None and row.get("offer") in offers.IDS:
        profile = row["offer"]
    brief = offers.load(profile)
    required = set(brief["required_kinds"])
    m = manifest if isinstance(manifest, dict) else {}
    issues = []
    def missing(condition, detail, question):
        if condition:
            issues.append((detail, question))
    missing(not isinstance(use, str) or use not in _USES,
            "Undefined use.", "What use is being requested?")
    missing(row.get("offer") in offers.IDS and row["offer"] != brief["id"]
            or "offer" in m and m["offer"] != brief["id"],
            "Offer mismatch.", "Which brief covers the package?")
    missing(bool(offers.exclusion(row,profile)), "Excluded for this offer.", "Which product is in scope?")
    if brief["id"] in offers.STUDIO_PROFILES and m.get("simulation") is not True:
        missing(not offers.reviewed_ref(row.get("profile_fit_ref")), "Missing reviewed studio fit.",
                "Which review confirms the studio controls the required records?")
    if brief["id"] == offers.PILOT:
        pilot = m.get("pilot_review")
        missing(m.get("offer") != offers.PILOT or not isinstance(pilot, dict)
                or set(pilot) != {"linked_fixes", "studio_owned", "attachment_free", "single_snapshot", "review_ref", "quote_ref"}
                or type(pilot.get("linked_fixes")) is not int or pilot["linked_fixes"] <= 0
                or any(pilot.get(field) is not True for field in ("studio_owned", "attachment_free", "single_snapshot"))
                or not offers.reviewed_ref(pilot.get("review_ref")) or not offers.reviewed_ref(pilot.get("quote_ref"))
                or pilot["review_ref"] == pilot["quote_ref"] or bool(m.get("attachments")),
                "Missing or inconsistent pilot review.",
                "Which review covers the licensed count, studio ownership and attachment-free snapshot?")
    if brief["privacy_required"] and m.get("simulation") is not True:
        privacy = m.get("privacy_review")
        missing(not isinstance(privacy, dict) or privacy.get("approved") is not True
                or not all(offers.reviewed_ref(privacy.get(k)) for k in ("redaction_ref","lawful_basis_ref")),
                "Missing privacy review.", "Which human review covers redaction and lawful basis?")
    missing(any(not _present(row.get(k)) or row[k] != m.get(k) for k in ("studio", "game")),
            "Check the studio and game.", "Can you identify the studio and title on the file schedule?")
    missing(not _present(m.get("legal_entity")) or (row.get("legal_entity") and m.get("legal_entity") != row["legal_entity"]),
            "Unconfirmed contracting entity.", "Which legal entity controls this package?")
    missing(not _present(m.get("signer")) or not _present(m.get("authority_ref")) or m.get("authority") is not True,
            _GATES["authority"], "Who can sign for the entity, and what documents that authority?")
    missing(not all(_present(m.get(k)) for k in ("agreement_id", "recipient")) or m.get("executed") is not True,
            _GATES["executed"], "Which signed agreement names this recipient?")
    if m:
        missing(not matches_buyer(row, m, use, profile=profile), "Recipient or permitted use differs from the buyer brief.",
                "Can the reviewer match the buyer, role, access and use to a separate request?")
    missing(not _current(m.get("agreement_expires"), at),
            "Agreement date missing, invalid or expired.", "Can you provide the current agreement term?")
    missing(not isinstance(m.get("uses"), list) or use not in m["uses"],
            "Use absent from the overall license.", "Which clause covers " + str(use).replace("_"," ") + "?")
    followups = {"third_party":"Which third-party files or restrictions remain?",
                 "access":"What are the access and deletion terms?",
                 "automated_use":"Does the agreement cover automated processing?",
                 "commercial_terms":"What fee and acceptance terms apply?"}
    for key, question in followups.items():
        missing(m.get(key) is not True, _GATES[key], question)
    approvals = m.get("approvals")
    for role in ("publisher","contractor"):
        record = approvals.get(role) if isinstance(approvals,dict) else None
        missing(not isinstance(record,dict) or record.get("status") not in ("approved","not_applicable") or not _present(record.get("reference")),
                "Missing " + role + " decision.", f"What documents the {role}’s clearance or exemption?")
    deps = m.get("dependencies")
    missing(not isinstance(deps,list),"Dependency inventory missing.","Which dependencies are included or excluded?")
    for dep in deps if isinstance(deps,list) else []:
        missing(not isinstance(dep,dict) or not _present(dep.get("name")) or not _present(dep.get("reference"))
                or (dep.get("status") != "excluded" and (dep.get("status") != "cleared" or
                    not isinstance(dep.get("uses"),list) or use not in dep["uses"] or not _current(dep.get("expires"),at))),
                "Unresolved dependency.", "Can you document clearance or remove the dependency?")
    files = m.get("files")
    present, identifiers, revisions = set(),set(),set()
    missing(not isinstance(files,list) or not files, "No file inventory.", "Can you send a list of files without the files themselves?")
    for f in files if isinstance(files,list) else []:
        if not isinstance(f,dict) or not _present(f.get("kind")):
            issues.append(("Unidentified file.", "What kind of file is this?"))
            continue
        kind = f["kind"]
        label = _LABEL.get(kind, "unlisted material")
        if brief["id"] == offers.PILOT:
            missing(bool(f.get("attachments")) or f.get("uses") != ["evaluation"],
                    "Pilot contains attachments or another use.", "Can you isolate one evaluation-only snapshot?")
        missing(kind not in required, "Unexpected file kind.", "Can you exclude material outside the buyer brief?")
        if m.get("simulation") is not True:
            missing(not isinstance(f.get("sha256"), str) or not re.fullmatch("[0-9a-f]{64}", f["sha256"]),
                    "Missing content digest.", f"Which SHA-256 digest identifies the reviewed {label}?")
        present.add(kind)
        if not _present(f.get("id")) or f["id"].strip() in identifiers:
            issues.append(("Invalid file identifier.", f"What is the unique ID for the {label}?"))
        else:
            identifiers.add(f["id"].strip())
        if not _present(f.get("revision")):
            issues.append(("Missing revision.", f"Which build contains the {label}?"))
        else:
            revisions.add(f["revision"].strip())
        missing(not _present(f.get("evidence_ref")) or f.get("cleared") is not True
                or not isinstance(f.get("uses"),list) or use not in f["uses"]
                or (m.get("simulation") is not True and f["uses"] != [use]),
                f"Missing grant for {label}.", f"Which grant covers the {label} for this use?")
        missing(not _current(f.get("expires"),at), f"Missing or expired grant for {label}.",
                f"When does the current {label} grant expire?")
    missing(len(revisions)>1, "Mismatched build revisions.", "Can you supply a schedule tied to one build revision?")
    for kind in sorted(required-present):
        issues.append(("Missing " + _LABEL[kind] + ".", "Can you identify the matching " + _LABEL[kind] + "?"))
    return {"status":"hold" if issues else "review", "blockers":[x for x,_ in issues],
            "simulation":bool(m.get("simulation")), "as_of": at.isoformat(),
            "next_step":issues[0][1] if issues else "Refer to legal and technical reviewers. No transfer or payment authorized."}


class _Content(HTMLParser):
    def __init__(self):
        super().__init__()
        self.blocks = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "noscript", "template"}:
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style", "noscript", "template"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.blocks.extend(s.strip() for s in data.splitlines() if s.strip())


def _visible(text):
    if not isinstance(text, str) or len(text) > 500_000:
        raise ValueError("Paste at most 500,000 characters of permitted public information")
    parser = _Content()
    parser.feed(text)
    parser.close()
    return parser.blocks


def import_listing(text, url, *, official_url="", official_text="", game="") -> dict:
    """Read user-supplied store metadata and optional official business copy locally."""
    host = _host(url)
    if host not in _STORES:
        raise ValueError("Supply an HTTPS Steam or Epic Games Store listing")
    blocks = _visible(text)

    def getfield(name):
        for i, line in enumerate(blocks):
            match = re.fullmatch(name + r"\s*(?::\s*(.*))?", line, re.I)
            if match:
                return (match.group(1) or (blocks[i + 1] if i + 1 < len(blocks) else "")).strip()
        return ""

    studio, publisher = getfield("developer"), getfield("publisher")
    game = (game or getfield("title") or getfield("game")).strip()
    if not game or not studio or studio.lower() in {"publisher", "publisher:"}:
        raise ValueError("Confirm a single developer and game title manually")
    sources = [{"label": _STORES[host], "url": url}]
    contact = ""
    if official_url or official_text:
        if not _host(official_url) or _host(official_url) in _STORES:
            raise ValueError("Supply a separate official business page")
        sources.append({"label": "Studio business page", "url": official_url})
        located = [email for line in _visible(official_text) for email in _EMAIL.findall(line)]
        for alias in _BUSINESS:
            found = [a for a in located if a.partition("@")[0].lower() == alias]
            if found:
                contact = found[0]
                break
    return dict(studio=studio, game=game, publisher=publisher, route=_STORES[host],
                contact=contact, role="Request licensing lead", person="",
                source_contact=official_url, official_url=official_url, sources=sources,
                signal="Store listing", risk="Verify developer, publisher, business route and rights for every file.")
