"""Additional buyer-side work on the frozen partial-flexibility commercial control.

Only the three voluntary transitions can change. The action at each stage
depends on a prospective assignment and the buyer's stated need. An unknown
underlying need, budget draw, gate result or outcome never selects the action.
"""
from dataclasses import dataclass, replace
from random import Random

from ..buyer_tasks import ARMS, FULL, NEEDS, TASKS
from . import commercial_market as market, commercial_choices as choices, price_lab
from .commercial_calls import QUESTIONS, OFFERS
from .growth_market import Path, review_path
from .speed_agents import PARALLEL, reschedule


PARTIAL=choices.CASES[1]
BASE=market.WORLDS["base"]
# Minutes and calendar days for invented examples, quote worksheet and packet.
WORK={"scope":(16,2),"quote":(12,1),"buyer":(15,2)}
LABELS={"control":"Current commercial plan","scope":"Acceptance example","quote":"Itemized quote",
        "buyer":"Buyer packet","scope_quote":"Example + quote","scope_buyer":"Example + packet",
        "quote_buyer":"Quote + packet",FULL:"All three tasks"}


@dataclass(frozen=True)
class Scenario:
    label: str
    detail: str
    relevance: float=BASE.relevance
    recovery: float=BASE.recovery
    mismatch: float=BASE.mismatch
    overlap: float=0
    pricing: str="base"
    price_plan: str="original"
    packet: str="context"


MODERATE=Scenario("Moderate","Apply the earlier 70% relevance, 30% resolution and 2% mismatch cost once at each distinct voluntary stage.")
STRESS={
    "overlap":Scenario("Half the work duplicates existing checks",
        "Half the apparent matches add no new information. Every task still costs time.",overlap=.5),
    "weak":Scenario("Weak signals","Each task addresses the constraint only one time in four.",relevance=.25),
    "flat":Scenario("No new information","Keep the original voluntary decisions and add the full workload.",
                    recovery=0,mismatch=0),
    "friction":Scenario("Review burden","Relevant work resolves 10% of remaining issues. A mismatch loses 15% of successes.",
                        recovery=.10,mismatch=.15),
    "tight":Scenario("Lower spending limits","Each case has a hard ceiling between 60 and 100. Compare with the same constrained control.",
                     pricing="tight"),
    "cap":Scenario("Test a ceiling of 80","Limit high indications to 80 before the one proposal. Recheck seller willingness. No additional tasks.",
                   price_plan="cap"),
    "floor":Scenario("Test a 60 + 20 split","Replace the 80 reference fee with 60 at signature and 20 on acceptance. Keep other indicated amounts. No additional tasks.",
                     price_plan="floor"),
}


@dataclass(frozen=True)
class Encounter:
    call: market.Conversation
    relevance_draws: tuple
    duplicate_draws: tuple
    alternate_need: str
    scope: float
    price: str
    terms: price_lab.Schedule
    prior: market.Outcome


def encounter(c,rng):
    # The previous frozen policy matched every stated studio concern and used
    # the standard fee unless the seller voluntarily indicated a band.
    arm=(c.obstacle,c.obstacle,"fixed")
    prior=market.decide(c,arm,BASE,alternatives=PARTIAL,ask_fee=True)
    price=c.indication or "fixed"
    scope=market.scope_probability(c,BASE,c.obstacle,PARTIAL)
    terms=market.commercial_terms(c,BASE,c.obstacle,price)
    return Encounter(c,tuple(rng.random() for _ in TASKS),tuple(rng.random() for _ in TASKS),
                     rng.choice(sorted(set(NEEDS)-{c.need})),scope,price,terms,prior)


def batch(pool,methods,seed,rep):
    prices=Random(f"fee-indication/{seed}/{rep}")
    signals=Random(f"buyer-tasks/{seed}/{rep}")
    old=market.prepare(pool,methods,seed,rep)
    cases=tuple(encounter(choices.simulate_indication(c,prices,PARTIAL),signals) for c in old.calls)
    return old,cases


def adjusted(probability,index,e,world):
    """One incremental hypothesis at this stage, never a replacement for a veto."""
    if probability in (0,1):
        return probability
    relevant=e.relevance_draws[index]<world.relevance
    if index==2:
        # Fix the action from the dialogue or preassigned topic. Only the
        # response model can see the underlying simulated constraint.
        selected=e.call.need if world.packet=="context" else world.packet
        actual=e.call.need if relevant else e.alternate_need
        relevant=selected in NEEDS and selected==actual
    if not relevant:
        return probability*(1-world.mismatch)
    if e.duplicate_draws[index]<world.overlap:
        return probability
    return probability+(1-probability)*world.recovery


def terms_for(e,world):
    if world.price_plan=="original" and world.pricing=="base":
        return e.terms
    price=e.price
    if world.price_plan=="cap" and price=="high":
        price="fixed"
    elif world.price_plan=="floor" and price=="fixed":
        price="floor"
    return market.commercial_terms(e.call,replace(BASE,pricing=world.pricing),e.call.obstacle,price)


def delayed(path,work):
    """Add only work actually reached, after the inherited preparation schedule."""
    if not any(work):
        return path
    # Scope work starts after fit. Quote work starts after scope. The buyer
    # packet starts after terms review. If a decision fails, charge its delay too.
    offsets=(0,work[0],work[0]+work[1],sum(work))
    return Path(tuple(day+offsets[min(i,3)] for i,day in enumerate(path.days)),
                path.end+offsets[-1],path.reason)


STEPS={name:tuple(k in name.split("_") for k in TASKS) for name in ARMS}


def decide(e,arm,world=MODERATE,*,task_scenarios=None):
    """Each agreed example retains all the original per-component checks."""
    enabled=STEPS[arm]
    c=e.call
    if not c.verified or e.prior.path.reason in ("manual_outreach_hold","fit_unverified"):
        return e.prior
    if arm=="control" and world.pricing=="base" and world.price_plan=="original":
        return e.prior
    terms=terms_for(e,world)
    scenarios=(world,)*3 if task_scenarios is None else task_scenarios
    rates=tuple(adjusted(p,i,e,scenarios[i]) if enabled[i] else p
                for i,p in enumerate((e.scope,terms.quote,terms.buyer)))
    q,o=QUESTIONS[c.obstacle],OFFERS[c.obstacle]
    s=c.situation
    path=reschedule(s,review_path(s,c.day,*rates,.765+.07*(s.profile.segment=="qa"),
                                 quote_extra=o.days+terms.days+3),PARALLEL)
    scoped=len(path.days)>=2
    # A hard purchasing limit is outside the set of voluntary decisions.
    over_cap=terms.report+terms.signing+terms.acceptance>terms.cap
    if over_cap and path.reason=="commercial_decline":
        path=Path(path.days,path.days[2],"budget_hold")
    reviewed=len(path.days)>=3 and path.reason not in ("manual_terms_hold","budget_hold")
    reached=(True,scoped,reviewed)
    work=[WORK[name] if enabled[i] and reached[i] else (0,0) for i,name in enumerate(TASKS)]
    path=delayed(path,[days for _,days in work])
    elapsed=sum(day<=365 for day in path.days)
    cost=terms.cost(scoped,elapsed>=3,elapsed>=4,elapsed>=6)
    minutes=market.variable_minutes(path)+q.minutes+8+(o.minutes+terms.minutes+5)*scoped
    return market.Outcome(path,minutes+sum(m for m,_ in work),cost,scoped and c.indication is not None)
