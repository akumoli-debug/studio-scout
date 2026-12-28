"""Choose the time, route and offer from fully matured fictional cases only."""
from dataclasses import dataclass
from random import Random

from .growth_market import situation
from .reach_market import (SIGNALS, ACTIONS, ARMS, WORLDS, DEADLINE, calendar, conditions,
                           first, attempt)

TARGET = .56
WAVE = 400
WAIT = (30,60,90)
# Trace the trade-off between maximizing licenses and maximizing conversations.
# These are simulated selection criteria only. No reward for a quote or a signature.
WEIGHTS = (0, .025, .05, .10, .20, .50, 1, None)


@dataclass(frozen=True)
class Rule:
    deadline: int
    decisions: tuple
    only: str = ""   # single-signal comparison, including the immediate bid

    def choose(self, arrivals):
        window = first(arrivals,self.deadline,self.only or None)
        return window,self.decisions[tuple(SIGNALS).index(window.signal)]

    def mapping(self):
        return [dict(signal=s,route=r,offer=o) for s,(r,o) in zip(SIGNALS,self.decisions,strict=True)]


def single(arm):
    signal,route,offer = arm
    return Rule(0 if signal=="now" else DEADLINE,((route,offer),)*len(SIGNALS),signal)


def cohort(pool,seed,rep,split="test"):
    """Reproduce the prior calendar exactly in test. Isolate all timing draws."""
    sample = Random(f"calls/test/{seed}/{rep}" if split=="test" else f"reach/{split}/{seed}/{rep}")
    timing = Random(f"windows/{split}/{seed}/{rep}")
    order = list(pool)
    sample.shuffle(order)
    for i,p in enumerate(order):
        yield situation(sample,p,7*(i//5)),conditions(timing)


@dataclass
class Outcomes:
    cleared: int = 0
    calls: int = 0
    accepted: int = 0
    early: int = 0

    def record(self, path):
        if path.reason=="manual_outreach_hold":
            return
        self.cleared += 1
        self.calls += int(bool(path.days) and path.days[0]<=365)
        self.accepted += int(path.accepted(365))
        self.early += int(path.accepted(180))

    def as_dict(self):
        return dict(cleared=self.cleared,calls=self.calls,accepted=self.accepted,by180=self.early,
                    reach=self.calls/self.cleared if self.cleared else None)

    def score(self,weight):
        if weight is None:
            return self.calls,self.accepted,self.early
        return self.accepted+weight*self.calls,self.early,self.calls

    def beats_target(self):
        return 100*self.calls > 56*self.cleared


def explore(pool,seed,wave,world,include_fixed):
    fixed = {a:Outcomes() for a in ARMS} if include_fixed else {}
    table = {wait:{s:{a:Outcomes() for a in ACTIONS} for s in SIGNALS} for wait in WAIT}
    for i in range(wave):
        for case,draws in cohort(pool,seed,i,"explore"):
            if case.draws[0]<.08:
                continue
            events = calendar(case.profile,draws,world)
            cache = {}
            for wait in WAIT:
                window = first(events,wait)
                if window not in cache:
                    cache[window] = {a:attempt(case,draws,window,a,world).path for a in ACTIONS}
                for a,outcome in table[wait][window.signal].items():
                    outcome.record(cache[window][a])
            if include_fixed:
                for s in SIGNALS:
                    window = first(events,DEADLINE,s)
                    if window not in cache:
                        cache[window] = {a:attempt(case,draws,window,a,world).path for a in ACTIONS}
                    for a,path in cache[window].items():
                        fixed[(s,*a)].record(path)
    return fixed,table


def candidates(table):
    """Choose only from outcomes grouped by the event known at decision time."""
    options = {}
    for wait,signals in table.items():
        for weight in WEIGHTS:
            decisions = []
            total = Outcomes()
            for s in SIGNALS:
                group = signals[s]
                pick = max(group,key=lambda a:group[a].score(weight))
                if group[pick].cleared<100:
                    pick = ("owner","license")
                decisions.append(pick)
                outcome = group[pick]
                total.cleared += outcome.cleared
                total.calls += outcome.calls
                total.accepted += outcome.accepted
                total.early += outcome.early
            options[Rule(wait,tuple(decisions))] = total
    return options


def train(pool,seed,wave=WAVE):
    """Select in exploration, check once in a separate wave, then freeze for test."""
    if type(wave) is not int or not 1<=wave<=1500:
        raise ValueError("Use 1 to 1500 training batches per wave.")
    fixed,table = explore(pool,seed,wave,WORLDS["base"],True)
    best = max(fixed,key=lambda a:fixed[a].score(0))
    choices = candidates(table)
    license_rule = max(choices,key=lambda r:choices[r].score(0))
    talk_rule = max(choices,key=lambda r:choices[r].score(None))
    proposed = {"fixed":(single(best),fixed[best],"base"),
                "yield":(license_rule,choices[license_rule],"base"),
                "reach":(talk_rule,choices[talk_rule],"base")}
    # The same constrained search is attempted in two declared training settings.
    # Explicitly preserve no-solution cases instead of relaxing the conversation bar.
    constrained = {}
    for name in ("base","network"):
        pool_choices = choices if name=="base" else candidates(explore(pool,seed,wave,WORLDS[name],False)[1])
        qualified = [rule for rule,stats in pool_choices.items() if stats.beats_target()]
        constrained[name] = dict(candidates=len(pool_choices),qualified=len(qualified))
        if qualified:
            selected = max(qualified,key=lambda r:pool_choices[r].score(0))
            proposed["balanced" if name=="base" else "access"] = selected,pool_choices[selected],name

    checks = {k:Outcomes() for k in proposed}
    for i in range(wave):
        for case,draws in cohort(pool,seed,i,"confirm"):
            for k,(rule,_,name) in proposed.items():
                world = WORLDS[name]
                window,action = rule.choose(calendar(case.profile,draws,world))
                checks[k].record(attempt(case,draws,window,action,world).path)
    selected,log = {},{}
    for key,(rule,training,world) in proposed.items():
        confirmed = checks[key]
        constrained_rule = key in ("balanced","access")
        keep = not constrained_rule or (confirmed.beats_target() and confirmed.cleared>=100)
        log[key] = dict(world=world,deadline=rule.deadline,only=rule.only,actions=rule.mapping(),
                        explore=training.as_dict(),confirmation=confirmed.as_dict(),included=keep)
        if keep:
            selected[key] = rule
    return selected,dict(namespace="simulation",synthetic=True,automatic_activation=False,seed=seed,
                         batches_per_wave=wave,maturity_days=365,selection=log,search=constrained)
