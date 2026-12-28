"""Matched, offline timing, offer and conversation experiment. No external actions."""
import argparse
from bisect import bisect_left
from collections import Counter
from dataclasses import replace
from math import sqrt
from pathlib import Path
from random import Random
from statistics import mean, median, stdev

from .. import review
from .__main__ import PROJECT, encode
from . import planning
from .growth_market import Path as Outcome, adapt, simulate
from .speed import at_reach, bid_if_reached, prior_policy
from .speed_agents import PARALLEL, reschedule
from .reach_cards import cards
from .reach_learning import TARGET, WAVE, cohort, train
from .reach_market import (ARMS, SIGNALS, OFFERS, ROUTES, WORLDS, EVENTS, Attempt, attempt,
                           calendar, conditions, first, DEADLINE, Window)

MONTH_END = (31,59,90,120,151,181,212,243,273,304,334,365)
LABELS = {"prior":"Prior adaptive approach","bid":"56% assumption","untimed":"Untimed bid",
          "fixed":"Single approach","yield":"License learner","reach":"Conversation learner",
          "balanced":"Target in base market","access":"Target with strong access",
          "routes":"Compare both routes","volume":"Both routes for calls",
          "patient":"Extended event watch","more":"Extended watch for calls"}
DOUBLE = {"routes","volume","patient","more"}
EXTENDED = {"patient","more"}
REFERENCES = {
    "prior":"Replayed earlier adaptive approach with parallel buyer preparation. Held constant for comparison.",
    "bid":"Earlier one-scene fee model with 56% assigned conversation probability and midpoint conversion. This is a benchmark only.",
    "untimed":"A fixed as-is fee through a direct business route. Uses 21% assumed conversation probability and midpoint conversion.",
}


def ratio(a,b):
    return a/b if b else None


def description(key,rule):
    if key=="fixed":
        route,offer = rule.decisions[0]
        return (f"{SIGNALS[rule.only][0]} · {ROUTES[route][0]} · {OFFERS[offer][0]}. "
                f"Wait at most {rule.deadline} days, then use the same route and offer.")
    lead = {
        "yield":"Maximize accepted licenses by day 365.",
        "reach":"Maximize unique decision conversations.",
        "balanced":"Best annual yield among candidates above 56% in both base training waves.",
        "access":"Best yield among candidates above 56% in both strong-access training waves. Requires an unverified partner network.",
        "routes":"Use the license learner’s offers. Check both channels for prior permission before choosing one.",
        "volume":"Use the conversation learner’s offers. Check both channels in parallel and use at most one.",
        "patient":"Use both route checks. Only if there was no earlier signal, watch another 90 days before the single approach. Assumes new event opportunities.",
        "more":"Use conversation-focused offers and both permission checks. Extend the watch only for studios without a prior event.",
    }[key]
    return f"{lead} Use the first verified event or fall back after {rule.deadline} days."


class Totals:
    """Every cleared profile remains in the denominator, even without an available route."""
    def __init__(self):
        self.stage = Counter()
        self.outcomes = Counter()
        self.triggers = {s:Counter() for s in SIGNALS}
        self.months = [0]*12
        self.completed = []
        self.batch_calls = self.batch_done = 0
        self.reach_counts = []
        self.annual = []
        self.above = 0

    def log(self,observation):
        path, signal, route = observation
        if path.reason=="manual_outreach_hold":
            return
        d = path.days
        self.stage["cleared"] += 1
        self.stage["windows"] += int(signal in EVENTS)
        self.stage["warm"] += int(route in ("desk","partner"))
        self.outcomes["pending" if path.end>365 else path.reason] += 1
        called = bool(d) and d[0]<=365
        self.batch_calls += int(called)
        self.stage["calls"] += int(called)
        self.stage["quotes"] += int(len(d)>=3 and d[2]<=365)
        self.stage["signed"] += int(len(d)>=4 and d[3]<=365)
        done = path.accepted(365)
        if signal:
            t = self.triggers[signal]
            t["cleared"] += 1
            t["calls"] += int(called)
            t["accepted"] += int(done)
        if done:
            self.batch_done += 1
            self.completed.append(path.end)
            self.months[bisect_left(MONTH_END,path.end)] += 1
            self.stage["accepted180"] += int(path.end<=180)

    def finish(self,cleared):
        self.reach_counts.append((self.batch_calls,cleared))
        self.above += int(100*self.batch_calls>56*cleared)
        self.annual.append(self.batch_done)
        self.batch_calls = self.batch_done = 0

    def report(self,denom,eligible,total,prior):
        n = len(self.annual)
        if self.stage["cleared"]!=denom or len(prior.annual)!=n:
            raise AssertionError("Opportunity denominator changed.")
        diff = [(a-b)/12 for a,b in zip(self.annual,prior.annual,strict=True)]
        margin = 1.96*stdev(diff)/sqrt(n)
        annual = len(self.completed)/n
        called = self.stage["calls"]
        # Ratio of sums, with batches as the independent simulation units.
        reach = ratio(called,denom)
        interval = None
        if reach is not None:
            half_width = 1.96*stdev(c-reach*d for c,d in self.reach_counts)*sqrt(n)/denom
            interval = [max(0,reach-half_width),min(1,reach+half_width)]
        return dict(calls=called/n,reach=reach,reach_mc_interval=interval,eligible_rate=called/(n*eligible),
                    all_rate=called/(n*total),over=self.above/n,windows=ratio(self.stage["windows"],denom),
                    warm=ratio(self.stage["warm"],denom),quotes=self.stage["quotes"]/n,
                    signed=self.stage["signed"]/n,accepted=annual,monthly=annual/12,
                    curve=[value/n for value in self.months],zero=self.annual.count(0)/n,
                    accepted180=self.stage["accepted180"]/n,
                    median_day=median(self.completed) if self.completed else None,
                    outcomes={k:v/n for k,v in sorted(self.outcomes.items())},
                    paired_monthly_delta=mean(diff),mc_interval=[mean(diff)-margin,mean(diff)+margin],
                    triggers={s:dict(cleared=t["cleared"]/n,reach=ratio(t["calls"],t["cleared"]),
                                     accepted=t["accepted"]/n,monthly=t["accepted"]/n/12)
                              for s,t in self.triggers.items() if t["cleared"]})


def names(items):
    return {key:dict(label=a,detail=b) for key,(a,b) in items.items()}


def extension(arrivals,profile,later,quiet_draw,world):
    """Never defer a verified event in hopes of a better one. No repeat attempts."""
    if arrivals or quiet_draw<world.quiet:
        return arrivals
    return [Window(w.signal,w.day+DEADLINE) for w in calendar(profile,later,world)]


def replication(pool,seed,runs,methods,prior,total):
    """After the initial 90-day comparison, test longer watches on fresh batches.

    Approval is always required. The last sensitivity withholds an additional 10%
    of deferred opportunities from action, leaving them in the original denominator.
    """
    selected = ("routes","patient","more","quiet","refresh")
    scores = {key:Totals() for key in ("prior",*selected)}
    denom = 0
    for rep in range(runs):
        later_rng = Random(f"extension/check/{seed}/{rep}")
        cleared = 0
        for case,draws in cohort(pool,seed,rep,"extension_check"):
            later,quiet,lapse = conditions(later_rng),later_rng.random(),later_rng.random()
            if case.draws[0]<.08:
                continue
            cleared += 1
            old = reschedule(case,simulate(case,adapt(prior,case)),PARALLEL)
            scores["prior"].log(Attempt(old,"",""))
            events = calendar(case.profile,draws,WORLDS["base"])
            for key in selected:
                world = WORLDS["quiet" if key=="quiet" else "base"]
                rule = methods[key if key in methods else "patient"]
                observed = extension(events,case.profile,later,quiet,world)
                window,action = rule.choose(observed)
                if key=="refresh" and window.day>DEADLINE and lapse<.10:
                    observed_case = Attempt(Outcome((),case.launch+DEADLINE,"review_expired"),"","")
                else:
                    observed_case = attempt(case,draws,window,action,world,backup=True)
                scores[key].log(observed_case)
        for summary in scores.values():
            summary.finish(cleared)
        denom += cleared
    return {k:obj.report(denom,len(pool),total,scores["prior"]) for k,obj in scores.items()}


def evaluate(pool,seed,runs,rules,prior,total):
    """Same scenarios, response uniforms and gates, independent of training outcomes."""
    references = {k:Totals() for k in REFERENCES}
    matrix = {arm:Totals() for arm in ARMS}
    methods = dict(rules,routes=rules["yield"],volume=rules["reach"],
                   patient=replace(rules["yield"],deadline=2*DEADLINE),
                   more=replace(rules["reach"],deadline=2*DEADLINE))
    worlds = {name:{key:Totals() for key in methods} for name in WORLDS}
    offers = {wid:{o:Totals() for o in OFFERS} for wid in ("base","unmatched")}
    # An intervention on the frequency of permitted channels, not an assumed
    # conversation probability. Repeat the same calendar at each access level.
    sensitivity = {factor:{k:Totals() for k in ("yield","reach","routes","volume")}
                   for factor in (.5,.75,1,1.25,1.5,1.75,2)}
    scenarios = {x:replace(WORLDS["base"],network=x) for x in sensitivity}
    all_results = [*references.values(),*matrix.values(),
                   *(x for group in (*worlds.values(),*sensitivity.values(),*offers.values()) for x in group.values())]
    denom = 0
    for rep in range(runs):
        cleared = 0
        later_rng = Random(f"extension/{seed}/{rep}")
        for case,draws in cohort(pool,seed,rep):
            later,quiet = conditions(later_rng),later_rng.random()
            if case.draws[0]<.08:
                continue
            cleared += 1
            old = reschedule(case,simulate(case,adapt(prior,case)),PARALLEL)
            references["prior"].log(Attempt(old,"",""))
            conditional = bid_if_reached(case,.5)
            for key,reach in (("bid",TARGET),("untimed",planning.response(.21))):
                references[key].log(Attempt(at_reach(case,conditional,reach),"",""))
            base_events = calendar(case.profile,draws,WORLDS["base"])
            for signal in SIGNALS:
                w = first(base_events, DEADLINE, signal)
                for route in ROUTES:
                    for offer in OFFERS:
                        matrix[signal,route,offer].log(attempt(case,draws,w,(route,offer),WORLDS["base"]))
            for wid,results in worlds.items():
                world = WORLDS[wid]
                arrivals = calendar(case.profile,draws,world)
                extended = extension(arrivals,case.profile,later,quiet,world)
                if wid in offers:
                    window,(channel,_) = methods["patient"].choose(extended)
                    for offer,score in offers[wid].items():
                        score.log(attempt(case,draws,window,(channel,offer),world,backup=True))
                for key,summary in results.items():
                    window,action = methods[key].choose(extended if key in EXTENDED else arrivals)
                    summary.log(attempt(case,draws,window,action,world,key in DOUBLE))
            for factor,results in sensitivity.items():
                for key,summary in results.items():
                    window,action = methods[key].choose(base_events)
                    summary.log(attempt(case,draws,window,action,scenarios[factor],key in ("routes","volume")))
        denom += cleared
        for summary in all_results:
            summary.finish(cleared)

    def summarize(obj):
        return obj.report(denom,len(pool),total,references["prior"])

    anchors = [dict(id=k,label=LABELS[k],detail=REFERENCES[k],**summarize(obj))
               for k,obj in references.items()]
    for item in anchors:
        item["windows"]=item["warm"]=None
    result = []
    for wid,results in worlds.items():
        rows = [dict(id=k,label=LABELS[k],detail=description(k,methods[k]),**summarize(obj))
                for k,obj in results.items()]
        swaps = [dict(offer=o,**summarize(obj)) for o,obj in offers.get(wid,{}).items()]
        result.append(dict(id=wid,label=WORLDS[wid].label,detail=WORLDS[wid].detail,
                           rows=anchors+rows,offer_comparison=swaps))
    table = [dict(signal=s,route=r,offer=o,**summarize(obj)) for (s,r,o),obj in matrix.items()]
    table.sort(key=lambda row:(-row["monthly"],-row["accepted180"]))
    ladder = [dict(factor=factor,rows=[dict(id=k,**summarize(c)) for k,c in group.items()])
              for factor,group in sensitivity.items()]
    return denom/runs,result,table,ladder,replication(pool,seed,runs,methods,prior,total)


@planning.calibrated
def experiment(seed=41,runs=1000,wave=WAVE,profiles=None):
    if type(runs) is not int or not 2<=runs<=5000:
        raise ValueError("Use 2 to 5000 fresh simulated batches.")
    date,rows,pool = planning.population(profiles)
    rules,log = train(pool,seed,wave)
    cleared,worlds,matrix,ladder,check = evaluate(pool,seed,runs,rules,prior_policy(),len(rows))
    pairings = {k:rule.mapping() for k,rule in rules.items() if not rule.only}
    pairings.update(routes=pairings["yield"],volume=pairings["reach"],patient=pairings["yield"],
                    more=pairings["reach"])
    report = dict(namespace="simulation",synthetic=True,automatic_activation=False,sending_enabled=False,
                  purchasing_enabled=False,clearance_granted=False,human_review_only=True,
                  seed=seed,runs=runs,total=len(rows),eligible=len(pool),cleared=cleared,target=TARGET,
                  profiles_as_of=date,signals=names(SIGNALS),routes=names(ROUTES),offers=names(OFFERS),
                  worlds=worlds,matrix=matrix,policy=pairings["yield"],policy_extra=pairings["reach"],
                  pairings=pairings,sensitivity=ladder,cards=cards(rows) if profiles is None else [],training=log,replication=check)
    return report


def build(destination,seed=41,runs=1000,profiles=None,calibration=None):
    dest=Path(destination).resolve()
    if dest.exists() or (dest.is_relative_to(PROJECT) and not dest.is_relative_to(PROJECT/"reach_lab")):
        raise ValueError("Use a fresh folder under reach_lab/ or a new temporary folder.")
    template = Path(__file__).with_name("reach.html").read_text(encoding="utf-8")
    if template.count("__REACH_DATA__")!=1:
        raise ValueError("Check the reach dashboard template.")
    report=experiment(seed,runs,profiles=profiles,calibration=calibration)
    template=planning.replay_page(template,report)
    page=template.replace("__REACH_DATA__",encode(report).replace("<","\\u003c"))
    dest.mkdir(parents=True,exist_ok=False)
    review.write(dest/"results.json",report)
    (dest/"Reach.html").write_text(page,encoding="utf-8")
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--seed",type=int,default=41)
    parser.add_argument("--runs",type=int,default=1000)
    parser.add_argument("--profiles",type=Path)
    parser.add_argument("--calibration",type=Path)
    args=parser.parse_args()
    result=build(args.out,args.seed,args.runs,args.profiles,args.calibration)
    from .reach_market import CHANNEL, MATCH
    print("Historical simulation only. The 56% threshold is a modeled break-even. Use accepted deliveries and hours for decisions.")
    matches=sum(item["route"]==CHANNEL[item["signal"]] and item["offer"]==MATCH[item["signal"]] for item in result["policy"])
    print(f"{matches} of {len(result['policy'])} yield pairings match the assumed channel and offer tables.")
    for row in result["worlds"][0]["rows"]:
        cleared="—" if row["reach"] is None else f'{row["reach"]:.2%}'
        print(row["label"],f'{cleared} of cleared, {row["eligible_rate"]:.2%} of eligible, {row["all_rate"]:.2%} of all, {row["monthly"]:.4f} accepted per month')
    print(args.out/"Reach.html")
