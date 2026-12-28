"""Paired diagnostic and prospective verification experiments on the frozen channel study."""
import argparse
from collections import Counter
import csv
from dataclasses import asdict, dataclass
import json
from math import prod, sqrt
from pathlib import Path
from random import Random
from statistics import median, stdev

from . import channel_trial as trial, freelancer_trial as prior
from .growth_calls import profile
from .growth_market import STAGES, Path as Journey, review_path
from .holder_research import screen
from .planning import population
from .speed_agents import PARALLEL, reschedule

METHODS = {
    "direct": "Studio title and entity check",
    "desk": "Licensing desk and standard terms",
    "publisher": "Publisher and developer mandate split",
    "partner": "Studio-approved intermediary",
    "inbound": "Private seller nomination",
    "archive": "Reverted title and current holder",
}
LABELS = {
    "legacy":"Original all-channel workflow",
    "tracked":"Document authority on the call",
    **METHODS,
    "gaps":"Research unresolved routes only",
    "routed":"Research the relevant holder first",
    "terms":"Narrow scope and commercial terms only",
    "gap_terms":"Unresolved routes plus narrower terms",
    "combined":"Holder research plus narrower terms",
}
# Pure coverage sensitivity. This is never an operator option.
CEILING = "all_gaps_permitted"
HORIZONS = (180,365)
CHECK = 6
RECEIPT = 12
TERMS = 10
PROOF = .90
ELIGIBLE = .35
PERMISSION = .70


@dataclass(frozen=True)
class World:
    label: str
    availability: float
    response: float  # only when a permitted, documented route was located
    scope_delta: float
    quote_delta: float
    buyer_delta: float
    receipt: float = PROOF
    extra_days: int = 3


WORLDS = {
    "pilot": World("Possible benefit",ELIGIBLE,.31,.08,.06,.05),
    "access": World("Better access only",ELIGIBLE,.21,0,0,0),
    "flat": World("No incremental access or response",0,.21,0,0,0),
    "burden": World("Extra paperwork deters sellers",.15,.16,-.05,-.05,-.03,.75,14),
    "strong": World("Strong opt-in demand",.55,.41,.12,.10,.08),
}
# Reuse historical time assumptions down to the failed attempts.
COST = {k:trial.MANUAL[k]-v for k,(_,v) in trial.TASKS.items()}


@dataclass(frozen=True)
class Case:
    situation: object
    access: object
    method: str
    draws: tuple


@dataclass(frozen=True)
class Result:
    path: Journey
    contact: bool
    verified: bool
    extra: bool
    minutes: int


def frame():
    cards = screen()
    day, source, pool = population()
    methods = {r["id"]:r["method"] for r in cards}
    labels = [methods[r["id"]] for r in sorted(source,key=lambda r:r["id"]) if profile(r)]
    if (len(cards)!=30 or len(pool)!=25 or len(labels)!=len(pool) or
            any(k not in METHODS for k in labels) or sum(bool(r["hold"]) for r in cards)!=5):
        raise ValueError("Study holds changed. Review the original cohort before replay.")
    return day,cards,pool,labels


def cases(pool, labels, seed, rep):
    order=list(range(len(pool)))
    Random(f"calls/test/{seed}/{rep}").shuffle(order)
    additional=Random(f"authority/{seed}/{rep}")
    for index,(s,a) in zip(order,trial.batch(pool,seed,rep),strict=True):
        if s.profile!=pool[index]:
            raise ValueError("Mismatched studio draw.")
        yield Case(s,a,labels[index],tuple(additional.random() for _ in range(3)))


def simulate(case, strategy, world):
    """One opportunity. No retries or changes to underlying approval or technical gates."""
    s,a,method,z=case.situation,case.access,case.method,case.draws
    u=s.draws
    direct,tip,permit,referral,freelance=trial.routes(s,a,trial.DEFAULTS,"base")
    minutes=COST["screen"]+COST["check"]*(tip+referral)
    if u[0]<.08:
        return Result(Journey((),s.launch,"manual_hold"),False,False,False,minutes)
    tracking=strategy not in ("legacy",CEILING)
    gap=not (direct or permit or freelance)
    research=strategy in ("routed","combined",method) or (strategy in ("gaps","gap_terms") and gap)
    narrow=strategy in ("terms","combined","gap_terms")
    found=research and z[0]<world.availability and z[1]<PERMISSION
    extra=gap and (found or strategy==CEILING)
    minutes+=CHECK*research
    if not (direct or permit or freelance or extra):
        return Result(Journey((),s.launch,"no_route"),False,False,False,minutes)
    start=s.launch+3+7*(not direct)+world.extra_days*research
    minutes+=COST["approach"]+COST["introduction"]*(not direct)
    if u[3]>=(world.response if found else trial.DEFAULTS["response"]):
        return Result(Journey((),start+28,"no_response"),True,False,extra,minutes)
    call=start+3+int(19*u[4])
    minutes+=COST["discussion"]+RECEIPT*tracking+TERMS*narrow
    # A current mandate and per-kind references confirm a person can discuss the request.
    # Actual grant, buyer, reproduction and final decisions remain the original independent draws.
    verified=tracking and (found or z[2]<world.receipt)
    raw=review_path(s,call,.64+world.scope_delta*narrow,.735+world.quote_delta*narrow,
                    .675+world.buyer_delta*narrow,.765+.07*(s.profile.segment=="qa"))
    path=reschedule(s,raw,PARALLEL)
    if tracking and not verified and len(path.days)>=2:
        path=Journey(path.days[:2],path.days[1],"missing_authority")
    if len(path.days)>=2:
        minutes+=COST["coverage"]
        if path.reason!="missing_authority":
            minutes+=COST["quote"]
    if len(path.days)>=3:
        minutes+=COST["signature"]
    if len(path.days)>=4:
        minutes+=COST["delivery"]
    return Result(path,True,verified,extra,minutes)


def diagnostic(batches,pool):
    reasons,failed,farthest,hist=Counter(),Counter(),Counter(),Counter()
    dates=[]
    with_rights_hold=0
    by_stage=Counter()
    for batch in batches:
        paths=[r.path for r in batch]
        if any(p.end>365 for p in paths):
            raise ValueError("Revisit endpoint censoring before attributing losses.")
        wins=sum(p.accepted(365) for p in paths)
        hist[wins]+=1
        reasons.update(p.reason for p in paths)
        dates.extend(p.end for p in paths if p.accepted(365))
        by_stage["contacted"]+=sum(r.contact for r in batch)
        for p in paths:
            by_stage.update(STAGES[:len(p.days)])
        if wins:
            continue
        failed.update(p.reason for p in paths)
        with_rights_hold+=any(p.reason=="rights_or_recipient_hold" for p in paths)
        depth=max(len(p.days) for p in paths)
        stage=STAGES[depth-1] if depth else ("contacted" if any(r.contact for r in batch) else "unreached")
        farthest[stage]+=1
    # Exact annual expectation under the historical independent draws, excluding five fixed holds.
    access=.92*(.70+.30*(1-(1-.50*.70)*(1-.25*.50)))
    probs=[access*.21*(.84 if p.team_clue else .53)*(.90 if p.sales_clue else .67)*
           .64*.735*.91*.675*.82*.95*.92*(.765+.07*(p.segment=="qa"))*.94 for p in pool]
    return dict(stage_totals=dict(by_stage),reasons=dict(reasons),zero_reasons=dict(failed),
                zero_farthest=dict(farthest),zero_with_rights_hold=with_rights_hold,
                histogram={str(k):v for k,v in sorted(hist.items())},
                expected_accepted=sum(probs),probability_zero=prod(1-p for p in probs),
                median_campaign_day=median(dates) if dates else None)


def summarize(batches, horizon, tracked, original=None, comparison=None):
    n=len(batches)
    totals=Counter()
    wins=[]
    for batch in batches:
        hits=0
        totals["minutes"]+=trial.DEFAULTS["oversight_minutes"]
        for r in batch:
            p=r.path
            totals["minutes"]+=r.minutes
            totals["contacted"]+=r.contact
            totals["new_contacts"]+=r.extra
            totals["open"]+=p.end>horizon
            totals["verified"]+=r.verified and p.days[0]<=horizon
            for stage,day in zip(STAGES,p.days):
                if day<=horizon:
                    totals[stage]+=1
            hits+=p.accepted(horizon)
        wins.append(hits)
    accepted=totals["accepted"]
    stats=dict(day=horizon,counts={k:totals[k] for k in ("contacted","new_contacts",*STAGES,"open")},
               verified=totals["verified"] if tracked else None,
               accepted_per_batch=accepted/n,zero_batches=wins.count(0),zero_rate=wins.count(0)/n,
               per100_contacted=100*accepted/totals["contacted"] if totals["contacted"] else None)
    if horizon==365:
        stats.update(hours_per_batch=totals["minutes"]/(60*n),
                     hours_per_accepted=totals["minutes"]/(60*accepted) if accepted else None)
    for key,base in (("vs_original",original),("vs_tracked",comparison)):
        if base is None:
            continue
        pairs=list(zip(wins,base,strict=True))
        changes=[x-y for x,y in pairs]
        mean=sum(changes)/n
        radius=1.96*stdev(changes)/sqrt(n)
        stats[key]=dict(accepted_delta=sum(changes),rescued=sum(y==0 and x>0 for x,y in pairs),
                        lost=sum(y>0 and x==0 for x,y in pairs),
                        paired_mc95=[mean-radius,mean+radius] if n>=30 else None)
    return stats,wins


def experiment(seed=41,runs=1000):
    if type(seed)!=int or type(runs)!=int or not 2<=runs<=5000:
        raise ValueError("Use an integer seed and 2 to 5000 paired runs.")
    day,cards,pool,labels=frame()
    inputs=[list(cases(pool,labels,seed,i)) for i in range(runs)]
    def replay(strategy,world):
        return [[simulate(c,strategy,world) for c in batch] for batch in inputs]
    def score(batches,tracked,original=None,control=None):
        stats,series={},{}
        for d in HORIZONS:
            stats[str(d)],series[d]=summarize(batches,d,tracked,
                    original[d] if original else None,control[d] if control else None)
        return stats,series
    default=WORLDS["pilot"]
    baseline=replay("legacy",default)
    analysis=diagnostic(baseline,pool)
    legacy,orig=score(baseline,False)
    ceiling,_=score(replay(CEILING,default),False,orig)
    counts=dict(Counter(labels))
    results={}
    for key,world in WORLDS.items():
        tracked,control=score(replay("tracked",world),True,orig)
        options=dict(legacy=legacy,tracked=tracked)
        for policy in LABELS:
            if policy in ("legacy","tracked") or policy in METHODS and policy not in counts:
                continue
            options[policy]=score(replay(policy,world),True,orig,control)[0]
        results[key]=dict(assumptions=asdict(world),options=options)
    return dict(**trial.GUARDS,profiles_as_of=day,seed=seed,runs=runs,total=len(cards),eligible=len(pool),
                holds=len(cards)-len(pool),methods=counts,labels=LABELS,diagnosis=analysis,
                ceiling=ceiling,worlds=results,assumptions=dict(permission=PERMISSION,
                    check_minutes=CHECK,authority_review_minutes=RECEIPT,terms_minutes=TERMS,
                    reference_response=trial.DEFAULTS["response"])),cards


def repeat(out,seed,runs,count):
    """Keep a compact sensitivity table for independent draw sequences on the same profiles."""
    _,_,pool,labels=frame()
    with Path(out).open("x",encoding="utf-8",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerow(("namespace","scenario","seed","batches","strategy","verified_access","signed",
                         "accepted","empty_batches","operator_hours_per_batch","hours_per_acceptance"))
        for sequence in range(seed,seed+count):
            inputs=[list(cases(pool,labels,sequence,i)) for i in range(runs)]
            for strategy in ("legacy","tracked","terms","routed","gap_terms","combined"):
                outcomes=[[simulate(c,strategy,WORLDS["pilot"]) for c in group] for group in inputs]
                data=summarize(outcomes,365,strategy!="legacy")[0]
                writer.writerow(("simulation","pilot",sequence,runs,strategy,data["verified"],
                                 data["counts"]["signed"],data["counts"]["accepted"],data["zero_batches"],
                                 data["hours_per_batch"],data["hours_per_accepted"]))


def write_report(out, seed=41, runs=1000, *, repeat_seeds=0):
    from .holder_report import render
    out=Path(out)
    if out.exists() or out.is_symlink():
        raise ValueError("Choose a fresh destination for the offline report.")
    if type(repeat_seeds)!=int or not 0<=repeat_seeds<=20:
        raise ValueError("Choose from 0 to 20 seed replications.")
    report,cards=experiment(seed,runs)
    page=render(report,cards)
    out.mkdir(parents=True,exist_ok=False)
    for name,obj in (("results",report),("checklist",cards)):
        (out/(name+".json")).write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    (out/"Rights.html").write_text(page,encoding="utf-8")
    if repeat_seeds:
        repeat(out/"replications.csv",seed,runs,repeat_seeds)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--seed",type=int,default=41)
    parser.add_argument("--runs",type=int,default=1000)
    parser.add_argument("--repeat-seeds",type=int,default=0,help="Consecutive seeds including the primary seed")
    args=parser.parse_args()
    report=write_report(args.out,args.seed,args.runs,repeat_seeds=args.repeat_seeds)
    print("Offline simulation. No messages, changes to policy, or commercial decisions.")
    for name,result in report["worlds"]["pilot"]["options"].items():
        annual=result["365"]
        print(name,annual["counts"]["signed"],annual["counts"]["accepted"],annual["zero_rate"])
    print(args.out/"Rights.html")


if __name__=="__main__":
    main()
