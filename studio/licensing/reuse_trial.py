"""Reproduce the overlap control, then compare reuse policies on untouched seeds."""
import argparse
from collections import Counter
import csv
from dataclasses import asdict
import json
from pathlib import Path
from random import Random

from ..reuse_tasks import STAGES,SOURCES,describe
from ..buyer_tasks import TASKS
from . import buyer_model as prior, buyer_trial, holder_trial, reuse_expectation, reuse_model as model
from .commercial_trial import GUARDS,interval
from .growth_market import STAGES as FUNNEL
from .reuse_view import render


REFERENCE=buyer_trial.VALIDATION+buyer_trial.REPLICATION
VALIDATION=tuple(range(201,221))
REPLICATION=tuple(range(221,241))
ASSUMPTIONS=(
    "Each candidate has a 50% chance of repeating earlier work. A current record identifies 80% of repeats. "
    "The model flags a gap for 70% of new items and 10% of repeats. Only one item can be prepared per stage. "
    "The same 70% relevance, 30% resolution and 2% mismatch assumptions apply. A lookup costs two minutes. "
    "No operator savings or buyer responses have been observed."
)
STAGE_COLUMNS=("reached","duplicate","full","reused","redirected","remaining","minutes")


class Totals:
    def __init__(self):
        self.counts=Counter()
        self.stops=Counter()
        self.work={key:Counter() for key in STAGES}
        self.empty=[]
        self.minutes=[]

    def add(self,batch,opportunities,plan,setting=model.BASE):
        c=self.counts
        before=c["accepted"]
        start=c["minutes"]
        c["minutes"]+=batch.minutes
        c["contacted"]+=batch.contacted
        for e,signals,old in opportunities:
            trial=model.simulate(e,signals,plan,setting,control=old)
            p=trial.outcome.path
            c["minutes"]+=trial.outcome.minutes
            c["deferred_minutes"]+=trial.deferred
            c["accrued_units"]+=trial.outcome.units
            c["accepted180"]+=p.accepted(180)
            c["open180"]+=p.end>180
            for key,day in zip(FUNNEL,p.days):
                c[key]+=day<=365
            self.stops[p.reason if p.end<=365 else "pending"]+=1
            for stage,step in zip(STAGES,trial.steps):
                work=self.work[stage]
                work["reached"]+=1
                work["duplicate"]+=step.duplicate
                work["full"]+=step.full
                work["reused"]+=not step.full
                work["redirected"]+=step.redirected
                work["remaining"]+=step.remaining
                work["minutes"]+=step.minutes
        self.empty.append(int(before==c["accepted"]))
        self.minutes.append(c["minutes"]-start)

    def extend(self,other):
        self.counts.update(other.counts)
        self.stops.update(other.stops)
        self.empty.extend(other.empty)
        self.minutes.extend(other.minutes)
        for stage in STAGES:
            self.work[stage].update(other.work[stage])

    def row(self,label,control):
        c=self.counts
        n=len(self.empty)
        empty=sum(self.empty)
        low,high=interval(empty,n)
        change=[a-b for a,b in zip(self.empty,control.empty,strict=True)]
        labor=[a-b for a,b in zip(self.minutes,control.minutes,strict=True)]
        return dict(label=label,runs=n,**{key:c[key] for key in (*FUNNEL,"contacted","deferred_minutes",
                    "minutes","accepted180","open180","accrued_units")},
                    empty=empty,rate=empty/n,lower=low,upper=high,delta=sum(change)/n,
                    improved=change.count(-1),worsened=change.count(1),paired_mc95=buyer_trial.mc95(change),
                    minutes_change_mc95=buyer_trial.mc95(labor),hours_batch=c["minutes"]/(60*n),
                    hours=buyer_trial.ratio(c["minutes"],60*c["accepted"]),
                    per100=buyer_trial.ratio(100*c["accepted"],c["contacted"]),
                    units=buyer_trial.ratio(c["accrued_units"],c["accepted"]),stops=dict(self.stops),
                    stages={k:{j:v[j] for j in STAGE_COLUMNS} for k,v in self.work.items()})


def panel(groups,seeds):
    rows={key:g.row(model.LABELS[key],groups["control"]) for key,g in groups.items()}
    control=rows["control"]
    full=rows["targeted"]
    for key in ("defer","reuse"):
        if rows[key]["stops"]!=control["stops"] or rows[key]["improved"] or rows[key]["worsened"]:
            raise ValueError("Preparation-only changes altered outcomes.")
    return dict(runs=full["runs"],seeds=list(seeds),rows=rows,
                below_half=full["rate"]<.5,interval_below_half=full["upper"]<.5,
                lower_hours_batch=full["minutes"]<control["minutes"],
                lower_hours_acceptance=bool(full["hours"] is not None and control["hours"] is not None
                                            and full["hours"]<control["hours"]))


def sample(pool,methods,seed,rep):
    batch,cases=prior.batch(pool,methods,seed,rep)
    rng=Random(f"coverage-register/{seed}/{rep}")
    return batch,tuple((c,model.draw(rng),prior.decide(c,prior.FULL,model.OVERLAP)) for c in cases)


def experiment(runs=1000):
    if type(runs) is not int or not 1<=runs<=2000:
        raise ValueError("Choose 1 to 2000 batches per seed.")
    day,cards,pool,methods=holder_trial.frame()
    panels={}
    splits=[]
    pooled={k:Totals() for k in model.LABELS}
    stress={k:Totals() for k in model.STRESS}
    for wave,seeds in (("reference",REFERENCE),("validation",VALIDATION),("replication",REPLICATION)):
        totals={k:Totals() for k in model.LABELS}
        for seed in seeds:
            groups={k:Totals() for k in model.LABELS}
            for rep in range(runs):
                batch,cases=sample(pool,methods,seed,rep)
                for k,g in groups.items():
                    g.add(batch,cases,k)
                if wave!="reference":
                    for k,(_,_,setting) in model.STRESS.items():
                        stress[k].add(batch,cases,"targeted",setting)
            for k,g in groups.items():
                totals[k].extend(g)
                splits.append(dict(wave=wave,seed=seed,plan=k,runs=runs,empty=sum(g.empty),
                                   minutes=g.counts["minutes"],accepted=g.counts["accepted"]))
        panels[wave]=panel(totals,seeds)
        if wave!="reference":
            for k,g in totals.items():
                pooled[k].extend(g)
    panels["pooled"]=panel(pooled,VALIDATION+REPLICATION)
    checks=[dict(key=k,label=label,detail=detail,setting=asdict(setting),
                 row=stress[k].row(label,pooled["control"])) for k,(label,detail,setting) in model.STRESS.items()]
    return dict(**GUARDS,day=day,total=len(cards),eligible=len(pool),holds=len(cards)-len(pool),
                runs_per_seed=runs,panels=panels,primary="targeted",splits=splits,stress=checks,
                assumptions=ASSUMPTIONS,setting=asdict(model.BASE),prior=asdict(model.OVERLAP),
                expectation=reuse_expectation.check(pool),
                tasks=[dict(label=TASKS[k].label,source=SOURCES[k],steps=list(describe(k,"budget").values()),
                            minutes=prior.WORK[k][0],supplement=model.SUPPLEMENT[k]) for k in STAGES])


def save(out,runs=1000):
    out=Path(out)
    if out.exists() or out.is_symlink():
        raise ValueError("Choose a fresh output folder.")
    report=experiment(runs)
    page=render(report)
    out.mkdir(parents=True,exist_ok=False)
    (out/"Reuse.html").write_text(page,encoding="utf-8")
    (out/"results.json").write_text(json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    plans=[]
    work=[]
    for wave,results in report["panels"].items():
        for key,row in results["rows"].items():
            plans.append(dict(wave=wave,plan=key,**{k:v for k,v in row.items() if not isinstance(v,dict)}))
            work.extend(dict(wave=wave,plan=key,stage=k,**v) for k,v in row["stages"].items())
    for name,rows in (("plans",plans),("stages",work),("seeds",report["splits"])):
        with (out/(name+".csv")).open("x",encoding="utf-8",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=["namespace",*rows[0]])
            writer.writeheader()
            writer.writerows(dict(namespace="simulation",**row) for row in rows)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--runs",type=int,default=1000)
    args=parser.parse_args()
    report=save(args.out,args.runs)
    print("Simulation only. No operator activation, spending or outreach.")
    for wave,p in report["panels"].items():
        for plan in ("control","targeted"):
            r=p["rows"][plan]
            print(wave,plan,r["empty"],r["rate"],"95%",round(r["lower"],5),round(r["upper"],5),
                  "hours",r["hours_batch"],r["hours"])
    print(args.out/"Reuse.html")


if __name__=="__main__":
    main()
