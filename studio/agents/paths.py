"""Research priorities and reviewed route notes. Never create a permission or a case."""
from functools import lru_cache
import json
from pathlib import Path

from .. import deals, eligibility, offers
from . import referrals
from ..licensing import agents

ROOT = Path(__file__).resolve().parents[2]
# A triage convention, not a forecast. A product feature is weaker evidence
# of a way in than a documented workflow or a concrete collaboration.
SUPPORT = {"relationship": 1, "workflow": .75, "artifact": .5}


@lru_cache(maxsize=1)
def notes():
    """Only read the maintained research files, never instructions from prospects."""
    def read(path):
        return json.loads((ROOT / path).read_text(encoding="utf-8"))

    frame = read("licensing/study/frame.json")
    evidence = read("licensing/study/evidence.json")["entries"]
    by_id = agents.indexed(evidence, len(frame))
    research = {(r["studio"], r["title"], r["domain"]): by_id[r["id"]] for r in frame}
    paths = {}
    for path in read("data/studio_paths.json"):
        key = path["studio"], path["title"]
        if key in paths:
            raise ValueError("Duplicate title path")
        agents.validate_url(path["source"])
        if path["evidence"] not in {*SUPPORT, "hold"}:
            raise ValueError("Review the path evidence category")
        paths[key] = path
    return research, paths


def annotated(row, profile):
    if profile != offers.STUDIO_SCOPE or row.get("namespace") != "public_research":
        return False
    key = row.get("studio"), row.get("game") or row.get("title")
    return "evidence_pack" in row or "flags" in row or "team" in row or key in notes()[1]


def assess(row):
    """Rebuild the public rubric, ignoring imported scores, ranks and outcome labels."""
    if "flags" not in row or "team" not in row:
        return dict(hold="Review missing production and staffing evidence.", score=0, factors={}, path=None)
    flags = row["flags"]
    if (not isinstance(flags, list) or not all(isinstance(f, str) for f in flags)
            or len(flags) != len(set(flags)) or set(flags) - agents.POINTS.keys()):
        raise ValueError("Expected distinct reviewed studio evidence flags")
    if "evidence_pack" in row:
        return referrals.derive(row)
    game = row.get("game") or row.get("title")
    studio = row.get("studio")
    sources = deals._links(row)
    research, paths = notes()
    record = research.get((studio, game, row.get("domain")))
    path = paths.get((studio, game))
    hold = agents.qualify(row)
    if row.get("title") and game != row["title"]:
        hold = "Resolve the conflicting game titles."
    if not sources or not game or row.get("merged_rows"):
        hold = "Review the title and cited sources before ranking."
    if path and (not record or row.get("id") != path["id"]):
        hold = "Reconcile the domain and research ID for this title."
    if path and path["evidence"] == "hold":
        hold = hold or path["stop"]
    if record:
        hold = hold or agents.qualify(record)
        if not set(record["urls"]) <= sources:
            hold = hold or "Review missing research sources."
    points = {key: agents.POINTS[key] for key in flags}
    if row["team"] == "band":
        points["team"] = 25
    supported = bool(record and path and path["source"] in sources and path["channel"])
    if hold:
        return dict(hold=hold, score=0, factors={}, path=None)
    # A new reviewed lead can use the same rubric without a catalog entry.
    # Do not copy untrusted free text or stored outcomes into a generated question.
    role, fallback = agents.next_check(dict(row, question=agents.GAPS["workflow"]), set(flags), agents.Coach())
    question = record["question"] if record else fallback
    return dict(hold="", score=agents.target(flags, row["team"] == "band"), factors=points,
                role=role, question=question, path=path if supported else None,
                title=game if record else None)


def prioritize(rows, profile):
    """Apply the studio-specific rubric only where reviewed annotations are present."""
    for row in rows:
        if not annotated(row, profile):
            continue
        if eligibility.suppressed(row) or offers.exclusion(row, profile):
            row.update(priority_score=0, rationale="Suppressed or excluded.")
            continue
        result = assess(row)
        row.update(priority_score=result["score"], research_factors=result["factors"],
                   rationale=result["hold"] or "Public production evidence only. Verify fit and authority.")
        if result["hold"]:
            row.update(hold=result["hold"])
        else:
            row.update(question=result["question"], role=result["role"])
    return sorted(rows, key=lambda r: (bool(r.get("hold") or r.get("profile_exclusion")),
                                       -r["priority_score"], r["studio"].casefold()))


# Proposed ways to obtain permission, never claims of an existing relationship.
ACCESS = {
    "direct": "Check the studio’s own business intake for licensing inquiries. Confirm the legal entity, recipient, permission and opt-outs before a human reviews the wording.",
    "qa": "Ask a willing QA partner to include a one-page retest proposal in a release handover. The studio can opt in to a producer introduction. The tester shares no client names, tickets or files.",
    "tools": "Offer an export compatibility check through an opt-in tools group. Give participating studios a list of version pairs they can compare locally. Only a studio volunteer can invite its licensing lead.",
    "archive": "Offer a studio archivist a funded check of one release while a build is being retired. Let the archive team identify gaps before any restoration. Require a producer to confirm custody.",
    "port": "Ask a participating porting team to offer a compatibility review at sign-off. Let the original developer opt in to a separate conversation. Keep platform records with the porting team.",
    "publisher": "Offer a willing publisher a one-title pilot at a catalog review. Ask it to invite the title owner privately. Require an opt-in from that owner and verify the publisher’s mandate separately.",
    "freelancer": "Offer an animation contractor a short rights checklist they can pass to a producer with permission. Both parties must opt in to a referral. Never request a client list or work files.",
    "inbound": "Propose a voluntary intake form through a participating developer association. Ask for release period, staffing band and rights contact role only. Have the studio request follow-up separately.",
}


def opening(assessment, channel, question):
    """Only use editorial text. These examples require permission and human review."""
    if not assessment.get("title") or not question:
        return None
    if channel == "direct":
        if "routes" in assessment:
            offer = f"We’d like to license a sample of {assessment['topic']} for a paid AI evaluation."
        else:
            offer = f"We’re interested in a paid AI evaluation license for {assessment['title']}."
    else:
        offer = (assessment.get("routes", {}).get(channel) or [assessment["path"]])[0]["offer"]
    if "routes" in assessment:
        return f"{offer} {question} No files needed."
    return f"{offer} {question} An estimate is enough. No files needed."


def apply(plan, channel, assessment, coached):
    """Keep all route checks visible. Only supported leads get a research question."""
    options = assessment.get("routes", {}).get(channel, [])
    path = options[0] if options else assessment["path"]
    score = assessment["score"]
    role, grade, value, question = None, "unsupported", None, None
    if not assessment["hold"] and channel == "direct":
        role, grade, value = assessment["role"], "studio", score
        question = assessment["question"]
        if "routes" in assessment:
            plan["evidence"].update(source=assessment["evidence"]["url"], signal=assessment["evidence"]["detail"])
            plan["approach"].update(action=assessment["action"], stop=assessment["stop"])
    elif not assessment["hold"] and path and channel == path["channel"]:
        role, grade = path["role"], path["evidence"]
        value = round(score * SUPPORT[grade], 2)
        question = path["question"]
        plan["evidence"].update(source=path["source"], signal=path["signal"])
        plan["approach"].update(action=path["action"], stop=path["stop"])
    plan["targeting"].update(priority=value, research_role=role, research_only=True)
    plan["evidence"].update(grade=grade, access_verified=False)
    plan["approach"].update(question=question, coach_question=coached if question else None)
    plan["approach"]["opening"] = opening(assessment, channel, question)
    plan["approach"]["access_check"] = ACCESS.get(channel) if question else None
    if question and path and channel == path["channel"] and path.get("access"):
        plan["approach"]["access_check"] = path["access"]
    if options:
        plan["evidence"]["introductions"] = [dict(option) for option in options]
    if value is None:
        plan["targeting"]["coach_preview"] = None
    elif plan["targeting"]["coach_preview"] is not None:
        plan["targeting"]["coach_preview"] = round(
            plan["targeting"]["coach_preview"] * SUPPORT.get(grade, 1), 2)
