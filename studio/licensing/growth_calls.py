"""Invented buyer and studio conversations for an offline training exercise."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import product

from .. import coach, eligibility
from ..agents import calls
from . import agents

# No outreach copy, actual pricing, customer material, or action-taking tools.
ROUTES = {
    "direct": ("Direct review", "Use a manually approved business development conversation about a single shipped game."),
    "demo": ("Broken-build demo", "At an opt-in QA clinic, show a fictional ferry docking bug and ask what an analogous regression would look like."),
    "port": ("Port handoff", "With permission on both sides, invite the producer through a porting partner after platform sign-off. The partner supplies no files."),
    "archive": ("Archive office hours", "Offer an opt-in session after a release to map which historic builds, artwork and test records are still connected."),
}
QUESTIONS = {
    "inventory": ("Inventory", "For one shipped title, which systems hold the code, artwork, issues and test results, and how far back do they go?"),
    "trace": ("One fixed bug", "Think of one visual bug your team fixed. Could a tester still link the ticket to the old build, original art, code change and passing replay?"),
    "rights": ("Draw the boundary", "If you ruled out every contractor asset, third-party tool and player record, which parts of one scene could your team still review for licensing?"),
    "burden": ("One-hour limit", "If a producer had only one hour, what could they verify about matching code, art and test history without opening a repository to us?"),
}
OFFERS = {
    "pilot": ("Standard pilot", "Consider a single paid evaluation license with a defined acceptance check and a separate review of any preparation work."),
    "test": ("Return a regression test", "Alongside the paid pilot, propose returning a reusable check that the studio can run against its next build."),
    "boundary": ("Studio-controlled preview", "Before a paid pilot, let the studio review a blank inclusion and exclusion manifest locally. Only approved categories and counts enter scoping."),
    "prep": ("Paid feasibility option", "Consider a separately approved, capped fee for studio time to verify feasibility, even if no license follows. Decide on a paid license separately."),
}
MENU = {"route": ROUTES, "question": QUESTIONS, "offer": OFFERS}
SEGMENTS = {"qa":"QA workflow", "tools":"Production tools", "other":"Limited public detail"}
# Topic inferred from dialogue by the existing local call coach. No classifier gets
# contact identities, action outcomes, propensity draws or future milestones.
BUYER = {
    "proof": ("Proof of failure", "Our benchmark misses visual regressions that still compile.", "Which failure would make a different model decision possible?", "A replay should catch a repair that only works for one sprite."),
    "adoption": ("Integration", "We need a compatible test harness for a precise game revision.", "What would make a case runnable in your environment?", "A single command, recorded inputs and a measurable visual result."),
    "authority": ("Clear ownership", "We need a record of who can approve each visual layer.", "Which components need a documented chain of title?", "The matching code, art, scene and replay each need a named rights holder."),
    "budget": ("Preparation cost", "Our budget cannot absorb an open-ended reconstruction.", "What would you need before considering a first batch?", "A bounded effort estimate and a clear stop if the links are missing."),
}
STUDIO = {
    "isolation": ("Extraction effort", "It could take days to isolate a single scene from our tools.", "Start with a count of linked issues. A scene without matching versions can be left out."),
    "security": ("Confidentiality", "Our security policy keeps repositories inside the studio.", "Discuss categories only. Leave the systems untouched and stop if even counts are restricted."),
    "authority": ("Third-party rights", "A contractor worked on some visual layers and we need to check the rights.", "Mark those layers out of scope. Pause for a rights review before discussing anything that depends on them."),
    "timing": ("Release pressure", "Our release deadline leaves almost no capacity this month.", "A pause is fine. Any future discussion would require a fresh opt-in from your team."),
}
BRIEF = ("This exercise concerns a potential paid 90-day internal AI evaluation of matching code, visuals and test history. "
         "No training, resale, onward sharing or player data. No files requested. Any term needs separate human approval.")


@dataclass(frozen=True, order=True)
class Bundle:
    route: str
    question: str
    offer: str

    def __post_init__(self):
        if self.route not in ROUTES or self.question not in QUESTIONS or self.offer not in OFFERS:
            raise ValueError("Only review-only exercise options are available.")


CONTROL = Bundle("direct","inventory","pilot")
BUNDLES = tuple(Bundle(*t) for t in product(*(sorted(axis) for axis in MENU.values())))


@dataclass(frozen=True)
class Profile:
    segment: str
    team_clue: bool
    sales_clue: bool


def profile(row):
    if row.get("namespace") != "public_research" or row.get("sending_enabled") is not False:
        raise ValueError("Only inert public desk cards enter this simulation.")
    if eligibility.suppressed(row) or agents.qualify(row) or row.get("rank") is None:
        return None
    flags = set(row["flags"])
    group = "qa" if "workflow" in flags else "tools" if flags & {"code","art","technology"} else "other"
    return Profile(group, row["team"] == "band", "sales" in flags)


@lru_cache(maxsize=None)
def recognize(buyer_line, studio_line):
    topics, _ = coach.classify([buyer_line, studio_line], "rules")
    if topics[0] not in BUYER or topics[1] not in STUDIO:
        raise ValueError("Hold unrecognized coaching topics for review.")
    return calls.Context(calls.Signal(topics[0],1,0,0), calls.Signal(topics[1],1,0,0), True)


def dialogue(buyer, supplier):
    return recognize(BUYER[buyer][1], STUDIO[supplier][1])


def arm_list():
    return {kind:[dict(id=k,label=v[0],text=v[1]) for k,v in axis.items()] for kind,axis in MENU.items()}


def rehearsal(row, policy):
    """Public metadata on the outside only. Turns are hypothetical and never attributed."""
    p = profile(row)
    card = dict(studio=row["studio"],title=row["title"],hold=row["hold"],role=row["role"],
                hook="",context="",route="",question="",offer="",turns=[],synthetic=True,
                sending_enabled=False)
    if p is None:
        card["hold"] = row["hold"] or "Resolve eligibility first."
        return card
    # Rotate illustrative concerns only. The assignment never controls test-world outcomes.
    i = row["id"]-1
    buyer = tuple(BUYER)[i%len(BUYER)]
    supplier = tuple(STUDIO)[(i//len(BUYER)+i)%len(STUDIO)]
    ctx = dialogue(buyer,supplier)
    route = policy.route(p)
    question = policy.question(ctx.focus)
    offer = policy.offer(ctx.obstacle)
    topic, concern, discovery, criterion = BUYER[buyer]
    objection, reply, response = STUDIO[supplier]
    turns = [
        ("Fictional buyer",concern), ("Growth coach",discovery), ("Fictional buyer",criterion),
        ("Proposed introduction",ROUTES[route][1]), ("Partnerships",BRIEF),
        ("Opening question",QUESTIONS[question][1]), ("Fictional producer",reply),
        ("Coach response",response), ("Offer for discussion",OFFERS[offer][1]),
        ("Human checkpoint","If invited, document the named buyer, permitted use, owners and exclusions. Hold for commercial and rights review before any access. A verbal yes earns no acceptance credit.")
    ]
    card.update(context=f"{topic} · {objection}",route=route,question=question,offer=offer,
                hook=row["question"],turns=[dict(speaker=s,text=t) for s,t in turns])
    return card
