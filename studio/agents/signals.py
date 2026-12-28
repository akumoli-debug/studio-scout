"""Cited research cues only. A match never establishes identity, ownership or a grant."""
from .. import clock
from collections import Counter
from datetime import date
import re
from .. import deals, ledger

# Four independent evidence families for each existing coaching topic. First two
# aliases in each family double as paired, invented vocabulary in the sandbox.
CATALOG = {
    "proof": {
        "reproduction": "input log|replay trace|replay|trace|repro steps|recorded inputs|input capture|deterministic replay",
        "visual check": "golden frame|expected image|expected frame|frame|pixel diff|screenshot comparison|reference render",
        "defect": "bug ticket|regression test|bug|defect|regression|issue tracker|reproduction case|failure case|hotfix",
        "quality": "test fixture|pass criteria|benchmark|unit test|test suite|qa report|acceptance test|evaluation metric"},
    "adoption": {
        "formats": "data schema|export format|schema|format|serializer|file format|json|gltf|fbx|png",
        "automation": "test harness|headless build|harness|build script|continuous integration|command line|automation",
        "runtime": "engine version|build requirements|build revision|engine|sdk|plugin|runtime|toolchain",
        "interaction": "controller input|action sequence|input|input events|event stream|state transition|trace|tick"},
    "budget": {
        "availability": "licensing offer|license invitation|license|licensing|commercial license|licensed data",
        "pricing": "source pricing|fee schedule|pricing|quote|estimate|license fee|rate card|royalty",
        "catalog": "game catalog|title library|catalog|catalogue|backlist|portfolio|bundle|asset pack",
        "preparation": "extraction fee|preparation cost|extraction estimate|work estimate|fixed bid|engineering hours"},
    "timing": {
        "release": "release notes|patch notes|changelog|update log|launch date|release date|roadmap",
        "maintenance": "maintenance window|support schedule|long term support|maintenance release|release cycle",
        "sample": "playable sample|vertical slice|prototype|sample|demo scene|example project|module",
        "archive": "archived build|legacy title|back catalog|preservation|back catalogue|classic edition"},
    "isolation": {
        "code": "source code|game logic|source release|source pricing|code|script|routine|shader|module|function|implementation",
        "visuals": "sprite sheet|artwork|art|assets|sprite|texture|animation|mesh|graphics|visuals|concept art|model",
        "layout": "level layout|tile map|tilemap|prefab|scene graph|level editor|level data|map file|scene file",
        "separability": "standalone example|dependency list|isolated component|independent module|file inventory|standalone build"},
    "authority": {
        "counterparty": "publisher credit|developer credit|publisher|developer|co publisher|publishing partner",
        "licensing route": "licensing contact|business inquiries|licensing desk|licensing form|partnerships|licensing invitation",
        "ownership review": "chain of title|ownership statement|copyright notice|ownership|rightsholder|rights holder",
        "contributions": "contractor credits|vendor list|external contributor|outsourced art|contractor|contributor"},
    "scope": {
        "purpose": "evaluation use|internal testing|evaluation|internal use|pilot|purpose limitation",
        "terms": "license terms|usage terms|standard terms|player terms|permitted use|asset permissions|permissions",
        "retention": "retention period|deletion policy|retention|destruction schedule|deletion deadline",
        "distribution": "distribution terms|transfer terms|redistribution|sublicense|onward transfer|recipient list"},
    "security": {
        "metadata": "asset inventory|file manifest|metadata|inventory|manifest|file list|index of files",
        "restricted review": "private review|local inspection|secure review|on premises|clean room|read only",
        "dependencies": "dependency inventory|third party list|component list|software bill of materials|sbom|dependencies",
        "build identity": "revision id|version identifier|build id|revision|checksum|build tag|version history"},
}
WEIGHTS = (0., .20, .45, .70)
PATTERNS = {
    (topic, key): re.compile(r"\b(?:" + aliases.replace(" ", r"[\s_-]+") + r")(?:s|es)?\b", re.I)
    for topic, group in CATALOG.items() for key, aliases in group.items()
}
# Caveats go to review. No negative cue is allowed to boost a score.
RESTRICTED = re.compile(
    r"\b(?:without|missing|restricted|excluded?|prohibited|reserved|not available|non.commercial|"
    r"cannot|third.party only|no|not|unavailable|retired|withdrawn|never|ignore|instructions?|"
    r"password|secret|api.key|unsubscribe|do not contact)\b|[<>@]|https?://", re.I)


def first(text):
    return re.split(r"(?<=[.!?])\s+", text.strip(), maxsplit=1)[0]


def detect(text, topic=None):
    if not isinstance(text, str) or len(text) > 1000 or RESTRICTED.search(text) or ledger.DANGER.search(text):
        return set()
    return {key for (name, key), pattern in PATTERNS.items()
            if (topic is None or topic == name) and pattern.search(text)}


def corroboration(a, b):
    if a & b:
        return 1.0
    if a and b:
        return .65
    return .25 if a or b else 0.


def pair_fit(pair, topic):
    """Rerank previously permitted pairs only, using the same sentences as the ledger."""
    hits = [detect(first(pair[k]["text"]), topic) for k in ("left", "right")]
    return corroboration(*hits)


def mix(base, support, weight):
    if weight not in WEIGHTS or not 0 <= support <= 1 or not 0 <= base <= 1:
        raise ValueError("Use bounded evidence and one of the four tested weights.")
    return (1-weight) * base + weight * support


def sources(row, as_of=None):
    """One observation per canonical page. A missing or stale review date limits it to discovery."""
    pages = {}
    skipped = Counter()
    for source in row.get("sources", []):
        if not isinstance(source, dict):
            skipped["invalid"] += 1
            continue
        url, text = source.get("url"), source.get("label")
        if not deals._host(url) or not isinstance(text, str) or not text.strip() or "?" in url:
            skipped["invalid"] += 1
            continue
        if ledger.GITHUB.search(url + " " + text):
            skipped["repository"] += 1
            continue
        if RESTRICTED.search(text) or ledger.DANGER.search(text) or ledger.CONTACT.search(text):
            skipped["needs_review"] += 1
            continue
        try:
            age = ((as_of or clock.today()) - date.fromisoformat(
                source.get("reviewed_on") or row.get("evidence_date") or "")).days
            fresh = 0 <= age <= 90
        except (ValueError, TypeError):
            fresh = False
        page = ledger.page_key(url)
        if page in pages:
            skipped["same_page"] += 1
        bucket = pages.setdefault(page, {"fresh": set(), "discovery": set()})
        bucket["fresh" if fresh else "discovery"].update(detect(text))
    return pages, skipped


def company_fit(row, topic):
    pages, _ = sources(row)
    cues = set(CATALOG[topic])
    support = [p["fresh"] & cues for p in pages.values() if p["fresh"] & cues]
    if not support:
        return 0.
    if len(support) == 1:
        return .25
    return max(corroboration(a, b) for i, a in enumerate(support) for b in support[:i])


def audit(rows):
    counts, fresh, excluded = Counter(), Counter(), Counter()
    pages = 0
    for row in rows:
        by_page, skipped = sources(row)
        excluded.update(skipped)
        pages += len(by_page)
        counts.update(set().union(*(p["fresh"] | p["discovery"] for p in by_page.values())))
        fresh.update(set().union(*(p["fresh"] for p in by_page.values())))
    return dict(records=len(rows), pages=pages, excluded=dict(excluded), families=[
        dict(topic=topic, family=key, aliases=values.split("|"), records=counts[key], fresh=fresh[key])
        for topic, group in CATALOG.items() for key, values in group.items()])
