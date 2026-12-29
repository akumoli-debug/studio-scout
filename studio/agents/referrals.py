"""Turn reviewed public facts into scoping questions and introduction hypotheses.

Only controlled categories select words. Source prose is displayed as evidence, never
inserted in a suggested conversation. No facts confer a mandate, consent or authority.
"""
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import re

from .. import deals, eligibility
from ..licensing import agents

# First match wins. Each question asks for a count or a coverage check before files.
# Each constraint identifies when the proposed sample would be unusable.
CHECKS = (
    ("replay", "Playtest lead", "recorded test runs",
     "do any internal playtests include video, timed inputs and an exact build ID? A rough count would help.",
     "Use a single internal session to check the input clock before estimating volume.",
     "Stop if player data cannot be separated or the clocks do not align."),
    ("tickets", "QA producer", "resolved bugs",
     "does the team keep its own issue records? If so, how many link a change, a build and a passing retest?",
     "Take one patch and count staff-written reproductions with both build IDs.",
     "Exclude player submissions. Stop if the fix cannot be joined to the report."),
    ("tools", "Tools lead", "production records",
     "do your internal tools keep a history linking original assets to source revisions and shipped builds? If so, roughly how many?",
     "Check for internal version history first. Public modding tools alone cannot establish it.",
     "Stop if only community content survives or exports depend on restricted tools."),
    ("art", "Art production lead", "art revisions",
     "how many original assets have a version history linked to a build and an internal review?",
     "Compare two revisions of a single studio-authored asset using approved renders.",
     "Exclude outsourced layers until their grants and intended uses are confirmed."),
    ("code", "Release engineer", "source changes",
     "how many fixes link a studio-owned commit to a build and an internal test result?",
     "Count changes in one first-party module and exclude third-party dependencies.",
     "Stop if game code cannot be separated from restricted engine material."),
    ("qa", "Test lead", "test results",
     "how many staff test cases link a failing run to a fixed build and a passing run?",
     "Count comparable tests on two builds with the same inputs.",
     "Stop if the results belong to an outside tester without a documented grant."),
    ("port", "Platform producer", "release comparisons",
     "which releases have comparable test results for the original and ported builds?",
     "Check a single shared scene across builds. Keep platform tooling outside the sample.",
     "Stop if the original work and porting contributions cannot be separated."),
    ("archive", "Archive producer", "historical builds",
     "which years still have matching renders, issue records and source revisions?",
     "Ask the buyer whether comparisons without an executable would be useful.",
     "Stop if an executable is required and the old build cannot run."),
    ("patch", "Release producer", "patch history",
     "how many fixes from one update still have a ticket, source change and QA sign-off?",
     "Start with one change log and count fixes traceable to internal records.",
     "A public change log alone is insufficient. Stop without underlying records."),
    ("release", "Studio operations", "production history",
     "which systems and years cover the shipped build, original artwork and internal issues?",
     "Establish the employing entity, team size and ongoing title revenue first.",
     "Pause unless the studio can show it owns the relevant records."),
)

# Role, moment to verify, partner benefit, independent stop rule.
PARTNERS = {
    "publisher": ("Portfolio producer", "a scheduled catalog or rights review",
                  "Give each developer a one-page list of records it could license separately from distribution.",
                  "Stop if the label can only distribute the game and has no current introduction route."),
    "port": ("Porting producer", "a platform handover or compatibility review",
             "Offer a funded comparison of two releases without asking the porting team for client files.",
             "Stop if the original studio cannot opt in separately or platform restrictions prevent a comparison."),
    "qa": ("QA account lead", "a scheduled regression or post-release review",
           "Offer to fund a small retest using internal cases, with the studio choosing the scope.",
           "Stop without a current studio relationship and permission from both parties."),
    "tools": ("Developer relations lead", "an export or migration review",
              "Offer an opt-in compatibility check for studio-owned exports without requesting user lists.",
              "A tool installation alone is insufficient. Require a confirmed collaboration."),
    "fund": ("Portfolio operations lead", "a portfolio support meeting",
             "Give founders a private way to assess licensing revenue without disclosing holdings.",
             "Investment does not establish operational authority. Stop without founder opt-in."),
    "adviser": ("Licensing adviser", "a client-approved mandate review",
                "Offer a short comparison of permitted uses the client can review before negotiations.",
                "Stop for conflicts or a missing mandate."),
    "freelancer": ("Independent production lead", "a commissioned work handover",
                   "Provide a rights checklist the contractor can pass along without disclosing client work.",
                   "Stop without a referral mandate and both opt-ins. Do not ask for commissioned assets."),
}
FACTS = {c[0] for c in CHECKS} | {"sales", "staffing", "transfer"}
GUARDS = ("existing", "referred", "blocked_studios", "declined_partners")


# A partner can only pass a proposal along. A different studio must grant access.
INVITES = {
    "publisher": "At your next catalog review, could you offer the producer of {title} a private discussion about a paid AI evaluation, separate from distribution rights?",
    "qa": "Could your QA account lead check who commissioned testing on {title} and whether they would pass a paid AI retest proposal to the studio?",
    "port": "Could the producer who handled the {title} port offer the original studio a paid AI evaluation of two comparable builds?",
    "tools": "Would you offer the {title} team a paid AI evaluation of its own exports through an existing tools review?",
    "freelancer": "If your agreement allows it, could you pass a paid AI evaluation proposal to the producer of {title} without sharing any work?",
    "adviser": "If your mandate covers {title}, could you let the studio decide whether to discuss a paid AI evaluation?",
    "fund": "Could you invite the founders behind {title} to consider a paid AI evaluation of their own production records?",
}


@lru_cache(maxsize=1)
def unresolved():
    """Carry forward the original study's exclusions, without reading its approaches."""
    root = Path(__file__).resolve().parents[2] / "licensing/study"
    frame = json.loads((root/"frame.json").read_text(encoding="utf-8"))
    raw = json.loads((root/"evidence.json").read_text(encoding="utf-8"))["entries"]
    held = {r["id"] for r in raw if r.get("hold") or r.get("exclusion")
            or r["team"] in {"scope", "small"} or "release" not in r["flags"]}
    return {value for r in frame if r["id"] in held
            for value in (deals._company(r["studio"]), r["domain"])}


def check_name(text):
    if (not isinstance(text, str) or not text.strip() or len(text) > 140
            or re.search(r"[<>@\x00-\x1f]|://", text) or not deals._company(text)):
        raise ValueError("Expected a public company or product name.")
    return text.strip()


def identity(value):
    return deals._company(check_name(value))


def validate(pack):
    """No messages, rankings, permission assertions or outcomes accepted as inputs."""
    if not isinstance(pack, dict) or set(pack) != {"studio", "title", "domain", "facts", "links"}:
        raise ValueError("Expected a studio, title, domain, facts and links only.")
    check_name(pack["title"])
    company = identity(pack["studio"])
    host = pack["domain"]
    if not isinstance(host, str) or not host or deals._host("https://" + host) != host:
        raise ValueError("Use the canonical studio domain.")
    for group, kinds in (("facts", FACTS), ("links", PARTNERS)):
        if not isinstance(pack[group], list):
            raise ValueError("Expected a list of evidence records.")
        fields = {"detail", "kind", "url"} | ({"partner"} if group == "links" else set())
        for item in pack[group]:
            if not isinstance(item, dict) or not isinstance(item.get("kind"), str) or item["kind"] not in kinds:
                raise ValueError("Unknown evidence category.")
            if item["kind"] == "staffing" and "count" in item:
                if type(item["count"]) is not int or item["count"] < 1 or set(item) != fields | {"count"}:
                    raise ValueError("Supply a positive, sourced studio headcount.")
            elif set(item) != fields:
                raise ValueError("Unknown evidence field.")
            agents.validate_url(item["url"])
            if (not isinstance(item["detail"], str) or not item["detail"].strip()
                    or len(item["detail"]) > 450 or "@" in item["detail"]):
                raise ValueError("Supply a short public factual note without contact data.")
            if group == "links" and identity(item["partner"]) == company:
                raise ValueError("Self-publishing is not an independent introduction.")


def flags(pack):
    kinds = {f["kind"] for f in pack["facts"]}
    result = kinds & {"release", "sales", "art", "code"}
    if kinds & {"qa", "tickets"}:
        result.add("workflow")
    if kinds & {"tools", "port"}:
        result.add("technology")
    if kinds & {"archive", "patch"}:
        result.add("history")
    return sorted(result)


def staffing(pack):
    counts = {f["count"] for f in pack["facts"] if "count" in f}
    if not counts:
        return "unknown"
    if len(counts) != 1:
        return "scope"
    n = next(iter(counts))
    return "band" if 10 <= n <= 500 else ("small" if n < 10 else "scope")


def prepare(records, ledger=None):
    """Use a private exclude-only ledger. A missing record is never clearance."""
    if ledger is None:
        ledger = {}
    if not isinstance(ledger, dict) or set(ledger) - set(GUARDS):
        raise ValueError("Unknown ledger field.")
    guards = {}
    for key in GUARDS:
        names = ledger.get(key, [])
        if not isinstance(names, list):
            raise ValueError("Use a list of company names per ledger category.")
        guards[key] = {identity(n) for n in names}
    seen, domains, rows = set(), set(), []
    if not isinstance(records, list) or not records:
        raise ValueError("Supply reviewed public facts for at least one studio.")
    for pack in records:
        validate(pack)
        org = identity(pack["studio"])
        if org in seen or pack["domain"] in domains:
            raise ValueError("Reconcile duplicate entities before planning introductions.")
        seen.add(org)
        domains.add(pack["domain"])
        kinds = {f["kind"] for f in pack["facts"]}
        hold = ""
        if "transfer" in kinds:
            hold = "Recheck rights after a transfer."
        if org in guards["referred"] or org in guards["existing"]:
            hold = "Existing relationship or prior referral. Reconcile with the owner."
        if org in guards["blocked_studios"]:
            hold = "Studio excluded from research."
        links = [e for e in pack["links"] if identity(e["partner"]) not in
                 (guards["declined_partners"] | guards["blocked_studios"])]
        active = dict(pack, links=links)
        urls = sorted({f["url"] for f in pack["facts"] + links})
        rows.append(dict(namespace="public_research", studio=pack["studio"], title=pack["title"],
                         game=pack["title"], domain=pack["domain"], team=staffing(pack), hold=hold,
                         flags=flags(pack), evidence_pack=active,
                         sources=[dict(url=url, label="Reviewed public evidence") for url in urls]))
    return rows


def derive(row):
    """Use the same reviewed evidence in the scout and in a later channel rerun."""
    pack = row["evidence_pack"]
    validate(pack)
    facts = pack["facts"]
    kinds = {item["kind"] for item in facts}
    urls = deals._links(row)
    hold = agents.qualify(row)
    if (row.get("merged_rows") or row.get("game") != pack["title"] or row["team"] != staffing(pack)
            or any(row.get(k) != pack[k] for k in ("studio", "title", "domain"))):
        hold = "Reconcile this studio, domain and game."
    if identity(row["studio"]) in unresolved() or row["domain"] in unresolved():
        hold = "Resolve a prior research hold before considering another route."
    if "transfer" in kinds or flags(pack) != sorted(row["flags"]) or any(f["url"] not in urls for f in facts):
        hold = "Recheck sources, evidence or title ownership."
    if hold:
        return dict(hold=hold, score=0, factors={}, path=None)
    kind, role, topic, ask, action, stop = next(check for check in CHECKS if check[0] in kinds)
    game = pack["title"]
    fact = next(item for item in facts if item["kind"] == kind)
    # Choose the strongest remaining question by a different evidence category.
    second = next((c for c in CHECKS if c[0] in kinds and c[0] != kind), (
        "ownership", "Producer", "one release", "who controls the original game code and art?",
        "Check a single title before asking about a wider archive.", "Pause until ownership is clear."))
    alternatives = defaultdict(list)
    for edge in pack["links"]:
        name, channel = edge["partner"], edge["kind"]
        if edge["url"] not in urls or eligibility.suppressed({"studio": name}):
            continue
        owner, event, value, cutoff = PARTNERS[channel]
        alternatives[channel].append(dict(
            partner=name, channel=channel, role=owner, evidence="relationship",
            signal=edge["detail"], source=edge["url"], action=value, stop=cutoff,
            trigger=event, access=f"Check whether {name} still works with {pack['studio']} and has permission to offer an introduction at {event}.",
            intro=INVITES[channel].format(title=game) + " Let the studio opt in directly. Please share no contacts or files.",
            offer=f"We could start with a paid AI evaluation of {second[2]}.",
            question=f"For {game}, {second[3]}", sample=second[4], sample_stop=second[5]))
    for paths in alternatives.values():
        paths.sort(key=lambda p: (identity(p["partner"]), p["source"]))
    factors = {f: agents.POINTS[f] for f in row["flags"]}
    if row["team"] == "band":
        factors["team"] = 25
    return dict(hold="", score=sum(factors.values()), factors=factors,
                path=None, routes=dict(alternatives), title=game, role=role,
                question=f"For {game}, {ask}", action=action, stop=stop, topic=topic,
                evidence=fact, secondary=second[0])


def prioritize(rows):
    """Greedy coverage of distinct studios. A second partner adds only uncovered studios."""
    groups = {}
    for row in rows:
        if row["hold"]:
            continue
        for proof in row["routes"]:
            name = proof["partner"]
            key = identity(name)
            group = groups.setdefault(key, dict(partner=name, roles=set(), studios=set(), links=[]))
            group["roles"].add(proof["channel"])
            org = row["studio"]
            if org not in group["studios"]:
                group["links"].append(dict(studio=org, title=row["title"], channel=proof["channel"],
                                           source=proof["source"], signal=proof["signal"]))
                group["studios"].add(org)
    rank, covered = [], set()
    while groups:
        best = min(groups, key=lambda k: (-len(groups[k]["studios"] - covered),
                                         -len(groups[k]["studios"]), k))
        partner = groups.pop(best)
        studios = partner["studios"]
        rank.append(dict(partner, studios=sorted(studios), roles=sorted(partner["roles"]),
                         additional=sorted(studios - covered), overlaps=sorted(studios & covered),
                         links=sorted(partner["links"], key=lambda s: s["studio"])))
        covered.update(studios)
    return rank
