"""Prospective whole-batch allocation. No identities or outcomes for screening holds."""
from collections import Counter,defaultdict
from datetime import timedelta
import re

from . import checkpoints as gates,clock

BATCH=r"batch-[1-9][0-9]{0,8}"
SIZE=30


def validate(plan):
    """The single local manifest commits the entire batch in one write."""
    saved=plan["assignments"]
    n=plan["held"]
    if (set(plan)!={"namespace","batch","at","held","scope","assignments","digest"} or
            plan["namespace"]!="operator" or not re.fullmatch(BATCH,plan["batch"]) or
            not isinstance(saved,dict) or type(n)!=int or not 0<=n<SIZE or len(saved)+n!=SIZE or
            not re.fullmatch("[a-f0-9]{64}",plan["scope"]) or
            gates.digest({k:v for k,v in plan.items() if k!="digest"})!=plan["digest"]):
        raise ValueError("Check the prospective 30-profile batch and screening record.")
    if any(not re.fullmatch(r"org-[1-9][0-9]{0,8}",group) or r["namespace"]!="operator" or
           r["kind"]!="assign" or r["at"]!=plan["at"] or r["value"]!=plan["batch"]
           for group,r in saved.items()):
        raise ValueError("Invalid batch membership or assignment.")
    if gates._timestamp(plan["at"],"batch")>clock.now():
        raise ValueError("A batch cannot start in the future.")


def index():
    if gates.ROOT.is_symlink() or gates.ROOT.parent.is_symlink():
        raise ValueError("Use a local case root.")
    plans={}
    members={}
    for path in sorted(gates.ROOT.glob("buyer-batch-*.json")):
        plan=gates._read(gates.ROOT,path.stem)
        validate(plan)
        if path.stem!="buyer-"+plan["batch"] or members.keys() & plan["assignments"].keys():
            raise ValueError("Batch name mismatch or duplicate enrollment.")
        members.update(plan["assignments"])
        plans[plan["batch"]]=plan
    return plans,members


def _effort(rows,counts):
    """Use full case logs once. A productive batch can still have pending cases."""
    reasons=[]
    if counts["immature"]:
        reasons.append("immature")
    if counts["withheld"] or (not counts["immature"] and len(rows)!=counts["screened"]-counts["held"]):
        reasons.append("withheld")
    if any(row.get("unresolved")!=0 for row in rows):
        reasons.append("unresolved")
    wins=sum(row["accepted"] for row in rows) if not reasons else None
    if any(row.get("missing_minutes")!=0 or type(row.get("logged_minutes")) is not int
           or row["logged_minutes"]<=0 for row in rows):
        reasons.append("missing_minutes")
    # Preparation minutes are already included in logged_minutes. Use the
    # ratio of totals so unsuccessful work and multi-delivery batches count.
    minutes=sum(row["logged_minutes"] for row in rows) if not reasons else None
    return dict(effort_complete=not reasons,effort_withheld=reasons,
                effort_scope="Assigned case logs per 30 screened profiles. Excludes screening held profiles and unallocated overhead.",
                accepted_deliveries=wins,logged_minutes=minutes,
                logged_hours_per_batch=minutes/(60*counts["batches"]) if minutes is not None else None,
                logged_hours_per_acceptance=minutes/(60*wins) if minutes is not None and wins else None)


def summarize(plans,observations,arm,studies=None):
    """No mixed-arm inference. Missing cases invalidate a batch, never impute a failure."""
    groups=defaultdict(Counter)
    effort=defaultdict(list)
    for name,plan in plans.items():
        tags={(studies or {}).get(group,"") for group in plan["assignments"] if group in observations}
        study=next(iter(tags)) if len(tags)==1 else ("mixed" if tags else "")
        key=(plan["scope"],arm(name,"paired"),study)
        row=groups[key]
        row.update(batches=1,screened=SIZE,held=plan["held"])
        members=plan["assignments"]
        cutoff=gates._timestamp(plan["at"],"batch").date()+timedelta(days=365)
        if clock.today()<cutoff:
            row["immature"]+=1
        elif study=="mixed" or not members.keys()<=observations.keys():
            row["withheld"]+=1
        else:
            cases=[observations[k] for k in members]
            effort[key].extend(cases)
            if any(case["accepted"] for case in cases):
                row["productive"]+=1
            elif any(case["unresolved"] for case in cases):
                row["unresolved"]+=1
            else:
                row["empty"]+=1
    summary=[]
    for (scope,action,study),counts in sorted(groups.items()):
        complete=counts["productive"]+counts["empty"]==counts["batches"]
        mature=counts["batches"]-counts["immature"]
        # Worst-case identification bounds, not sampling intervals. A missing
        # member supplies no label, even when feedback permission is withdrawn.
        bounds=[counts["empty"]/mature,(mature-counts["productive"])/mature] if mature else None
        summary.append(dict(scope=scope,arm=action,reuse_study=study or None,counts=dict(counts),complete=complete,
                            mature_batches=mature,mature_empty_bounds=bounds,
                            **_effort(effort[scope,action,study],counts),
                            empty_rate=counts["empty"]/counts["batches"] if complete else None))
    return summary
