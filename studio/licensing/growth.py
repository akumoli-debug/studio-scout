"""Run the local, simulated growth-call study with no transfer or operator updates."""
import argparse
from collections import Counter
from dataclasses import asdict
from math import ceil
from pathlib import Path
from random import Random
from statistics import mean, median

from .__main__ import PROJECT, encode
from . import planning
from .growth_calls import MENU, CONTROL, BUNDLES, Bundle, arm_list, profile, rehearsal
from .growth_learning import train, small_trial
from .growth_market import STAGES, DAYS, HORIZON, WORLDS, situation, simulate, adapt
from .. import review


def percentile(items, q):
    ordered = sorted(items)
    return ordered[max(0,ceil(len(ordered)*q)-1)] if ordered else None


def _day(counter, horizon):
    n = sum(n for day,n in counter.items() if day<=horizon)
    cumulative = 0
    for day,count in sorted(counter.items()):
        cumulative += count
        if n and cumulative*2>=n:
            return day
    return None


class Summary:
    def __init__(self):
        self.times = {stage:Counter() for stage in STAGES}
        self.closed = Counter()
        self.states = Counter()
        self.counts = []
        self.current = 0
        self.earliest = []
        self.first = None

    def log(self, path):
        for stage,day in zip(STAGES,path.days):
            self.times[stage][day] += 1
        if path.days:
            self.closed[path.end] += 1
        if path.accepted():
            self.current += 1
            self.first = min(self.first or path.end, path.end)
        state = ("pending" if path.pending(HORIZON) else "awaiting_call" if path.end>HORIZON
                 else path.reason)
        self.states[state] += 1

    def end_cohort(self):
        self.counts.append(self.current)
        if self.first is not None:
            self.earliest.append(self.first)
        self.current,self.first = 0,None

    def report(self):
        n = len(self.counts)
        def through(hist,d):
            return sum(count for time,count in hist.items() if time<=d)/n
        curve = []
        for d in DAYS:
            totals = {stage:through(hist,d) for stage,hist in self.times.items()}
            curve.append(dict(day=d,**totals,pending=round(totals["called"]-through(self.closed,d),6)))
        return dict(curve=curve,mean=mean(self.counts),median=median(self.counts),
                    p10=percentile(self.counts,.10),p90=percentile(self.counts,.90),
                    zero=self.counts.count(0)/n,first_day=percentile(self.earliest,.50),
                    sign_day=_day(self.times["signed"],HORIZON),accept_day=_day(self.times["accepted"],HORIZON),
                    stage_days={stage:_day(hist,HORIZON) for stage,hist in self.times.items()},
                    day365_median=_day(self.times["accepted"],365),
                    states={k:v/n for k,v in sorted(self.states.items())})


def compare(left,right):
    diff = [a-b for a,b in zip(left.counts,right.counts,strict=True)]
    return dict(wins=sum(v>0 for v in diff),ties=diff.count(0),losses=sum(v<0 for v in diff),
                mean_delta=mean(diff),p10=percentile(diff,.1),p90=percentile(diff,.9))


def evaluate(rows,fixed,policy,seed,runs,refit=None):
    """Assign the same launch slot, motivations, permissions and timing draws to all arms."""
    if len({r["id"] for r in rows})!=len(rows):
        raise ValueError("Require unique study records.")
    pool = [p for row in sorted(rows,key=lambda r:r["id"]) if (p:=profile(row)) is not None]
    return _evaluate(pool,fixed,policy,seed,runs,refit)


def _evaluate(pool,fixed,policy,seed,runs,refit):
    if not pool:
        raise ValueError("No eligible desk profiles.")
    if type(runs) is not int or not 2<=runs<=5000:
        raise ValueError("Choose 2 to 5000 repeated cohorts.")
    matrix = {a:Summary() for a in BUNDLES}
    swaps = {arm:{key:Bundle(**{**asdict(CONTROL),key:getattr(arm,key)}) for key in MENU}
             for arm in BUNDLES}
    tracking = {world:{k:Summary() for k in ("control","fixed","learned")} for world in WORLDS}
    checks = {world:{k:Summary() for k in ("new_training","route_only","question_only","offer_only")}
              for world in WORLDS}
    for rep in range(runs):
        rng = Random(f"calls/test/{seed}/{rep}")
        random_order = list(pool)
        rng.shuffle(random_order)
        for index,p in enumerate(random_order):
            case = situation(rng,p,(index//5)*7)
            dynamic = adapt(policy,case)
            plans = dict(control=CONTROL,fixed=fixed,learned=dynamic)
            for bundle,summary in matrix.items():
                summary.log(simulate(case,bundle))
            for world,results in tracking.items():
                for kind,summary in results.items():
                    summary.log(simulate(case,plans[kind],world))
                fresh = adapt(refit[world],case) if refit else dynamic
                checks[world]["new_training"].log(simulate(case,fresh,world))
                for field,swap in swaps[dynamic].items():
                    checks[world][field+"_only"].log(simulate(case,swap,world))
        for summary in matrix.values():
            summary.end_cohort()
        for results in [*tracking.values(),*checks.values()]:
            for summary in results.values():
                summary.end_cohort()
    table = [dict(**asdict(k),result=v.report()) for k,v in matrix.items()]
    table.sort(key=lambda r:-r["result"]["mean"])
    marginal = {k:{a:round(mean(t["result"]["mean"] for t in table if t[k]==a),6)
                   for a in axis} for k,axis in MENU.items()}
    scenarios,counts = [],{}
    for world,results in tracking.items():
        label,description = WORLDS[world]
        scenarios.append(dict(id=world,label=label,description=description,
                              policies={k:v.report() for k,v in results.items()},
                              sensitivity={k:v.report() for k,v in checks[world].items()},
                              learned_vs_control=compare(results["learned"],results["control"]),
                              learned_vs_fixed=compare(results["learned"],results["fixed"])))
        counts[world] = {k:v.counts for k,v in results.items()}
    return len(pool),table,marginal,scenarios,counts


@planning.calibrated
def experiment(seed=41,runs=1000,profiles=None,**training):
    # The model cannot access the study labels or names during training or confirmation.
    fixed,policy,choices,history = train(seed,**training)
    refit = {"base":policy}
    history["scenario_training"] = {}
    for world in WORLDS:
        if world != "base":
            _, updated, table, log = train(seed+1,market=world,**training)
            refit[world] = updated
            history["scenario_training"][world] = dict(choices=table,training=log)
    as_of,rows,pool = planning.population(profiles)
    eligible,table,marginal,scenarios,counts = _evaluate(pool,fixed,policy,seed,runs,refit)
    result = dict(namespace="simulation",synthetic=True,automatic_activation=False,sending_enabled=False,
                  purchasing_enabled=False,initial_review_only=True,seed=seed,profiles_as_of=as_of,
                  days=DAYS,runs=runs,total=len(rows),eligible=eligible,active_days=HORIZON,arms=arm_list(),
                  assigned=history["assigned"],small_trial=small_trial(seed,eligible),
                  control=asdict(CONTROL),chosen=asdict(fixed),worlds=scenarios,matrix=table,
                  marginal=marginal,learning=choices,cards=[rehearsal(row,policy) for row in rows] if profiles is None else [])
    return result,dict(history,paired_test_counts=counts)


def build(destination,seed=41,runs=1000,**training):
    dest = Path(destination).resolve()
    if dest.exists() or (dest.is_relative_to(PROJECT) and not dest.is_relative_to(PROJECT/"growth_lab")):
        raise ValueError("Choose a fresh directory under growth_lab/ or a new temporary path.")
    template = Path(__file__).with_name("growth.html").read_text(encoding="utf-8")
    if template.count("__GROWTH_DATA__")!=1:
        raise ValueError("Check the growth report template.")
    report,audit = experiment(seed,runs,**training)
    template = planning.replay_page(template,report)
    payload = encode(report).replace("<","\\u003c")
    dest.mkdir(parents=True,exist_ok=False)
    review.write(dest/"results.json",report)
    review.write(dest/"learning.json",audit)
    (dest/"Growth.html").write_text(template.replace("__GROWTH_DATA__",payload),encoding="utf-8")
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--seed",type=int,default=41)
    parser.add_argument("--runs",type=int,default=1000)
    parser.add_argument("--profiles",type=Path)
    parser.add_argument("--calibration",type=Path)
    args = parser.parse_args()
    result = build(args.out,args.seed,args.runs,profiles=args.profiles,calibration=args.calibration)
    print("Fictional growth calls. No contact, offer, approval or license.")
    print("Training-selected bundle",result["chosen"])
    for world in result["worlds"]:
        print(world["label"],{k:r["mean"] for k,r in world["policies"].items()})
    print(args.out/"Growth.html")
