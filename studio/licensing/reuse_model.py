"""Matched preparation experiments. Nothing in the selector sees a future outcome."""
from dataclasses import dataclass, replace
from functools import lru_cache

from ..reuse_tasks import STAGES,choose,options
from . import buyer_model as prior

OVERLAP=prior.STRESS["overlap"]
SUPPLEMENT=dict(scope=8,quote=6,buyer=7)
EXAMPLE_MINUTES=8
LABELS={
    "control":"Repeat all three tasks",
    "defer":"Wait for fit only",
    "reuse":"Reuse only",
    "scope":"Reuse + scope gap",
    "quote":"Reuse + quote gap",
    "buyer":"Reuse + buyer gap",
    "targeted":"Reuse + all stages",
}


@dataclass(frozen=True)
class Setting:
    coverage: float=.80
    false_match: float=0
    gap_signal: float=.70
    redundant_signal: float=.10
    shared: float=0
    lookup: int=2
    useful: float=1
    friction: bool=False


BASE=Setting()
STRESS={
    "same":("Shared blocker","All three candidate items at a stage repeat the same information or are all new.",replace(BASE,shared=1)),
    "partial":("Some shared blockers","Half of the alternatives inherit the primary item's overlap status.",replace(BASE,shared=.5)),
    "thin":("Sparse records","Only 40% of prior work can be located in the current register.",replace(BASE,coverage=.4)),
    "wrong":("Mistaken coverage","A reviewer wrongly marks 10% of new primary tasks as already covered. Any useful original can be displaced.",replace(BASE,false_match=.1)),
    "blind":("Uninformative gap reports","New items and repeats are equally likely to be flagged as open.",replace(BASE,gap_signal=.4,redundant_signal=.4)),
    "missing":("No documented gaps","Reuse the primary evidence and wait for fit. No additional question is eligible.",replace(BASE,gap_signal=0,redundant_signal=0)),
    "weak":("Less useful supplements","Only half of otherwise useful supplements provide actionable information.",replace(BASE,useful=.5)),
    "slow":("Slow evidence checks","The operator takes eight minutes instead of two to locate and verify each item.",replace(BASE,lookup=8)),
    "friction":("Unwelcome questions","Only the supplements face the earlier adverse rates. Relevant new work resolves 10% of issues and mismatches cost 15% of successes.",replace(BASE,friction=True)),
}


@dataclass(frozen=True)
class Draws:
    visibility: float
    # Alternative coverage, shared blocker, gap report and usefulness, all paired.
    extra: tuple


def draw(rng):
    return tuple(Draws(rng.random(),tuple(tuple(rng.random() for _ in range(4)) for _ in range(2)))
                 for _ in STAGES)


@dataclass(frozen=True)
class FileView:
    found: bool
    gaps: tuple


def observe(primary,signals,setting):
    """Observation model only. Each extra candidate has the same 50% marginal overlap.

    Raw latent draws stay here for response scoring. Only evidence flags can
    reach the plan. Related records can share the initial overlap status.
    """
    repeat=primary<OVERLAP.overlap
    found=signals.visibility<(setting.coverage if repeat else setting.false_match)
    gaps=[]
    candidates=[]
    for alternate,shared,flag,useful in signals.extra:
        overlap_draw=primary if shared<setting.shared else alternate
        same=overlap_draw<OVERLAP.overlap
        gaps.append(flag<(setting.redundant_signal if same else setting.gap_signal))
        candidates.append((overlap_draw,useful<setting.useful))
    return FileView(found,tuple(gaps)),tuple(candidates)


@lru_cache(maxsize=256)
def select(stage,need,view,allow_extra):
    keys=options(stage,need)
    covered=(keys[0],) if view.found else ()
    gaps=tuple(k for k,g in zip(keys[1:],view.gaps,strict=True) if allow_extra and g)
    decision=choose(stage,covered,gaps,need)
    return keys.index(decision) if decision is not None else None


@dataclass(frozen=True)
class Step:
    duplicate: bool
    full: bool
    redirected: bool
    remaining: bool
    minutes: int


@dataclass(frozen=True)
class Result:
    outcome: object
    steps: tuple
    deferred: int


def simulate(e,signals,plan,setting=BASE,*,control=None):
    if plan not in LABELS or len(signals)!=len(STAGES):
        raise ValueError("Use a registered study plan and a draw for every stage.")
    original=control or prior.decide(e,prior.FULL,OVERLAP)
    # Current fit and authority are always checked. No outcome-dependent
    # decision is used for work that could affect the fit result itself.
    if not e.call.verified or original.path.reason in ("manual_outreach_hold","fit_unverified"):
        saved=EXAMPLE_MINUTES if (plan not in ("control","reuse") and e.call.verified
                                  and original.path.reason=="fit_unverified") else 0
        return Result(replace(original,minutes=original.minutes-saved),(),saved)

    # Specify a contingent plan in advance. Only reached steps incur time.
    lookup=plan not in ("control","defer")
    steps=[]
    overlap=list(e.duplicate_draws)
    changed=False
    for i,stage in enumerate(STAGES):
        standard=prior.WORK[stage][0]
        primary=e.duplicate_draws[i]
        repeated=primary<OVERLAP.overlap
        selected=0
        if lookup:
            view,extra=observe(primary,signals[i],setting)
            selected=select(stage,e.call.need,view,plan in (stage,"targeted"))
            if view.found and not repeated:
                # Stress test only. Mistaken reuse forfeits the unprepared
                # original even when there is no replacement question.
                overlap[i]=0.0
                changed=True
            if selected:
                # Substitute one preselected item, never a second chance at
                # the same decision. Keep the original relevance and draw.
                alternate,useful=extra[selected-1]
                repeated=alternate<OVERLAP.overlap
                if useful:
                    overlap[i]=alternate
                    changed=True
        minutes=setting.lookup if lookup else 0
        if selected==0:
            minutes+=standard
        elif selected:
            minutes+=SUPPLEMENT[stage]
        relevant=e.relevance_draws[i]<OVERLAP.relevance
        steps.append(Step(relevant and primary<OVERLAP.overlap,selected==0,bool(selected),
                          relevant and repeated and selected is not None,minutes))
    outcome=original
    if changed:
        scenarios=None
        if setting.friction:
            adverse=replace(prior.STRESS["friction"],overlap=OVERLAP.overlap)
            scenarios=tuple(adverse if step.redirected else OVERLAP for step in steps)
        outcome=prior.decide(replace(e,duplicate_draws=tuple(overlap)),prior.FULL,OVERLAP,
                             task_scenarios=scenarios)
    p=outcome.path
    quote=len(p.days)>=2
    buyer=len(p.days)>=3 and p.reason not in ("manual_terms_hold","budget_hold")
    reached=tuple(steps[:1+quote+buyer])
    change=sum(step.minutes-prior.WORK[stage][0] for stage,step in zip(STAGES,reached))
    return Result(replace(outcome,minutes=outcome.minutes+change),reached,0)
