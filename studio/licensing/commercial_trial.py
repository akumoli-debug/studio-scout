"""Offline commercial counterfactuals on the frozen studio frame. Run with a fresh output folder."""
import argparse
from collections import Counter
from dataclasses import asdict, replace
import csv
import json
from math import sqrt
from pathlib import Path
from statistics import stdev

from . import commercial_choices as choices, holder_trial as holder
from .commercial_calls import AXES, CONTROL, ARMS, OPTIONS, arm_dict, choose, describe
from .commercial_learning import train
from .commercial_market import WORLDS, decide, prepare, sensitivity
from .growth_market import STAGES
from .commercial_report import render


LABELS=dict(control="Prior narrow offer",question="Question agent alone",offer="Offer agent alone",
            price="Pricing agent alone",fixed="Selected fixed combination",adaptive="All three agents")
# Both development streams, the earlier reference and the three evaluation streams are disjoint.
DISCOVERY=51
CONFIRMATION=52
REFERENCE=41
HOLDOUT=(71,72,73)
GUARDS=dict(namespace="simulation",synthetic=True,human_review_only=True,sending_enabled=False,
            purchase_enabled=False,approved_for_contact=False,clearance_granted=False,automatic_activation=False)


def interval(hits,n):
    z=1.95996398454
    mid=hits+z*z/2
    radius=z*sqrt(hits*(1-hits/n)+z*z/4)
    return (max(0,(mid-radius)/(n+z*z)),min(1,(mid+radius)/(n+z*z)))


def evaluate(batches,world,action,reference=None,*,alternatives=None,ask_fee=False):
    counts=Counter()
    wins=[]
    reasons=Counter()
    empty_farthest=Counter()
    empty_with_reason=Counter()
    for b in batches:
        accepted=early=0
        farthest=0
        stops=set()
        counts["minutes"]+=b.minutes
        counts["contacted"]+=b.contacted
        for call in b.calls:
            arm=action(call.obstacle,call.need)
            outcome=decide(call,arm,world,alternatives=alternatives,ask_fee=ask_fee)
            counts["indicated"]+=outcome.indicated
            path=outcome.path
            hit=path.accepted(365)
            counts["units"]+=outcome.units
            counts["failed_units"]+=outcome.units*(not hit)
            counts["minutes"]+=outcome.minutes
            counts["verified"]+=call.verified
            early+=path.accepted(180)
            counts["open180"]+=path.end>180
            counts["open365"]+=path.end>365
            reason=path.reason if path.end<=365 else "open"
            reasons[reason]+=1
            stops.add(reason)
            farthest=max(farthest,sum(d<=365 for d in path.days))
            for k,d in zip(STAGES,path.days):
                counts[k]+=d<=365
            accepted+=hit
        counts["accepted180"]+=early
        counts["empty180"]+=early==0
        if not accepted:
            stage=STAGES[farthest-1] if farthest else ("contacted" if b.contacted else "no_contact")
            empty_farthest[stage]+=1
            empty_with_reason.update(sorted(stops))
        wins.append(accepted)
    n=len(wins)
    empty=wins.count(0)
    low,high=interval(empty,n)
    accepted=counts["accepted"]
    ref=reference if reference is not None else wins
    delta=[int(a==0)-int(b==0) for a,b in zip(wins,ref,strict=True)]
    shift=sum(delta)/n
    width=1.96*stdev(delta)/sqrt(n)
    return dict(**{k:counts[k] for k in (*STAGES,"verified","contacted","indicated","accepted180","open180","open365",
                                         "minutes","units","failed_units")},
                reasons=dict(reasons),empty_farthest=dict(empty_farthest),empty_with_reason=dict(empty_with_reason),
                empty=empty,empty_rate=empty/n,lower=low,upper=high,
                supported_below_half=high<.5,empty180=counts["empty180"],
                improved=delta.count(-1),worsened=delta.count(1),
                paired_delta=shift,paired_mc95=[shift-width,shift+width] if n>=30 else None,
                per100_contacted=100*accepted/counts["contacted"] if counts["contacted"] else 0,
                operator_hours_per_batch=counts["minutes"]/(60*n),
                operator_hours_per_acceptance=counts["minutes"]/(60*accepted) if accepted else None,
                units_per_acceptance=counts["units"]/accepted if accepted else None),wins


def panel(batches,world,fixed,policy,label):
    rows={}
    reference=None
    for key,title in LABELS.items():
        def select(obstacle,need):
            if key=="control":
                return CONTROL
            if key=="fixed":
                return fixed
            return choose(policy,obstacle,need,key if key in AXES else None)
        stats,series=evaluate(batches,world,select,reference)
        if key=="control":
            reference=series
        rows[key]=dict(label=title,**stats)
    return dict(label=label,runs=len(batches),rows=rows)


def individual(batches):
    """Show the out-of-sample marginal performance of all options against the same reference."""
    rows=[]
    _,reference=evaluate(batches,WORLDS["base"],lambda *_:CONTROL)
    for i,axis in enumerate(AXES):
        for option in OPTIONS[i]:
            arm=list(CONTROL)
            arm[i]=option
            stats,_=evaluate(batches,WORLDS["base"],lambda *_:arm,reference)
            rows.append(dict(axis=axis,option=option,**stats))
    return rows


def buyer_limit(sample,select,case):
    """Post-hoc upper bound under the combined choices, isolated from action selection.

    Count empty batches by the number of voluntary buyer declines that could
    individually have cleared every subsequent check on their existing draws.
    No alternative gets another offer or a second draw at any stage.
    """
    hist=Counter()
    for batch in sample:
        count=0
        for call in batch.calls:
            arm=select(call.obstacle,call.need)
            def path(c):
                return decide(c,arm,WORLDS["base"],alternatives=case,ask_fee=True).path
            observed=path(call)
            if observed.accepted(365):
                break
            if observed.reason=="commercial_decline":
                s=call.situation
                # Only vary the voluntary buyer response. Preserve the price,
                # terms hold, recipient, rights, technical and final checks.
                possible=replace(s,draws=(*s.draws[:12],0.0,*s.draws[13:]))
                count+=path(replace(call,situation=possible)).accepted(365)
        else:
            hist[count]+=1
    return {str(k):n for k,n in sorted(hist.items())}


def pooled_limits(first,repeat):
    result=[]
    n=first["runs"]+repeat["runs"]
    for a,b in zip(first["scenarios"],repeat["scenarios"],strict=True):
        hist=Counter(a["buyer_limit"])+Counter(b["buyer_limit"])
        empty=sum(hist.values())
        if empty!=a["rows"]["both"]["empty"]+b["rows"]["both"]["empty"]:
            raise ValueError("Unpaired diagnostic.")
        def predicted(fraction):
            return sum(number*(1-fraction)**int(k) for k,number in hist.items())/n
        # This is the break-even assumption, never a proposed or trained policy.
        cutoff=None
        if predicted(0)<.5:
            cutoff=0
        elif predicted(1)<.5:
            low,high=0,1
            for _ in range(40):
                mid=(low+high)/2
                if predicted(mid)<.5:
                    high=mid
                else:
                    low=mid
            cutoff=high
        result.append(dict(label=a["label"],runs=n,empty=empty,rate=empty/n,interval=interval(empty,n),
                           additional_batches_required=max(0,empty-(n-1)//2),
                           recoverable=empty-hist["0"],buyer_break_even=cutoff,
                           expected_empty_rates={str(f):predicted(f) for f in (0,.25,.5,.75,1)}))
    return result


def followup(data,policy):
    """Hold the trained plan fixed. Compare optional choices to it on new batches."""
    def select(obstacle,need):
        return choose(policy,obstacle,need)
    scenarios=[]
    for case in choices.CASES:
        sample=choices.replay(data,case)
        base=WORLDS["base"]
        rows={}
        rows["adaptive"],reference=evaluate(sample,base,select)
        rows["control"],_=evaluate(sample,base,lambda *_:CONTROL,reference)
        for key in ("examples","fees","both"):
            rows[key],_=evaluate(sample,base,select,reference,
                                 alternatives=case if key!="fees" else None,ask_fee=key!="examples")
        scenarios.append(dict(**asdict(case),rows=rows,buyer_limit=buyer_limit(sample,select,case)))
    return dict(seeds=[seed for seed,_ in data],runs=len(sample),scenarios=scenarios,paired_against="adaptive",
                question=choices.QUESTION,fee=choices.FEE)


def experiment(runs=1000,discovery_runs=600,confirmation_runs=500):
    if any(type(v)!=int or not 2<=v<=2000 for v in (runs,discovery_runs,confirmation_runs)):
        raise ValueError("Choose between 2 and 2000 batches per stream.")
    day,cards,pool,methods=holder.frame()
    def data(seed,n):
        return [prepare(pool,methods,seed,i) for i in range(n)]
    fixed,policy,grid,training=train(data(DISCOVERY,discovery_runs),data(CONFIRMATION,confirmation_runs))
    original=data(REFERENCE,runs)
    unseen=[b for seed in HOLDOUT for b in data(seed,runs)]
    worlds={}
    for name,w in WORLDS.items():
        worlds[name]=dict(label=w.label,detail=w.detail,recovery=w.recovery,relevance=w.relevance,
                          mismatch=w.mismatch,pricing=w.pricing,
                          panels=dict(reference=panel(original,w,fixed,policy,"Original seed 41"),
                                      holdout=panel(unseen,w,fixed,policy,"Fresh draws, seeds 71–73")))
    splits={str(seed):panel(unseen[i*runs:(i+1)*runs],WORLDS["base"],fixed,policy,str(seed))
            for i,seed in enumerate(HOLDOUT)}
    extra=followup([(seed,data(seed,runs)) for seed in choices.SEEDS],policy)
    repeat=followup([(seed,data(seed,runs)) for seed in choices.REPLICATION],policy)
    return dict(**GUARDS,profiles_as_of=day,total=len(cards),eligible=len(pool),holds=len(cards)-len(pool),
                seed=REFERENCE,runs=runs,discovery_seed=DISCOVERY,confirmation_seed=CONFIRMATION,
                holdout_seeds=list(HOLDOUT),discovery_runs=discovery_runs,confirmation_runs=confirmation_runs,
                menu=describe(),policy=policy,fixed=arm_dict(fixed),combinations=len(ARMS),worlds=worlds,
                sensitivity=sensitivity(original),individual=individual(unseen),splits=splits,training=training,
                followup=extra,replication=repeat,pooled_limits=pooled_limits(extra,repeat)),grid,cards


def save(out,runs=1000,discovery_runs=600,confirmation_runs=500):
    out=Path(out)
    if out.exists() or out.is_symlink():
        raise ValueError("Choose a fresh output folder.")
    report,grid,cards=experiment(runs,discovery_runs,confirmation_runs)
    page=render(report,cards)
    out.mkdir(parents=True,exist_ok=False)
    (out/"Commercial.html").write_text(page,encoding="utf-8")
    (out/"results.json").write_text(json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    followup_rows=[dict(wave=wave,scenario=case["label"],plan=plan,**row)
                   for wave in ("followup","replication")
                   for case in report[wave]["scenarios"] for plan,row in case["rows"].items()]
    for filename,rows in (("discovery",grid),("holdout_options",report["individual"]),("choices",followup_rows)):
        with (out/(filename+".csv")).open("x",encoding="utf-8",newline="") as stream:
            fields=["namespace",*(k for k,value in rows[0].items() if not isinstance(value,dict))]
            writer=csv.DictWriter(stream,fieldnames=fields,extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow(dict(namespace="simulation",**row))
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--runs",type=int,default=1000)
    args=parser.parse_args()
    report=save(args.out,args.runs)
    print("Synthetic commercial tests only. No contact, offer, spending or changes to operator policy.")
    print("Frozen policy",report["policy"])
    for k,w in report["worlds"].items():
        c=w["panels"]["holdout"]["rows"]["adaptive"]
        print(k,c["empty"],"empty,",c["signed"],"signed,",c["accepted"],"accepted,",round(c["empty_rate"],4),
              "95% interval",round(c["lower"],4),round(c["upper"],4))
    for case in report["followup"]["scenarios"]:
        print(case["label"],{k:round(r["empty_rate"],4) for k,r in case["rows"].items()})
    print(args.out/"Commercial.html")


if __name__=="__main__":
    main()
