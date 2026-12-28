"""Paired, simulation-only buyer study. Writes to one new folder and never activates a plan."""
import argparse
from collections import Counter
import csv
from dataclasses import asdict,replace
import json
from math import sqrt
from pathlib import Path
from statistics import stdev

from ..buyer_tasks import ARMS,FULL,NEEDS,TASKS
from . import buyer_model as model, holder_trial
from .buyer_view import render
from .commercial_trial import GUARDS,interval
from .growth_market import STAGES

REFERENCE=(81,82,83,91,92,93)
VALIDATION=tuple(range(101,111))
REPLICATION=tuple(range(111,121))
SCENARIOS=model.STRESS
UNIFORM={k:replace(model.MODERATE,packet=k) for k in NEEDS}


def ratio(num,den):
    return num/den if den else None


def mc95(values):
    if len(values)<30:
        return None
    mean=sum(values)/len(values)
    half=1.96*stdev(values)/sqrt(len(values))
    return [mean-half,mean+half]


class Totals:
    def __init__(self):
        self.counts=Counter()
        self.stops=Counter()
        self.empty=[]
        self.by_need={k:Counter() for k in NEEDS}

    def add(self,batch,cases,arm,world=model.MODERATE):
        c=self.counts
        c["minutes"]+=batch.minutes
        c["contacted"]+=batch.contacted
        before=c["accepted"]
        for e in cases:
            outcome=model.decide(e,arm,world)
            p=outcome.path
            c["units"]+=outcome.units
            c["minutes"]+=outcome.minutes
            c["accepted180"]+=p.accepted(180)
            c["open180"]+=p.end>180
            c["failed_units"]+=outcome.units*(not p.accepted(365))
            for name,day in zip(STAGES,p.days):
                c[name]+=day<=365
            reason=p.reason if p.end<=365 else "pending"
            self.stops[reason]+=1
            segment=self.by_need[e.call.need]
            segment["called"]+=1
            segment["accepted"]+=p.accepted(365)
            segment["declines"]+=reason=="commercial_decline"
            segment["decisions"]+=len(p.days)>=3 and reason not in ("manual_terms_hold","pending","budget_hold")
        self.empty.append(int(before==c["accepted"]))

    def extend(self,other):
        self.counts.update(other.counts)
        self.stops.update(other.stops)
        self.empty.extend(other.empty)
        for key in self.by_need:
            self.by_need[key].update(other.by_need[key])

    def row(self,name,control):
        n=len(self.empty)
        c=self.counts
        empty=sum(self.empty)
        low,high=interval(empty,n)
        changes=[a-b for a,b in zip(self.empty,control.empty,strict=True)]
        decisions=sum(v["decisions"] for v in self.by_need.values())
        return dict(label=model.LABELS[name],runs=n,
                    **{k:c[k] for k in (*STAGES,"contacted","minutes","accepted180","open180","failed_units")},
                    accrued_units=c["units"],stops=dict(self.stops),by_need={k:dict(v) for k,v in self.by_need.items()},
                    decisions=decisions,declines=self.stops["commercial_decline"],
                    decline_rate=ratio(self.stops["commercial_decline"],decisions),
                    empty=empty,rate=empty/n,lower=low,upper=high,
                    below_half=empty*2<n,interval_below_half=high<.5,
                    delta=sum(changes)/n,paired_mc95=mc95(changes),
                    improved=changes.count(-1),worsened=changes.count(1),
                    hours=ratio(c["minutes"],60*c["accepted"]),hours_batch=c["minutes"]/(60*n),
                    units=ratio(c["units"],c["accepted"]),per100=ratio(100*c["accepted"],c["contacted"]))


class Diagnosis:
    """Contrast the fee presented with 80 on the identical set of eligible quotes.

    This post-hoc diagnostic deliberately holds seller quote status fixed.
    The separate pricing arms in the trial do re-evaluate seller willingness.
    """
    def __init__(self):
        self.price={k:Counter() for k in ("low","fixed","high")}
        self.need={k:Counter() for k in NEEDS}
        self.match={k:Counter() for k in ("matched","mismatched")}

    def add(self,e):
        c,p=e.call,e.prior.path
        if len(p.days)<3 or p.reason=="manual_terms_hold" or p.end>365:
            return
        standard=model.market.commercial_terms(c,model.BASE,c.obstacle,"fixed")
        would_decline=c.situation.draws[12]>=standard.buyer
        declined=p.reason=="commercial_decline"
        key="matched" if c.issues[2][0]<model.BASE.relevance else "mismatched"
        for group in (self.need[c.need],self.price[e.price],self.match[key]):
            group.update(decisions=1,declines=int(declined),extra=int(declined and not would_decline),
                         prevented=int(would_decline and not declined))

    def output(self,ref):
        def rows(groups,labels):
            return [dict(label=labels[k],**{j:g[j] for j in ("decisions","declines","extra","prevented")})
                    for k,g in groups.items()]
        return dict(by_price=rows(self.price,dict(low="60 units",fixed="80 units",high="100 units")),
                    by_need=rows(self.need,{k:v.label for k,v in NEEDS.items()}),
                    by_match=rows(self.match,dict(matched="Matched",mismatched="Mismatched")),
                    **{k:sum(v[k] for v in self.price.values()) for k in ("decisions","declines","extra","prevented")},
                    terms_hold=ref.stops["manual_terms_hold"],rights_hold=ref.stops["rights_or_recipient_hold"])


def panel(groups,seeds):
    rows={k:g.row(k,groups["control"]) for k,g in groups.items()}
    # For each matched batch, subtract the three standalone improvements
    # from the observed full-plan improvement. Positive means superadditive.
    contrast=[s+q+b-2*c-f for c,s,q,b,f in zip(
        *(groups[k].empty for k in ("control","scope","quote","buyer",FULL)),strict=True)]
    pairwise={}
    for pair in ("scope_quote","scope_buyer","quote_buyer"):
        a,b=pair.split("_")
        values=[x+y-c-z for c,x,y,z in zip(
            *(groups[k].empty for k in ("control",a,b,pair)),strict=True)]
        pairwise[pair]=dict(effect=sum(values)/len(values),mc95=mc95(values))
    return dict(seeds=list(seeds),runs=len(contrast),rows=rows,interaction=sum(contrast)/len(contrast),
                interaction_mc95=mc95(contrast),pairwise=pairwise)


def experiment(runs=1000):
    if type(runs) is not int or not 1<=runs<=2000:
        raise ValueError("Choose 1 to 2000 batches per seed.")
    day,cards,pool,methods=holder_trial.frame()
    panels={}
    pooled={k:Totals() for k in ARMS}
    stress={k:Totals() for k in SCENARIOS}
    uniform={k:Totals() for k in UNIFORM}
    constrained=Totals()
    diagnosis=Diagnosis()
    splits=[]
    for wave,seeds in (("reference",REFERENCE),("validation",VALIDATION),("replication",REPLICATION)):
        totals={k:Totals() for k in ARMS}
        for seed in seeds:
            groups={k:Totals() for k in ARMS}
            for rep in range(runs):
                batch,cases=model.batch(pool,methods,seed,rep)
                for k,g in groups.items():
                    g.add(batch,cases,k)
                if wave=="reference":
                    for e in cases:
                        diagnosis.add(e)
                else:
                    constrained.add(batch,cases,"control",SCENARIOS["tight"])
                    for key,w in UNIFORM.items():
                        uniform[key].add(batch,cases,"buyer",w)
                    for key,w in SCENARIOS.items():
                        # Price alternatives run alone against the current control.
                        stress[key].add(batch,cases,FULL if w.price_plan=="original" else "control",w)
            for k,g in groups.items():
                totals[k].extend(g)
            splits.append(dict(wave=wave,seed=seed,runs=runs,
                               **{k:sum(g.empty) for k,g in groups.items()}))
        panels[wave]=panel(totals,seeds)
        if wave=="reference":
            observed=diagnosis.output(totals["control"])
        else:
            for k,g in totals.items():
                pooled[k].extend(g)
    panels["pooled"]=panel(pooled,VALIDATION+REPLICATION)
    packet_tests={}
    for k,g in uniform.items():
        packet_tests[k]=g.row("buyer",pooled["control"])
        packet_tests[k]["label"]=NEEDS[k].label
    sensitivity=[]
    for k,w in SCENARIOS.items():
        ref=constrained if k=="tight" else pooled["control"]
        test=stress[k].row(FULL,ref)
        test["label"]=w.label
        sensitivity.append(dict(key=k,label=w.label,detail=w.detail,control=ref.row("control",ref),combined=test))
    return dict(**GUARDS,day=day,total=len(cards),eligible=len(pool),holds=len(cards)-len(pool),
                primary=FULL,runs_per_seed=runs,assumptions=asdict(model.MODERATE),
                partial=asdict(model.PARTIAL),panels=panels,splits=splits,diagnosis=observed,sensitivity=sensitivity,
                uniform_packets=packet_tests,
                tasks=[dict(key=k,**asdict(t),minutes=model.WORK[k][0],days=model.WORK[k][1]) for k,t in TASKS.items()],
                needs=[dict(key=k,**asdict(t)) for k,t in NEEDS.items()])


def save(out,runs=1000):
    out=Path(out)
    if out.exists() or out.is_symlink():
        raise ValueError("Choose a fresh output directory.")
    report=experiment(runs)
    encoded=json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)
    page=render(report)
    out.mkdir(parents=True,exist_ok=False)
    (out/"Buyer.html").write_text(page,encoding="utf-8")
    (out/"results.json").write_text(encoded+"\n",encoding="utf-8")
    rows=[dict(wave=wave,plan=k,**{field:value for field,value in row.items() if not isinstance(value,dict)})
          for wave,p in report["panels"].items() for k,row in p["rows"].items()]
    for name,records in (("plans",rows),("empty_by_seed",report["splits"])):
        with (out/(name+".csv")).open("x",encoding="utf-8",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=["namespace",*records[0]])
            writer.writeheader()
            writer.writerows(dict(namespace="simulation",**row) for row in records)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--runs",type=int,default=1000)
    args=parser.parse_args()
    report=save(args.out,args.runs)
    print("Synthetic buyer study only. No approvals, contacts, payment or deployment.")
    for key,p in report["panels"].items():
        c,f=p["rows"]["control"],p["rows"][FULL]
        print(key,p["runs"],c["empty"],"to",f["empty"],"empty",round(f["rate"],5),
              "95% interval",round(f["lower"],5),round(f["upper"],5))
    print(args.out/"Buyer.html")


if __name__=="__main__":
    main()
