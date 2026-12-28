"""Recompute method and commercial tests from current operator evidence. No active policy writes."""
from collections import Counter, defaultdict
from math import sqrt

from . import authority, checkpoints, deals, publishers


MIN_ARM = 12
HINTS = {
    "wrong_holder": ("targeting","Check the contracting entity against this release before proposing another case."),
    "wrong_title": ("targeting","Reconcile the title, platform and revision with the original counterparty."),
    "no_mandate": ("evidence","Require a dated delegation naming the title, data categories and authorized signer."),
    "split_rights": ("evidence","Map the developer, publisher and licensors against each included category."),
    "missing_rights": ("evidence","Check a separate authority reference for each required category before scoping."),
    "price": ("commercial","Show the preparation fee separately from the license and record the seller’s price basis."),
    "authority": ("evidence","Reconcile direct ownership and delegated licensing authority before pricing."),
    "scope": ("approach","Check the named recipient, exclusions and intended use before discussing retrieval."),
    "build": ("technical","Ask the technical reviewer to reconcile the revision and the independently observed failure."),
    "declined": ("coach","Review the aggregate reasons behind refusals. Do not retry any declined studio."),
}
SAFE = dict(human_review_only=True,automatic_activation=False,sending_enabled=False,
            purchase_enabled=False,clearance_granted=False)


def scope_id(offer, brief):
    if not deals.buyer_scope_valid(brief,"evaluation",profile=offer):
        raise ValueError("A reviewed evaluation brief is required for matching feedback.")
    return checkpoints.digest([offer,brief])


def event(item):
    """Read a validated case replay, never a caller-supplied label or a simulation result."""
    case,p=item["case"],item["prospect"]
    if (case.get("namespace")!="operator" or p.get("namespace")!="operator"
            or any(r.get(k) for r in (case,p) for k in ("simulation","synthetic"))):
        return None
    access=authority.observation(item)
    pending=(access["status"]=="pending" and access["feedback_allowed"] and "outreach" in item["approved"])
    if not (access["eligible"] or pending) or access["method"] not in authority.METHODS:
        return None
    verified=access["status"]=="verified"
    record=item["record"] or {}
    reason=record.get("reason")
    decision=None
    if (not pending and item["credited"] and "final" in item["approved"] and reason not in publishers.UNKNOWN):
        if reason=="accepted" and verified and item["evidence_level"]=="hashed":
            decision=1
        elif reason in publishers.BLOCKERS and (record.get("signed_day") is None or item["evidence_level"]=="hashed"):
            decision=0
    blocker=access["reason"] or (reason if decision==0 else None)
    return dict(scope=scope_id(case["offer"],p["buyer_scope"]),offer=case["offer"],channel=case["channel"],
                method=access["method"],approach=case["approach"],on=access["assigned_on"],
                verified=None if pending else int(verified),delivery=decision,blocker=blocker)


def _bounds(hits,n):
    if not n:
        return None
    z=1.95996398454
    center=hits+z*z/2
    radius=z*sqrt(hits*(1-hits/n)+z*z/4)
    return [round(max(0,(center+s*radius)/(n+z*z)),6) for s in (-1,1)]


def _stats(rows,key):
    observed=[r[key] for r in rows if r[key] is not None]
    n=len(observed)
    wins=sum(observed)
    return dict(reviewed=n,positive=wins,pending=len(rows)-n,
                posterior_mean=round((wins+1)/(n+2),6) if n else None,interval95=_bounds(wins,n))


def _comparison(rows,axis,option,standard,metric):
    """Evaluate one preassigned change against its baseline in two successive time blocks."""
    days=sorted({r["on"] for r in rows})
    if len(days)<2:
        return dict(decision="wait",blocks=[])
    cutoff=days[len(days)//2]
    blocks=[]
    for later in (False,True):
        half=[r for r in rows if (r["on"]>=cutoff)==later]
        base,new=(_stats([r for r in half if r[axis]==a],metric) for a in (standard,option))
        enough=all(s["reviewed"]>=MIN_ARM and not s["pending"] for s in (base,new))
        signal="wait"
        if enough:
            signal="inconclusive"
            if new["interval95"][0]>base["interval95"][1]:
                signal="higher"
            if new["interval95"][1]<base["interval95"][0]:
                signal="lower"
        blocks.append(dict(stage="later" if later else "earlier",control=base,candidate=new,signal=signal))
    direction=[b["signal"] for b in blocks]
    decision=("propose_test" if direction==["higher","higher"] else
              "retain_control" if direction==["lower","lower"] else
              "wait" if "wait" in direction else "inconclusive")
    return dict(decision=decision,later_from=cutoff,blocks=blocks)


def _cohort(rows):
    # Never pool buyers, products or contact channels, or change two variables at once.
    arms=defaultdict(list)
    for row in rows:
        arms[row["method"],row["approach"]].append(row)
    summaries=[]
    comparisons=[]
    for (method,approach),part in sorted(arms.items()):
        summaries.append(dict(method=method,approach=approach,access=_stats(part,"verified"),
                              accepted=_stats(part,"delivery")))
        for axis,value,standard,key in (("method",method,"direct",("direct",approach)),
                                        ("approach",approach,"standard",(method,"standard"))):
            if value==standard or key not in arms:
                continue
            both=part+arms[key]
            for metric in (("verified","delivery") if axis=="method" else ("delivery",)):
                comparisons.append(dict(axis=axis,candidate=value,baseline=standard,
                    fixed=approach if axis=="method" else method,metric=metric,
                    **_comparison(both,axis,value,standard,metric)))
    counts=Counter(r["blocker"] for r in rows if r["blocker"] in HINTS)
    checks=[dict(agent=HINTS[k][0],reason=k,n=n,check=HINTS[k][1]) for k,n in
            sorted(counts.items(),key=lambda t:(-t[1],t[0])) if n>=3]
    return dict(offer=rows[0]["offer"],scope=rows[0]["scope"],channel=rows[0]["channel"],
                eligible=sum(r["verified"] is not None for r in rows),arms=summaries,
                comparisons=comparisons,checks=checks)


def analyze(items, *, incomplete=False):
    groups=defaultdict(list)
    states=Counter()
    for item in items:
        obs=authority.observation(item)
        states[obs["status"]]+=1
        row=event(item)
        if row:
            groups[row["scope"],row["channel"]].append(row)
    cohorts=[_cohort(rows) for _,rows in sorted(groups.items())]
    # Unknown access outcomes do not enter a denominator as a negative. A partial
    # replay also cannot supply a new comparative recommendation.
    if incomplete:
        for cohort in cohorts:
            for comparison in cohort["comparisons"]:
                comparison["decision"]="wait"
    return dict(states=dict(states),cohorts=cohorts,minimum_per_arm_per_block=MIN_ARM,
                incomplete=bool(incomplete),source="current_operator_reviews",**SAFE)


def instructions(report, offer, brief):
    key=scope_id(offer,brief)
    if report["incomplete"]:
        return {}
    results={}
    for cohort in report["cohorts"]:
        if cohort["scope"]!=key or cohort["offer"]!=offer:
            continue
        tests=[{k:c[k] for k in ("axis","fixed","candidate","baseline","metric","decision")}
               for c in cohort["comparisons"] if c["decision"] in ("propose_test","retain_control")]
        if cohort["checks"] or tests:
            results[cohort["channel"]]=dict(checks=cohort["checks"],review_tests=tests,**SAFE)
    return results
