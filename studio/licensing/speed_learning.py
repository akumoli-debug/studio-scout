"""Synthetic scheduling decisions under a fixed number of early preparation slots."""
from dataclasses import replace
from random import Random
from statistics import mean

from .growth_market import adapt, simulate, situation, HORIZON
from .speed_agents import Work, PARALLEL, reschedule


ACTIONS = {"Sequential": Work(), "Start at conversation": PARALLEL,
           "Wait for scope": Work(paperwork=10, after_scope=True)}
BASE = "Sequential"
STARTS = (4, 25)
WAVE = 250


def assign(arrivals, slots):
    """Select the earliest available milestones, breaking ties by launch order."""
    if type(slots) is not int or slots < 0:
        raise ValueError("Require a nonnegative preparation allowance.")
    return {index for day,index in sorted(arrivals)[:slots]}


def observe(batch, work, slots):
    """An unselected case retains the original schedule, including every review."""
    stage = int(work.after_scope)
    arrivals = [(path.days[stage],i) for i,(_,path) in enumerate(batch)
                if len(path.days)>stage]
    picked = assign(arrivals, slots if work.pricing or work.paperwork else 0)
    paths = [reschedule(s,p,work) if i in picked else p for i,(s,p) in enumerate(batch)]
    return dict(wait180=min([HORIZON]+[p.end for p in paths if p.accepted()]),
                accepted180=sum(p.accepted() for p in paths),
                accepted365=sum(p.accepted(365) for p in paths), started=len(picked))


def choose(exploration, confirmation):
    """One-day minimum gain, replicated without reducing 180- or 365-day yield."""
    candidate = min(exploration, key=lambda k:exploration[k]["wait180"])
    for phase in (exploration,confirmation):
        before, after = phase[BASE], phase[candidate]
        if (before["wait180"]-after["wait180"] < 1 or
                any(after[k]<before[k] for k in ("accepted180","accepted365"))):
            return BASE
    return candidate


def learn(policy, pool, seed, wave=WAVE):
    """Two independent sets of simulated, fully matured counterfactual replays."""
    if type(wave) is not int or wave<1:
        raise ValueError("Require at least one complete cohort per wave.")
    settings = [(slots,rework) for slots in STARTS for rework in (0,14)]
    phases = {key:[] for key in settings}
    for phase in ("explore","confirm"):
        data = {key:{name:[] for name in ACTIONS} for key in settings}
        for i in range(wave):
            rng = Random(f"speed/{phase}/{seed}/{i}")
            order = list(pool)
            rng.shuffle(order)
            batch = []
            for index,p in enumerate(order):
                case = situation(rng,p,index//5*7)
                batch.append((case,simulate(case,adapt(policy,case))))
            for (slots,rework),observations in data.items():
                for name,work in ACTIONS.items():
                    action = replace(work,rework=rework) if name != BASE else work
                    observations[name].append(observe(batch,action,slots))
        for key,records in data.items():
            phases[key].append({name:{k:mean(r[k] for r in items) for k in items[0]}
                                for name,items in records.items()})
    return [dict(slots=slots, rework=rework, selected=choose(*values), wave=wave,
                 maturity_days=365, exploration=values[0], confirmation=values[1])
            for (slots,rework),values in phases.items()]
