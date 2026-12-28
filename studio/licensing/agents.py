"""Public desk research. Scores express priority, never probability or permission."""
from dataclasses import dataclass
from datetime import date
from urllib.parse import urlsplit

from .. import deals, eligibility, supply
from ..agents import calls, approach

POINTS = dict(release=10, sales=15, workflow=15, technology=10, history=5, code=5, art=5, trace=10)
TEAMS = {"band": "", "unknown": "", "small": "Published team appears below ten. Recheck staffing.",
         "scope": "Confirm the employing unit and team size."}
EXCLUDED = {"template", "asset_store", "third_party_footage", "token_project", "prohibited_use"}
ROLE = {"team": "Studio operations", "sales": "Commercial lead", "workflow": "QA lead",
        "rights": "Rights and licensing lead", "trace": "Release engineering", "art": "Art production"}
GAPS = {"team": "How large is the continuing team, excluding short-term contractors?",
        "sales": "Does this shipped title still earn revenue for the entity under review?",
        "workflow": "Can production estimate how many issues link to a build, change and QA outcome?",
        "rights": "Who controls the title, source, visuals and work records for the period?",
        "trace": "Are internal QA recordings synchronized to inputs on that exact build?",
        "art": "Which original art revisions are separable from licensed or outsourced work?"}


def discover(frame, prior):
    """Keep one fresh identity per domain and label. An entity review is still needed."""
    names, hosts = set(), set()
    for entry in frame:
        if set(entry) != {"id", "studio", "title", "domain"} or not entry["title"].strip():
            raise ValueError("Only public company labels, domains and title identifiers are allowed.")
        label = deals._company(entry["studio"])
        domain = deals._host("https://" + entry["domain"])
        if (not label or not domain or domain != entry["domain"] or label in names or domain in hosts
                or entry["studio"].casefold() in prior or domain in prior):
            raise ValueError("Resolve missing identity, duplicate or earlier studio overlap.")
        names.add(label)
        hosts.add(domain)
    return frame


def validate_url(url):
    if not deals._host(url) or urlsplit(url).username is not None or "github" in deals._host(url):
        raise ValueError("Use non-repository public HTTPS sources with no embedded credentials.")


def qualify(entry):
    """Hard gates run outside all learned decisions. Unknowns do not create authority."""
    if eligibility.suppressed(entry):
        return "Hold for suppression."
    if entry.get("exclusion"):
        if entry["exclusion"] not in EXCLUDED:
            raise ValueError("Unknown exclusion. Refer for manual review.")
        return "Excluded material or use."
    if entry.get("hold"):
        return entry["hold"]
    if entry.get("team") not in TEAMS:
        raise ValueError("Use an explicit staffing evidence category.")
    if "release" not in entry["flags"]:
        return "Verify a released title."
    return TEAMS[entry["team"]]


def evidence(entry):
    """Use reviewed categorical annotations only. Never execute, parse or learn from page text."""
    keys = {"id", "team", "note", "urls", "flags", "question"}
    if not keys <= entry.keys() or set(entry) - keys - {"hold", "exclusion", *eligibility.FLAGS}:
        raise ValueError("Unexpected or missing research fields.")
    flags = entry["flags"]
    if not isinstance(flags, list) or set(flags) - set(POINTS) or len(set(flags)) != len(flags):
        raise ValueError("Review duplicate or unsupported evidence.")
    if not entry["note"] or not entry["question"] or not entry["urls"]:
        raise ValueError("Require a scoped question and public support.")
    for url in entry["urls"]:
        validate_url(url)
    return set(flags)


def legacy(flags):
    """Reuse the existing intake scorer. Both arms have no authorized route or direct offer."""
    row = {slot: "documented" if slot in flags else "unknown" for slot in supply.SLOTS}
    return supply.score(dict(row, route="Steam", desk=False, sources=[]))[1]


@dataclass(frozen=True)
class Coach:
    focus: str | None = None
    obstacle: str | None = None

    @classmethod
    def reviewed(cls, aggregate):
        ctx = calls.extract(aggregate, simulated=False)
        return cls(ctx.focus, ctx.obstacle)


def next_check(entry, flags, coaching):
    """Ask only for metadata. The studio's own obstacle narrows any reviewed buyer request."""
    if entry["team"] in ("small", "scope", "unknown"):
        gap = "team"
    elif "sales" not in flags:
        gap = "sales"
    elif "workflow" not in flags:
        gap = "workflow"
    else:
        gap = "trace"
    if qualify(entry):
        gap = "rights" if entry.get("hold") or entry.get("exclusion") else "team"
        return ROLE[gap], GAPS[gap]
    requested = {"scope": "rights", "authority": "rights", "proof": "trace",
                 "adoption": "trace", "isolation": "art", "budget": "sales",
                 "timing": "workflow", "security": "rights"}.get(coaching.focus, gap)
    if coaching.obstacle in ("security", "isolation", "timing"):
        return ROLE[requested], "Metadata only. " + approach.LIMITED.get(coaching.focus, GAPS[requested])
    return ROLE[requested], GAPS[requested] if coaching.focus else entry["question"]


def target(flags, band, coaching=Coach()):
    points = sum(POINTS[k] for k in flags) + 25 * band
    # Optional reviewer preview only. The published comparison uses the original fixed rubric.
    boost = {"proof": "trace", "adoption": "trace", "budget": "sales", "timing": "history",
             "isolation": "art", "security": "workflow"}.get(coaching.focus)
    if boost:
        return round(.9 * points + 10 * (boost in flags), 2)
    return points


def indexed(rows, n):
    items = {r["id"]: r for r in rows}
    if len(rows) != n or any(type(r["id"]) is not int for r in rows) or set(items) != set(range(1,n+1)):
        raise ValueError("Expect exactly one entry for every frozen ID.")
    return items


def research(frame, source, coaching=Coach()):
    if source["namespace"] != "public_research" or set(source) != {"namespace", "entries", "as_of"}:
        raise ValueError("Public desk evidence only.")
    date.fromisoformat(source["as_of"])
    indexed(frame, len(frame))
    inputs = indexed(source["entries"], len(frame))
    cards = []
    for studio in frame:
        row = inputs[studio["id"]]
        flags = evidence(row)
        hold = qualify(row)
        role, question = next_check(row, flags, coaching)
        gaps = [name for name in ("sales","workflow","art","code","trace") if name not in flags]
        cards.append(dict(studio, **{k:row[k] for k in ("team","flags","note","urls")},
                          score=target(flags, row["team"] == "band", coaching), old_score=legacy(flags),
                          role=role, question=question, hold=hold, rank=None, old_rank=None,
                          missing_proxies=gaps, review="Verify current staffing, title revenue and record control.",
                          namespace="public_research", rights_verified=False, sending_enabled=False,
                          verified_supplier=False))
    for key, field in (("old_rank","old_score"), ("rank","score")):
        pool = [c for c in cards if (key=="old_rank" or not c["hold"])
                and not eligibility.suppressed(inputs[c["id"]]) and not inputs[c["id"]].get("exclusion")]
        for pos, row in enumerate(sorted(pool,key=lambda r:(-r[field],r["studio"].casefold())),1):
            row[key] = pos
    return sorted(cards,key=lambda c:(c["rank"] or 999, c["studio"].casefold()))


def adjudicate(cards, labels, field):
    """Join labels strictly downstream of ranking. Count only independent URLs."""
    if field not in ("validation", "secondary"):
        raise ValueError("Unknown validation panel.")
    panel = indexed(labels, len(cards))
    def key(url):
        parsed = urlsplit(url)
        return deals._host(url), parsed.path.rstrip("/"), parsed.query if parsed.path.endswith("index.php") else ""
    sources = {key(url) for c in cards for url in c["urls"]}
    for card in cards:
        observation = dict(panel[card["id"]])
        if (set(observation) != {"id","found","url","note","queries"} or
                type(observation["found"]) is not bool or observation["queries"] not in (1,2)
                or (observation["found"] and not observation["url"])):
            raise ValueError("A coded hit needs independent, public source evidence.")
        if observation["url"]:
            validate_url(observation["url"])
            if key(observation["url"]) in sources:
                observation.update(found=False, excluded="Reused input page.")
        card[field] = observation
    positives = {c["id"] for c in cards if c[field]["found"]}
    result = {"available":len(positives), "removed":sum("excluded" in c[field] for c in cards)}
    picks = {}
    for name, rank, score in [("old","old_rank","old_score"),("new","rank","score")]:
        pool = [c for c in cards if c[rank]]
        if len(pool) < 10:
            raise ValueError("Require ten research slots in each arm.")
        picks[name] = {c["id"] for c in pool if c[rank] <= 10}
        cutoff = next(c[score] for c in pool if c[rank] == 10)
        tied = [c for c in pool if c[score] == cutoff]
        above = [c for c in pool if c[score] > cutoff]
        result[name] = len(picks[name] & positives)
        result[name+"_tie"] = round(sum(c[field]["found"] for c in above)
                                    + (10-len(above))*sum(c[field]["found"] for c in tied)/len(tied), 2)
        result[name+"_at_cutoff"] = len(tied)
    result["overlap"] = len(picks["old"] & picks["new"])
    raw = {i for i, row in panel.items() if row["found"]}
    for name, ids in picks.items():
        result[name+"_raw"] = len(ids & raw)
    eligible_old = sorted((c for c in cards if c["rank"]),key=lambda c:c["old_rank"])[:10]
    result["old_common"] = sum(c[field]["found"] for c in eligible_old)
    return result
