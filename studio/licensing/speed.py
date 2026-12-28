"""Offline paired calendar replay and commercial break-even analysis."""
import argparse
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path
from random import Random
from statistics import mean, median

from .__main__ import PROJECT, encode
from . import planning
from .growth import Summary, percentile
from .growth_learning import Policy
from .growth_market import HORIZON, Path as Outcome, adapt, review_path, simulate, situation
from .speed_agents import OFFER, PARALLEL, QUESTION, REVIEWS, Work, plan, reschedule
from .speed_learning import ACTIONS, WAVE, learn, observe
from .. import review

# Each row changes just the indicated preparation or capacity. All other milestones
# and qualification draws are shared across methods within each repetition.
METHODS = {
    "prior": ("Prior process", "Original learned approach, five reviews per week.", Work(), 5),
    "parallel": ("Parallel preparation", "Prepare price options and contract inputs during scoping. Five reviews per week.", PARALLEL, 5),
    "pricing": ("Price options only", "Move up to four days of buyer pricing work into scoping.", Work(4), 5),
    "paper": ("Contract inputs only", "Prepare up to ten days of buyer paperwork before the quote.", Work(0,10), 5),
    "scoped": ("Wait for confirmed scope", "Start buyer paperwork only after scope is confirmed, while waiting for the quote.", Work(0,10,after_scope=True), 5),
    "limited": ("Limited overlap", "If only two days of contract preparation can overlap, keep everything else sequential.", Work(0,2), 5),
    "capacity": ("Extra reviewers", "Ten reviews weekly. Requires twice the starting capacity.", Work(), 10),
    "both": ("Both changes", "Parallel preparation plus twice the review capacity.", PARALLEL, 10),
    "rework": ("Rework stress", "Parallel preparation, then 14 extra days of revisions on every contract review.", Work(4,10,14), 5),
}
LABELS = ("Review queue", "Introduction", "Scheduling", "Scope", "Quote preparation",
          "Quote to signature", "Delivery", "Final review")
# Unknown response is the independent variable. Downstream scenarios use endpoints
# already present in the existing market. No new sales bonus is assumed.
ASSUMPTIONS = {"Direct follow-through":0.0, "Midpoint":0.5, "Strong follow-through":1.0}
REACH = (.21, .30, .36, .45, .60)
BID_PREP = 3


def prior_policy():
    """Freeze the earlier learner before consulting any case in this study."""
    log = review.read(PROJECT/"growth_lab/run/learning.json")
    if (log["namespace"] != "simulation" or log["synthetic"] is not True or
            log["seed"] != 41 or log["history"][-1]["matured_batches"] != 2*log["wave"]):
        raise ValueError("Require the frozen seed-41 simulation policy.")
    return Policy(**log["history"][-1]["policy"])


def intervals(case, path):
    """Directly measure each completed path, including time waiting for its launch."""
    if not path.accepted(365):
        raise ValueError("Use the same completed annual cases throughout.")
    call = path.days[0]
    scheduling = 3 + int(case.draws[4]*19)
    return (case.launch, call-case.launch-scheduling, scheduling,
            *(b-a for a,b in zip(path.days,path.days[1:])))


def stage_report(durations):
    columns = zip(*durations) if durations else [[] for _ in LABELS]
    return [dict(label=label, mean=mean(values) if values else None,
                 median=median(values) if values else None, p90=percentile(values,.90),
                 largest_share=mean(row[i]==max(row) for row in durations) if durations else None)
            for i,(label,values) in enumerate(zip(LABELS, columns, strict=True))]


def bid_if_reached(s, fit):
    """A conditional outcome for computing the response rate required by a bid.

    Zero dialogue credit is assigned until a separate reach draw passes. No bypass
    of simulated manual suppression, studio eligibility, authority or acceptance.
    """
    if fit not in ASSUMPTIONS.values():
        raise ValueError("Choose a declared post-conversation assumption.")
    call = s.launch + BID_PREP + 3 + int(19*s.draws[4])
    raw = review_path(s, call, .55+.18*fit, .65+.17*fit, .59+.17*fit,
                      .68+.07*(s.profile.segment=="qa")+.17*fit)
    return reschedule(s, raw, PARALLEL)


def at_reach(s, conditional, reach):
    if not 0 <= reach <= 1:
        raise ValueError("Invalid reach.")
    if conditional.reason == "manual_outreach_hold" or s.draws[3] < reach:
        return conditional
    return Outcome((),s.launch+BID_PREP+28,"no_response")


class Clock(Summary):
    """Keep all cohorts for time-to-first, even those without any acceptance."""
    def __init__(self):
        super().__init__()
        self.waits = []
        self.completed = []

    def log(self, path):
        super().log(path)
        if path.accepted(365):
            self.completed.append(path.end)

    def end_cohort(self):
        self.waits.append(self.first if self.first is not None else HORIZON)
        super().end_cohort()

    def measures(self):
        result = self.report()
        d = {p["day"]:p for p in result["curve"]}
        return dict(n=len(self.completed), mean_days=mean(self.completed) if self.completed else None,
                    median_days=median(self.completed) if self.completed else None,
                    first_day=result["first_day"], empty=result["zero"], wait180=mean(self.waits),
                    calls=d[180]["called"], scoped=d[180]["scoped"], quoted=d[180]["quoted"], signed=d[180]["signed"],
                    accepted120=d[120]["accepted"], accepted180=result["mean"],
                    accepted365=d[365]["accepted"], pending180=d[180]["pending"],
                    states=result["states"])

    def paired(self, old):
        delta = [a-b for a,b in zip(old.waits,self.waits,strict=True)]
        return dict(earlier=sum(v>0 for v in delta), equal=delta.count(0), later=sum(v<0 for v in delta),
                    mean_days_saved_to_first=mean(delta),
                    annual_delta=(len(self.completed)-len(old.completed))/len(delta))


def break_even(draws, target):
    """Minimum simulated reach to match the count, rounded upward to a whole point."""
    if target == 0:
        return None
    for pct in range(1,101):
        if sum(x < pct/100 for x in draws) >= target:
            return pct/100
    return None


@planning.calibrated
def experiment(seed=41,runs=1000,wave=WAVE,profiles=None):
    if type(runs) is not int or not 2 <= runs <= 5000:
        raise ValueError("Choose 2 to 5000 matched cohorts.")
    policy = prior_policy()
    as_of, rows, pool = planning.population(profiles)
    training = learn(policy,pool,seed,wave)
    tests = [{name:[] for name in ACTIONS} for setting in training]
    times = {k:Clock() for k in METHODS}
    bids = {(k,reach):Clock() for k in ASSUMPTIONS for reach in REACH}
    eligible_draws = {k:{180:[],365:[]} for k in ASSUMPTIONS}
    durations, savings = [], {k:[] for k in times}
    exceptions = Counter()
    for i in range(runs):
        rng = Random(f"calls/test/{seed}/{i}")
        order = list(pool)
        rng.shuffle(order)
        batch = []
        for index,p in enumerate(order):
            case = situation(rng,p,(index//5)*7)
            choice = adapt(policy,case)
            old = simulate(case,choice)
            batch.append((case,old))
            if old.accepted(365):
                durations.append(intervals(case,old))
                if case.draws[14] < .23:
                    exceptions["count"] += 1
                    exceptions["days"] += 30 + int(61*case.draws[15])
            for key,(_,_,work,capacity) in METHODS.items():
                if capacity==5:
                    current,path = case,old
                else:
                    current = replace(case,launch=index//capacity*7)
                    path = simulate(current,choice)
                path = reschedule(current,path,work)
                if (path.reason,len(path.days)) != (old.reason,len(old.days)):
                    raise AssertionError("A calendar intervention changed a decision.")
                if old.accepted(365):
                    savings[key].append(old.end-path.end)
                times[key].log(path)
            for label,fit in ASSUMPTIONS.items():
                conditional = bid_if_reached(case,fit)
                for horizon in eligible_draws[label]:
                    if conditional.accepted(horizon):
                        eligible_draws[label][horizon].append(case.draws[3])
                for reach in REACH:
                    bids[label,reach].log(at_reach(case,conditional,reach))
        for setting,samples in zip(training,tests,strict=True):
            for name,work in ACTIONS.items():
                action = replace(work,rework=setting["rework"]) if work.paperwork else work
                samples[name].append(observe(batch,action,setting["slots"]))
        for summary in (*times.values(), *bids.values()):
            summary.end_cohort()

    for setting,samples in zip(training,tests,strict=True):
        setting["test"] = {name:{k:mean(r[k] for r in items) for k in items[0]}
                           for name,items in samples.items()}
    baseline = times["prior"]
    before = baseline.measures()
    methods = []
    for key,(label,detail,work,capacity) in METHODS.items():
        saved = savings[key]
        starts = before["scoped" if work.after_scope else "calls"] if work.paperwork or work.pricing else 0
        methods.append(dict(id=key, label=label, detail=detail, capacity=capacity, work=asdict(work),
                            early_cases=starts,
                            saved_days=mean(saved) if saved else None, paired_n=len(saved),
                            p10_saved=percentile(saved,.10), p90_saved=percentile(saved,.90),
                            paired=times[key].paired(baseline), **times[key].measures()))
    results = [dict(assumption=k,reach=r,paired=c.paired(baseline),**c.measures())
               for (k,r),c in bids.items()]
    thresholds = [dict(assumption=k, reach180=break_even(d[180],sum(baseline.counts)),
                       reach365=break_even(d[365],len(baseline.completed)),
                       parallel180=break_even(d[180],sum(times["parallel"].counts)),
                       parallel365=break_even(d[365],len(times["parallel"].completed)))
                  for k,d in eligible_draws.items()]
    return dict(namespace="simulation", synthetic=True, sending_enabled=False, purchasing_enabled=False,
                automatic_activation=False, clearance_granted=False, human_review_only=True,
                seed=seed,runs=runs,policy_seed=41, profiles_as_of=as_of, total=len(rows),eligible=len(pool),
                completed=len(durations), stages=stage_report(durations), methods=methods, bids=results,
                thresholds=thresholds, learning=training, bid_prep=BID_PREP, loss_denominator="per cohort",
                losses={**{k:before["states"].get(k,0) for k in ("no_response","fit_unverified")},
                        "called":before["calls"]},
                extended_cases=exceptions["count"], extended_days=exceptions["days"],
                plans=[plan(row) for row in rows] if profiles is None else [], reviews=REVIEWS, question=QUESTION, offer=OFFER)


def build(destination,seed=41,runs=1000,profiles=None,calibration=None):
    dest = Path(destination).resolve()
    if dest.exists() or (dest.is_relative_to(PROJECT) and not dest.is_relative_to(PROJECT/"speed_lab")):
        raise ValueError("Use a fresh report folder under speed_lab/ or a temporary directory.")
    template = Path(__file__).with_name("speed.html").read_text(encoding="utf-8")
    if template.count("__SPEED_DATA__")!=1:
        raise ValueError("Inspect the local report template.")
    result = experiment(seed,runs,profiles=profiles,calibration=calibration)
    template = planning.replay_page(template,result)
    html = template.replace("__SPEED_DATA__",encode(result).replace("<","\\u003c"))
    dest.mkdir(parents=True,exist_ok=False)
    review.write(dest/"results.json",result)
    (dest/"Speed.html").write_text(html,encoding="utf-8")
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--seed",type=int,default=41)
    parser.add_argument("--runs",type=int,default=1000)
    parser.add_argument("--profiles",type=Path)
    parser.add_argument("--calibration",type=Path)
    args=parser.parse_args()
    result=build(args.out,args.seed,args.runs,args.profiles,args.calibration)
    print("Synthetic only. No contact, payment, sale or approval.")
    for m in result["methods"]:
        print(m["label"],"days saved per matched license",m["saved_days"],"accepted at day 180",m["accepted180"])
    print(args.out/"Speed.html")
