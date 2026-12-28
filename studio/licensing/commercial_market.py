"""Paired post-call counterfactuals. No phase here can choose who was reached or cleared."""
from dataclasses import dataclass
from random import Random

from . import holder_trial as holder, price_lab
from .commercial_calls import CONTROL, QUESTIONS, OFFERS, STUDIO, topics
from .growth_market import Path, Situation, review_path
from .speed_agents import PARALLEL, reschedule


@dataclass(frozen=True)
class Scenario:
    label: str
    detail: str
    recovery: float
    mismatch: float
    relevance: float
    pricing: str = "base"


# Hypotheses, not trained parameters. Never alter response, fit, permission or terminal checks.
WORLDS = {
    "base": Scenario("Moderate resolution",
        "A stated concern identifies the binding issue 70% of the time. A matching change resolves 30% of remaining voluntary disagreements. A mismatch costs 2% of otherwise successful decisions.",.30,.02,.70),
    "flat": Scenario("No behavioral effect",
        "Questions, offers and prices change effort, timing and accrued cost only. All original transition probabilities stay fixed.",0,0,.70,"flat"),
    "cooperative": Scenario("High resolution",
        "A matching change resolves 70% of remaining voluntary disagreements. The same noisy signals and 2% mismatch cost apply. This is an optimistic sensitivity test.",.70,.02,.70),
    "tight": Scenario("Lower buyer limits",
        "The moderate scenario applies, with a hard 60–100 unit cap per case. Offers above the case limit cannot be signed.",.30,.02,.70,"tight"),
    "cautious": Scenario("Sellers discount bonuses",
        "The moderate scenario applies. Sellers discount the chance of a conditional payment by another 25 percentage points.",.30,.02,.70,"cautious"),
    "friction": Scenario("More paperwork",
        "Matching changes recover 10% of remaining voluntary disagreements. A mismatch loses 15% of otherwise successful decisions.",.10,.15,.70),
    "scrambled": Scenario("Uninformative objections",
        "Only one in four stated concerns identifies the real issue, equivalent to guessing. The moderate recovery and mismatch assumptions remain.",.30,.02,.25),
}
BASE = (.72,.795,.725)


@dataclass(frozen=True)
class Conversation:
    situation: Situation
    day: int
    verified: bool
    obstacle: str
    need: str
    issues: tuple
    econ: price_lab.Economics
    indication: str | None = None


@dataclass(frozen=True)
class Batch:
    calls: tuple
    contacted: int
    minutes: int


def variable_minutes(path):
    n=len(path.days)
    return (holder.COST["coverage"]*(n>=2) + holder.COST["quote"]*(n>=2 and path.reason!="missing_authority")
            +holder.COST["signature"]*(n>=3) +holder.COST["delivery"]*(n>=4))


def prepare(pool,labels,seed,rep):
    """Freeze the exact all-studio, narrow-offer access run before any commercial comparisons."""
    issues=Random(f"commercial/constraints/{seed}/{rep}")
    prices=Random(f"commercial/prices/{seed}/{rep}")
    calls=[]
    contacted=0
    minutes=holder.trial.DEFAULTS["oversight_minutes"]
    for case in holder.cases(pool,labels,seed,rep):
        prior=holder.simulate(case,"combined",holder.WORLDS["pilot"])
        contacted+=prior.contact
        minutes+=prior.minutes-variable_minutes(prior.path)
        if not prior.path.days:
            continue
        obstacle,need=topics(case.situation)
        others=sorted(set(STUDIO)-{obstacle})
        # Separate latent issues at scope, seller quote and commercial agreement.
        hidden=tuple((issues.random(),issues.choice(others)) for _ in range(3))
        calls.append(Conversation(case.situation,prior.path.days[0],prior.verified,obstacle,need,
                                  hidden,price_lab.draw(prices)))
    return Batch(tuple(calls),contacted,minutes)


def probability(c,world,key,i):
    """Model a fraction of remaining disagreements resolved, not a percentage-point bonus."""
    p=BASE[i]
    if key==CONTROL[0 if i==0 else 1]:
        return p
    likelihood,alternative=c.issues[i]
    binding=c.obstacle if likelihood<world.relevance else alternative
    return p+(1-p)*world.recovery if key==binding else p*(1-world.mismatch)


@dataclass(frozen=True)
class Outcome:
    path: Path
    minutes: int
    units: int
    indicated: bool


def scope_probability(c,world,question,alternatives):
    scope=probability(c,world,question,0)
    if alternatives is not None and c.verified:
        # Either example qualifies for the exact same brief. Integrate over
        # availability and correlated scope blockers before a single decision.
        scope+=(1-scope)*alternatives.available*(1-alternatives.shared)*scope
    return scope


def commercial_terms(c,world,offer,price):
    return price_lab.evaluate(price,c.econ,quote=probability(c,world,offer,1),
                              buyer=probability(c,world,offer,2),world=world.pricing)


def decide(c,arm,world,*,alternatives=None,ask_fee=False):
    question,offer,price=arm
    q,o=QUESTIONS[question],OFFERS[offer]
    s=c.situation
    scope=scope_probability(c,world,question,alternatives)
    invited=ask_fee and c.verified and len(review_path(s,c.day,scope,0,0,0).days)>=2
    indicated=invited and c.indication is not None
    if indicated:
        price=c.indication
    terms=commercial_terms(c,world,offer,price)
    examples=alternatives is not None and c.verified
    path=review_path(s,c.day,scope,terms.quote,terms.buyer,.765+.07*(s.profile.segment=="qa"),
                     quote_extra=o.days+terms.days+3*examples)
    path=reschedule(s,path,PARALLEL)
    if len(path.days)>=2 and not c.verified:
        path=Path(path.days[:2],path.days[1],"missing_authority")
    scoped=len(path.days)>=2 and c.verified
    elapsed=sum(day<=365 for day in path.days)
    units=terms.cost(scoped,elapsed>=3,elapsed>=4,elapsed>=6)
    minutes=variable_minutes(path)+q.minutes+(o.minutes+terms.minutes)*scoped
    return Outcome(path,minutes+8*examples+5*invited,units,indicated)


def sensitivity(batches):
    """Counterfactual upper bounds only. All external eligibility and approval draws stay fixed."""
    counts={key:0 for key in ("scope","quote","buyer","all")}
    for batch in batches:
        possible=set()
        for c in batch.calls:
            if not c.verified:
                continue
            for j,key in enumerate(counts):
                p=tuple(1 if i==j or key=="all" else rate for i,rate in enumerate(BASE))
                s=c.situation
                path=review_path(s,c.day,*p,.765+.07*(s.profile.segment=="qa"))
                if reschedule(s,path,PARALLEL).accepted(365):
                    possible.add(key)
        for key in counts:
            counts[key]+=key not in possible
    return counts
