"""Public offer research. Nothing here confers permission or changes contact routing."""
from collections import Counter
import re

from .. import deals, ledger
from ..eligibility import suppressed
from . import signals

# Keep the source of the discovery separate from the contents of the paid offer.
# One origin per experiment, fixed when the source is reviewed.
CHANNELS = {
    "direct": "Direct licensing",
    "upgrade": "Paid source upgrade",
    "project": "Teaching project",
    "store": "Second storefront",
    "updates": "Source updates",
    "archive": "Paid archive",
}
CUES = {
    "direct": r"licen[cs](?:e|ing)|white[ -]label|reskin|source pricing|game catalog",
    "upgrade": r"supporter (?:edition|pack)|source (?:tier|upgrade|dlc)|if you pay|source code add.on",
    "project": r"tutorial|course project|project files|learning project|teaching pack|full project|membership",
    "store": r"cross.store|second storefront|steam (?:edition|release|early access)",
    "updates": r"source (?:code )?updates?|project updates?|update[ds]? (?:the )?source|versioned project",
    "archive": r"archive[ds]?|source collection|legacy project",
    "art": r"unused art|asset pack|sprite pack|production art",
    "prototype": r"prototype bundle|prototype collection",
    "research": r"research (?:collaboration|partnership)|offline research|research sandbox",
    "kit": r"development kit|mod kit|free dlc",
    "inquiry": r"business inquiries|licensing desk|licensing form|licensing contact",
    "terms": r"discuss (?:other uses|terms)|custom terms|separate terms|other uses by request|extended licen[cs]e|custom licen[cs]ing",
}
PATTERNS = {k:re.compile(r"\b(?:" + v + r")\b", re.I) for k,v in CUES.items()}
CAUTION = re.compile(r"\b(?:no[-_ ]?ai|non[-_ ]?commercial|education(?:al)? only|personal use|"
                     r"all rights reserved|forbidden|without permission|excluded|withdrawn|unlicensed|"
                     r"disallow(?:ed)?|banned|restricted|excludes?|opted out|prohibits?|forbids?|"
                     r"study only)\b",re.I)
PRICED = re.compile(r"\b(?:paid|priced|price|purchase|buy|fee|minimum payment|for sale)\b", re.I)
VISUAL = re.compile(r"\b(?:art|artwork|sprites?|textures?|animations?|models?|meshes|graphics|paintings?)\b", re.I)
FIELDS = {"channel", "game", "first_party", "reviewed", "playable_title", "paid_source", "visual_files",
          "project_maintenance", "terms"}
QUESTIONS = {
    "direct": "Check which catalog title has a separately priced evaluation option and an art inventory.",
    "upgrade": "Separate the price of the project files from the base game and any supporter extras.",
    "project": "Find the teaching build, corresponding playable title and list of excluded third-party files.",
    "store": "Match the other storefront’s publisher, title, platform and project revision.",
    "updates": "Check whether source, artwork and the playable release share a revision.",
    "archive": "Confirm buildability and whether the seller invites a separate discussion of other uses.",
}


def inspect(row, as_of=None):
    """Suggest where to research. Only one current, reviewed, title-specific offer can enter a comparison."""
    hints, eligible = set(), []
    def result(status, reason, channel=None, discussion=False):
        return dict(status=status, reason=reason, hints=sorted(hints), channel=channel,
                    other_uses_invited=discussion, research_only=True, sending_enabled=False, rights_granted=False)

    if suppressed(row):
        return result("hold", "Check suppression before researching an offer.")
    if row.get("shared_publisher") or row.get("merged_rows"):
        return result("hold", "Resolve overlapping companies or titles.")
    if row.get("simulation") or row.get("synthetic") or row.get("namespace","operator") != "operator":
        return result("hold", "Exclude public research examples and simulations from operator decisions.")
    pages, invitation = set(), False
    for source in row.get("sources", []):
        if not isinstance(source, dict):
            return result("hold", "Invalid citation.")
        label = source.get("label")
        tagged = "offer" in source
        if isinstance(label, str) and (CAUTION.search(label) or ledger.DANGER.search(label.replace("’","'"))):
            return result("hold", "Resolve an explicit caveat or unsafe label.")
        # No joining terms, dates, pricing, code or art across sources.
        clean, skipped = signals.sources({"sources":[source]}, as_of)
        if (not clean or skipped or len(label) > 500 or "#" in source["url"]
                or source.get("simulation") or source.get("synthetic")
                or source.get("namespace", "operator") != "operator"
                or ledger.CONTACT.search(source["url"])):
            if tagged:
                return result("hold", "Invalid or excluded offer citation.")
            continue
        hints.update(k for k,p in PATTERNS.items() if p.search(label))
        if not tagged:
            continue
        item = source["offer"]
        page = ledger.page_key(source["url"])
        if (page in pages or not isinstance(item, dict) or set(item) != FIELDS
                or item["channel"] not in CHANNELS or not row.get("game")
                or item["game"] != row["game"] or item["reviewed"] is not True
                or item["first_party"] is not True or item["terms"] not in ("unknown","discussion")
                or any(type(item[k]) is not bool for k in ("paid_source","visual_files","playable_title","project_maintenance"))
                or (item["channel"] == "updates" and not item["project_maintenance"])
                or not clean[page]["fresh"]):
            return result("hold", "Check the title, source date, restrictions and human offer review.")
        pages.add(page)
        invitation |= item["terms"] == "discussion"
        if item["paid_source"] and item["visual_files"] and item["playable_title"]:
            if (row.get("suppressed") is not False or "code" not in clean[page]["fresh"]
                    or not PRICED.search(label) or not VISUAL.search(label)
                    or re.search(r"\b(?:free|donation|optional payment|pay what you want)\b", label, re.I)):
                return result("hold", "Verify suppression and the paid code and named visuals together.")
            eligible.append((item["channel"], item["terms"] == "discussion", item["project_maintenance"]))
    if len(eligible) > 1:
        return result("hold", "Preselect one discovery channel before comparing offers.")
    if eligible:
        channel, discussion, maintenance = eligible[0]
        return {**result("review", QUESTIONS[channel], channel, discussion), "project_maintenance":maintenance}
    if invitation:
        return result("discovery", "Other terms invited. Verify an exact paid code and visual package.", discussion=True)
    return result("discovery", "Identify a priced project with specific visuals in the same offer.")


def select(queue, candidate, arm):
    """Keep the existing ranking within each route. Never supply an alternative when a gate fails."""
    if candidate not in tuple(CHANNELS)[1:] or arm not in ("standard", "guided"):
        raise ValueError("Choose one discovery channel against direct licensing.")
    first = {}
    for row in queue:
        info = inspect(row)
        if (info["status"] == "review" and row["routing"]["status"] == "unverified"
                and row.get("contact_reviewed") is True and row.get("sources_permitted") is True):
            first.setdefault(info["channel"], row)
    if "direct" not in first or candidate not in first:
        raise ValueError("Need distinct reviewed direct and alternative offers on the shortlist.")
    for key in ("domain", "recipient_ref", "legal_entity"):
        identities = {str(first[k].get(key) or "").strip().casefold() for k in ("direct", candidate)}
        if "" in identities or len(identities) != 2:
            raise ValueError("Resolve missing or overlapping company and recipient references.")
    return first["direct" if arm == "standard" else candidate]


def screen(research):
    """Hand-coded page audit only. No sale, training outcome or permission labels."""
    if research.get("namespace") != "public_research":
        raise ValueError("Expected the public page audit.")
    seen, summary = set(), {}
    for group, block in research["panels"].items():
        counts = Counter()
        for row in block["cases"]:
            page = ledger.page_key(row["url"])
            if (page in seen or not deals._host(row["url"]) or ledger.GITHUB.search(row["url"])
                    or row["offer"] not in ("named","generic","code","unclear")
                    or row["kind"] not in ("title","template","component","catalog","other")):
                raise ValueError("Verify the page and classifications in the public audit.")
            seen.add(page)
            counts["listings"] += 1
            counts["indexed_only"] += int(row.get("indexed_only", False))
            counts["paid_source"] += row["offer"] != "unclear"
            counts["with_assets"] += row["offer"] in ("generic","named")
            counts["named_visuals"] += row["offer"] == "named"
            counts["scope_invite"] += row.get("scope") == "invitation"
            counts["scope_options"] += row.get("scope") in ("menu", "invitation")
            counts["maintenance"] += bool(row.get("maintenance"))
            counts["maintained_pair"] += bool(row.get("maintenance")) and row["offer"] == "named"
            counts["maintained_title"] += bool(row.get("maintenance")) and row["offer"] == "named" and row["kind"] == "title"
            counts["title_with_assets"] += row["kind"] == "title" and row["offer"] in ("generic","named")
            counts["title_with_visuals"] += row["kind"] == "title" and row["offer"] == "named"
        summary[group] = dict(counts)
    return summary
