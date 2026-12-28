"""Two fixed waves on the original cohort. No communication or policy activation."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from math import sqrt
from pathlib import Path

from . import blocker_model as model
from .buyer_trial import ratio
from .commercial_trial import GUARDS, interval
from .growth_market import STAGES

WAVES = {"validation": tuple(range(301,341)), "replication": tuple(range(341,381))}
STRESS = {
    "ordinary": ("Opt-in only", "Additional permission gives an ordinary 21% response and requires a separate authority receipt, available in 90% of replies."),
    "half": ("Overlapping sources", "Half the secondary records share the original missing source."),
    "absent": ("No separate source", "No secondary record can be found. The index still takes time."),
    "copied": ("Copied diagnoses", "The second reviewer always agrees and readback copies the initial topic."),
    "locked": ("All evidence shared", "No independent records or readback, and the reviewer copies all claims."),
    "slow": ("Long reviews", "Confirmation and issue readback each take six minutes instead of two."),
    "early": ("No deferral", "All prior administrative work must still be done."),
}


def tally(calls, outcomes):
    counts = Counter()
    for call, result in zip(calls, outcomes, strict=True):
        out = result.outcome
        p = out.path
        if p.end > 365 or out.minutes < 0:
            raise ValueError("Review time accounting and the fixed follow-up horizon.")
        counts.update(STAGES[:len(p.days)])
        counts["stop_"+p.reason] += 1
        counts["minutes"] += out.minutes
        counts["accrued"] += out.units
        counts["accepted180"] += p.accepted(180)
        counts["claimed_false"] += result.claimed_false
        counts["retained_false"] += result.retained_false
        counts["shared_skips"] += result.shared_skips
        counts["question_changes"] += result.question_changes
        counts["review_minutes"] += result.review_minutes
        counts["potential_deferral"] += model.deferred(call, result)
    return counts


def combine(data, main, added=None, extra=None, *, timing=True, slow=False):
    counts = main.copy()
    counts["minutes"] += data.base.minutes
    counts["contacted"] += data.base.contacted
    if added:
        counts.update(extra)
        counts["added_wins"] = extra["accepted"]
        counts["added_contacts"] = added.contacts
        counts["lookups"] = added.index_checks
        counts["records"] = added.records
        counts["contacted"] += added.contacts
        counts["minutes"] += added.minutes
    if timing:
        counts["deferred"] = counts["potential_deferral"] + data.redundant*(model.holder.COST["check"]-1)
        counts["minutes"] -= counts["deferred"]
    if slow:
        counts["minutes"] += 2*counts["review_minutes"]
        counts["review_minutes"] *= 3
    counts["empty"] = int(counts["accepted"] == 0)
    counts["runs"] = 1
    return counts


def compare(data, setting, stress=False):
    def run(calls, **kwargs):
        return tally(calls, (model.checked(c, setting, **kwargs) for c in calls))
    previous = tally(data.calls, (model.previous(c, setting) for c in data.calls))
    checked = run(data.calls, readback=False)
    readback = run(data.calls)
    added = data.all_sources
    extra = run(added.calls)
    rows = dict(prior=combine(data, previous, timing=False), timing=combine(data, previous),
                verify=combine(data, checked), readback=combine(data, readback),
                full=combine(data, readback, added, extra))
    if stress:
        copied = run(data.calls, copied=True)
        half = data.half_sources
        rows.update(ordinary=combine(data, readback, data.ordinary, run(data.ordinary.calls)),
                    half=combine(data, readback, half, run(half.calls)),
                    absent=combine(data, readback), copied=combine(data, copied, added, run(added.calls, copied=True)),
                    locked=combine(data, copied), slow=combine(data, readback, added, extra, slow=True),
                    early=combine(data, readback, added, extra, timing=False))
        for key in ("absent", "locked"):
            rows[key]["minutes"] += added.index_checks
            rows[key]["lookups"] = added.index_checks
    base = rows["prior"]
    for c in rows.values():
        c["improved"] = int(c["empty"] < base["empty"])
        c["worsened"] = int(c["empty"] > base["empty"])
        c["labor_shift"] = c["minutes"] - base["minutes"]
        c["labor_sq"] = c["labor_shift"]**2
    return rows


def one_seed(job):
    seed, runs, pool, methods = job
    counts = defaultdict(Counter)
    for rep in range(runs):
        data = model.sample(pool, methods, seed, rep)
        for name, (_, setting) in model.SCENARIOS.items():
            for arm, row in compare(data, setting, name == "worst").items():
                counts[name, arm].update(row)
    for c in counts.values():
        c["seeds"] = 1
        c["below_seeds"] = int(c["empty"]*2 < runs)
    return seed, dict(counts)


def bounds(total, squares, n):
    if n < 2:
        return None
    mean = total / n
    radius = 1.96*sqrt(max(0, squares-total*mean) / (n*(n-1)))
    return [mean-radius, mean+radius]


def row(c, label):
    n, empty, successes = c["runs"], c["empty"], c["accepted"]
    lower, upper = interval(empty,n)
    delta = c["worsened"]-c["improved"]
    metrics = ("runs","empty",*STAGES,"accepted180","improved","worsened","minutes","contacted",
               "added_contacts","added_wins","claimed_false","retained_false","shared_skips","review_minutes",
               "question_changes","lookups","records","deferred","seeds","below_seeds","accrued")
    return dict(label=label, **{k:c[k] for k in metrics}, lower=lower, upper=upper, rate=empty/n,
                paired_mc95=bounds(delta, c["improved"]+c["worsened"], n), delta=delta/n,
                minutes_delta=c["labor_shift"]/n, minutes_mc95=bounds(c["labor_shift"], c["labor_sq"], n),
                hours_batch=c["minutes"]/(60*n), hours=ratio(c["minutes"],60*successes),
                per100=ratio(100*successes,c["contacted"]), units=ratio(c["accrued"],successes),
                stops={k[5:]:v for k,v in c.items() if k.startswith("stop_")})


def passes(rows):
    full, old = rows["full"], rows["prior"]
    return (full["upper"] < .50 and full["hours_batch"] < old["hours_batch"]
            and full["hours"] is not None and old["hours"] is not None and full["hours"] < old["hours"])


def panel(counts):
    scenarios = {}
    for name, (label, _) in model.SCENARIOS.items():
        rows = {k:row(counts[name,k], title) for k,title in model.ARMS.items()}
        prior = rows["prior"]
        if (prior["stops"] != rows["timing"]["stops"]
            or any(rows[k]["contacted"] != prior["contacted"] for k in ("timing","verify","readback"))
            or rows["full"]["accepted"] != rows["readback"]["accepted"]+rows["full"]["added_wins"]):
            raise ValueError("Paired cases or the timing control changed.")
        scenarios[name] = dict(label=label, rows=rows, passed=passes(rows))
    return dict(runs=prior["runs"], scenarios=scenarios)


def experiment(runs=1000, workers=1):
    if type(runs) is not int or not 1 <= runs <= 1000 or type(workers) is not int or not 1 <= workers <= 6:
        raise ValueError("Use 1–1000 draws per seed and 1–6 workers.")
    day, cards, pool, methods = model.holder.frame()
    waves = {name:defaultdict(Counter) for name in (*WAVES, "pooled")}
    jobs = [(seed,runs,pool,methods) for seeds in WAVES.values() for seed in seeds]
    splits = []
    executor = ProcessPoolExecutor(workers) if workers > 1 else None
    try:
        outputs = executor.map(one_seed, jobs) if executor else map(one_seed, jobs)
        for seed, counts in outputs:
            name = next(k for k,seeds in WAVES.items() if seed in seeds)
            for pair,c in counts.items():
                waves[name][pair].update(c)
                waves["pooled"][pair].update(c)
                splits.append(dict(wave=name,seed=seed,scenario=pair[0],arm=pair[1],
                                   **{k:c[k] for k in ("runs","empty","minutes","accepted","signed","contacted",
                                                       "added_wins","improved","worsened")}))
    finally:
        if executor:
            executor.shutdown()
    panels = {name:panel(counts) for name,counts in waves.items()}
    checks = {key:all(w["scenarios"][key]["passed"] for w in panels.values()) for key in model.SCENARIOS}
    stress = [dict(key=k,label=title,detail=detail,row=row(waves["pooled"]["worst",k],title))
              for k,(title,detail) in STRESS.items()]
    return dict(**GUARDS, day=day, total=len(cards), eligible=len(pool), holds=len(cards)-len(pool),
                runs_per_seed=runs, waves=WAVES, primary="full", panels=panels, consistent=checks,
                stress=stress, splits=splits)


def save(report, out):
    from .blocker_view import render
    folder=Path(out)
    if folder.exists() or folder.is_symlink():
        raise ValueError("Use a new directory.")
    page=render(report)
    folder.mkdir(parents=True,exist_ok=False)
    (folder/"Blockers.html").write_text(page, encoding="utf-8")
    (folder/"results.json").write_text(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2)+"\n", encoding="utf-8")
    plans = [dict(wave=w,scenario=k,arm=a,**{f:v for f,v in r.items() if f!="stops"})
             for w,p in report["panels"].items() for k,s in p["scenarios"].items() for a,r in s["rows"].items()]
    for file,rows in (("plans",plans),("seeds",report["splits"])):
        with (folder/(file+".csv")).open("x", encoding="utf-8", newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=["namespace",*rows[0]])
            writer.writeheader()
            writer.writerows(dict(namespace="simulation",**record) for record in rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--runs",type=int,default=1000)
    parser.add_argument("--workers",type=int,default=1)
    args=parser.parse_args()
    if args.out.exists() or args.out.is_symlink():
        parser.error("Use a new directory.")
    report=experiment(args.runs,args.workers)
    save(report,args.out)
    print("Synthetic replay only. No study enrollment or contact.")
    for name,scenario in report["panels"]["pooled"]["scenarios"].items():
        result=scenario["rows"]["full"]
        print(name, result["rate"], result["upper"], result["hours_batch"],result["hours"],report["consistent"][name])
    print(args.out/"Blockers.html")


if __name__ == "__main__":
    main()
