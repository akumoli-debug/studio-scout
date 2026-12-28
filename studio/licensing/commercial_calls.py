"""Offline commercial exercises for the same limited, one-revision evaluation scope."""
from dataclasses import asdict, dataclass
from itertools import product

from . import price_lab
from .growth_calls import STUDIO, BUYER, dialogue


@dataclass(frozen=True)
class Option:
    label: str
    text: str
    minutes: int
    days: int = 0


QUESTIONS = {
    "revision": Option("One revision", "Which shipped revision contains both original visuals and matching source code that your team could consider for internal AI evaluation?",0),
    "isolation": Option("Smallest intact example", "Which asset and its matching routine could a producer identify in one existing build without rebuilding a toolchain?",3),
    "security": Option("Confidentiality boundary", "Could you describe one eligible component by category and revision without exposing files, customer data or repository access?",4),
    "authority": Option("Exclusions first", "After excluding engine code, licensed art and contractor work without clear grants, which visual and matching code could the same entity authorize?",4),
    "timing": Option("Existing handoff", "Which completed release already has a handoff record for its art and code, and when could the team check it without disrupting a launch?",3),
}
OFFERS = {
    "narrow": Option("One revision with exclusions", "Define the matching revision, list exclusions and separate the retrieval estimate from the license.",0),
    "isolation": Option("As-is export", "Let the studio nominate one existing export. The buyer prepares a mapping from its format to the acceptance checklist. Stop if a rebuild is required.",14,3),
    "security": Option("Local preflight", "Provide a blank acceptance checklist for the studio to run locally. Initially discuss only counts and exceptions. The full agreed delivery still needs independent review.",10,4),
    "authority": Option("Seller schedule", "Start on the holder’s existing schedule. Mark each included category, excluded dependency, decision maker and intended use before a price discussion.",12,3),
    "timing": Option("Reserved review window", "Let the producer select a review window after release. Agree on evidence and the stop condition now. No commitment or automatic follow-up.",6,14),
}
CONTROL = ("revision","narrow","fixed")
AXES = ("question","offer","price")
OPTIONS = (QUESTIONS, OFFERS, price_lab.PRICES)
ARMS = tuple(product(*OPTIONS))


def describe():
    menu={k:{name:asdict(value) for name,value in entries.items()}
          for k,entries in zip(AXES,(QUESTIONS,OFFERS))}
    menu["price"]={name:dict(label=label,text=price_lab.DETAILS[name])
                   for name,label in price_lab.PRICES.items()}
    return menu


def contexts(axis):
    return BUYER if axis=="price" else STUDIO


def topics(situation):
    """Only the speaker's stated objection and buyer's stated need reach the policy."""
    call=dialogue(situation.buyer,situation.blocker)
    return call.obstacle,call.focus


def choose(policy, obstacle, need, only=None):
    return tuple(policy[k][need if k=="price" else obstacle] if only in (None,k) else default
                 for k,default in zip(AXES,CONTROL))


def starting_policy():
    return {axis:dict.fromkeys(contexts(axis),default) for axis,default in zip(AXES,CONTROL)}


def arm_dict(arm):
    return dict(zip(AXES,arm,strict=True))
