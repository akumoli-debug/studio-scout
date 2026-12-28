"""Offline, paired labor sensitivity analysis for the shared acquisition routes."""
import argparse
from collections import Counter
from dataclasses import dataclass
from math import sqrt
from pathlib import Path
from random import Random
from statistics import median, stdev

from ..channels import CHANNELS, PARTNERS, PLAYBOOK, plan
from .. import review
from .__main__ import PROJECT, encode
from . import freelancer_trial as prior
from .growth_calls import profile
from .growth_market import STAGES, situation
from .planning import population, parameters


# Volunteered referrals remain a separately selectable route. The other gap
# channels share one opportunity, rather than 13 independent chances to win.
OTHER = tuple(k for k in CHANNELS if k not in ("direct","freelancer"))
OPTIONS = {**CHANNELS,"pool":"All except freelance introductions","all":"All routes"}
DAYS = (60,180,365)
TASKS = {
    "screen": ("Review identity, fit and prior cases", 3),
    "check": ("Check a nominated route", 3),
    "introduction": ("Coordinate introduction", 2),
    "approach": ("Prepare and review approach", 3),
    "discussion": ("Hold growth call", 0),
    "coverage": ("Reconcile scope and coverage", 10),
    "quote": ("Prepare and compare quotes", 10),
    "signature": ("Review terms and evidence", 5),
    "delivery": ("Verify delivery and review outcome", 5),
}
MANUAL = {k:(12 if k=="check" else prior.MINUTES[k]) for k in TASKS}
DEFAULTS = dict(direct_access=.70, response=.21, gap_nomination=.50, gap_permission=.70,
                duplicate_tip=.05, freelancer_coverage=.25, freelancer_inbound=.50,
                oversight_minutes=10,
                **{k+"_minutes":v for k,v in MANUAL.items()},
                **{k+"_saved_minutes":v for k,(_,v) in TASKS.items() if v})
# Reviewers can override modeled administrative minutes. No elapsed or
# human approval step can be removed from the market by this mechanism.
LABOR = {"base":("Administrative reuse","Assume one record reduces repeated entry and packet preparation.",1,0),
         "half":("Half the time saved","Only half of the estimated clerical work is avoided.",.5,0),
         "none":("No time saved","All human work remains. The additional oversight still takes time.",0,0),
         "rework":("Corrections required","No benefit plus two minutes of corrections per assigned studio.",0,2)}
STRESS = {"scarce":("Scarce permissions","Only a fifth of expected gap permissions materialize. Checks still consume time."),
          "slow":("Long negotiations","Every strategy faces 60–120 additional days of contract review.")}
GUARDS = dict(namespace="simulation",synthetic=True,automatic_activation=False,
              sending_enabled=False,approved_for_contact=False,clearance_granted=False,
              purchasing_enabled=False,human_review_only=True,learning_enabled=False)


@dataclass(frozen=True)
class Access:
    direct: float
    freelancer: float
    inbound: float
    nominated: str
    candidate: float
    permission: float


def batch(pool, seed, rep):
    rng = Random(f"calls/test/{seed}/{rep}")
    access = Random(f"freelancer/access/{seed}/{rep}")
    inbox = Random(f"freelancer/inbound/{seed}/{rep}")
    routes = Random(f"scout/routes/{seed}/{rep}")
    order = list(pool)
    rng.shuffle(order)
    for i,p in enumerate(order):
        direct, freelancer, _ = (access.random() for _ in range(3))
        yield situation(rng,p,7*(i*5//len(pool))), Access(
            direct,freelancer,inbox.random(),routes.choice(OTHER),routes.random(),routes.random())


def routes(case, a, settings, stress):
    """Plan before any reply. A prior direct route or veto precludes all substitutes."""
    veto = case.draws[0] < .08
    direct = not veto and a.direct < settings["direct_access"]
    gap = not veto and not direct
    share = .2 if stress=="scarce" else 1
    tip = a.candidate < (settings["gap_nomination"] if gap else settings["duplicate_tip"])
    permitted = gap and tip and a.permission < settings["gap_permission"]*share
    eligible = gap and a.freelancer < settings["freelancer_coverage"]*share
    referral = a.inbound < (settings["freelancer_inbound"] if eligible else settings["duplicate_tip"])
    return direct, tip, permitted, referral, eligible and referral


def _log(tally, attempt, contact, partner=False):
    """Count shared tasks, including unsuccessful attempts at commercial stages."""
    path = attempt.outcome
    tally["contacted"] += 1
    if attempt.source=="introduced":
        tally["introduced"] += 1
        tally["partners"] += int(partner)
    if len(path.days)>=3:
        tally[("lag",path.days[2]-contact)] += 1
    for day in DAYS:
        tally[(day,"open")] += int(path.end>day)
        for stage,milestone in zip(STAGES,path.days):
            if milestone>day:
                break
            tally[(day,stage)] += 1
        # Charge work at the first recorded decision for that attempt. Do
        # not turn a failed check into a completed milestone or a license.
        for n,task in ((3,"quote"),(4,"signature"),(5,"delivery")):
            if len(path.days)<n-1:
                break
            decision = path.days[n-1] if len(path.days)>=n else path.end
            tally[(day,task)] += int(decision<=day)


def market(cases, settings, stress="base"):
    """Every extra route is evaluated as an addition to the same direct control."""
    groups = {k:Counter() for k in OPTIONS}
    direct = groups["direct"]
    world = prior.Scenario("paired","",direct_available=settings["direct_access"],
                           direct_response=settings["response"],referred_response=settings["response"],
                           gap_covered=1,long_review=stress=="slow")
    for case,a in cases:
        direct["assigned"] += 1
        direct["held"] += int(case.draws[0]<.08)
        ready, tip, permit, referral, freelance = routes(case,a,settings,stress)
        if ready:
            old = prior.simulate(case,(a.direct,0,1,1),prior.METHODS["direct"],world)
            _log(direct,old,case.launch+3)
        if tip:
            groups[a.nominated]["checks"] += 1
        if referral:
            groups["freelancer"]["checks"] += 1
        if permit or freelance:
            # The very same potential outcome is shared across hypothetical
            # routes. There is never a second try after nonresponse or refusal.
            result = prior.simulate(case,(a.direct,0,1,1),prior.METHODS["intro"],world)
            if permit:
                _log(groups[a.nominated],result,case.launch+10,a.nominated in PARTNERS)
            if freelance:
                _log(groups["freelancer"],result,case.launch+10,True)
                if permit:
                    overlap = Counter()
                    _log(overlap,result,case.launch+10,True)
                    groups["all"].subtract(overlap)
    for key in OTHER:
        groups["pool"].update(groups[key])
    groups["all"].update(groups["pool"])
    groups["all"].update(groups["freelancer"])
    for key in OPTIONS:
        if key!="direct":
            groups[key].update(direct)
    return groups


def usage(t,day):
    return dict(screen=t["assigned"],check=t["checks"],introduction=t["introduced"],
                approach=t["contacted"],discussion=t[(day,"called")],coverage=t[(day,"scoped")],
                quote=t[(day,"quote")],signature=t[(day,"signature")],delivery=t[(day,"delivery")])


def burden(counts,settings,scenario,cohorts):
    scale, extra = LABOR[scenario][2:]
    overhead = cohorts*settings["oversight_minutes"]+counts["screen"]*extra
    before = {k:settings[k+"_minutes"]*n for k,n in counts.items()}
    after = {k:before[k]-scale*n*settings.get(k+"_saved_minutes",0) for k,n in counts.items()}
    before["oversight"],after["oversight"] = 0,overhead
    return before,after


def _ratio(num,den):
    return num/den if den else None


def _median_lag(t):
    hist = Counter({key[1]:value for key,value in t.items() if isinstance(key,tuple) and key[0]=="lag"})
    return median(hist.elements()) if hist.total() else None


def _delta_interval(series,control):
    """Paired delta method for two ratios of totals, clustering by simulated batch."""
    n=len(series)
    def influence(rows):
        hours = sum(r[0] for r in rows)
        wins = sum(r[1] for r in rows)
        if wins<10 or n<10:
            return None
        rate=hours/wins
        return rate,[n*(h-rate*w)/wins for h,w in rows]
    earlier, later = influence(control),influence(series)
    if earlier is None or later is None:
        return None
    diff=earlier[0]-later[0]
    radius=1.96*stdev(a-b for a,b in zip(earlier[1],later[1],strict=True))/sqrt(n)
    return [diff-radius,diff+radius]


def _snapshot(t,day,settings,scenario,runs,total):
    counts=usage(t,day)
    before,after=burden(counts,settings,scenario,runs)
    accepted=t[(day,"accepted")]
    partner = t["partners"]*prior.MINUTES["partner_intro"]
    return dict(day=day,**{k:t[(day,k)]/runs for k in (*STAGES,"open")},
                per100_contacted=_ratio(accepted*100,t["contacted"]),
                per100_assigned=_ratio(accepted*100,t["assigned"]),
                per100_original=_ratio(accepted*100,total*runs),
                hours_per_delivery=_ratio(sum(after.values()),60*accepted),
                manual_hours_per_delivery=_ratio(sum(before.values()),60*accepted),
                partner_hours_per_delivery=_ratio(partner,60*accepted),
                combined_hours_per_delivery=_ratio(sum(after.values())+partner,60*accepted),
                operator_hours=sum(after.values())/(60*runs),
                manual_hours=sum(before.values())/(60*runs))


def summarize(batches, settings, total, name):
    runs=len(batches)
    scenario = name if name in LABOR else "base"
    rows,baseline=[],[]
    for key,label in OPTIONS.items():
        t=Counter()
        paired=[]
        for groups in batches:
            sample=groups[key]
            t.update(sample)
            before,after=burden(usage(sample,365),settings,scenario,1)
            wins=sample[(365,"accepted")]
            paired.append((sum(after.values())/60,wins))
            if key=="direct":
                baseline.append((sum(before.values())/60,wins))
        snapshots=[_snapshot(t,day,settings,scenario,runs,total) for day in DAYS]
        annual=snapshots[-1]
        before,after=burden(usage(t,365),settings,scenario,runs)
        stages=[dict(id=k,label=TASKS[k][0] if k in TASKS else "Additional oversight",
                     manual=before[k]/runs,assisted=after[k]/runs) for k in before]
        reference = rows[0]["manual_hours_per_delivery"] if rows else annual["manual_hours_per_delivery"]
        hours=annual["hours_per_delivery"]
        saved=reference-hours if reference is not None and hours is not None else None
        rows.append(dict(id=key,label=label,assigned=t["assigned"]/runs,held=t["held"]/runs,
                         contacted=t["contacted"]/runs,introduced=t["introduced"]/runs,
                         no_route=(t["assigned"]-t["held"]-t["contacted"])/runs,
                         checks=t["checks"]/runs,median_days_to_quote=_median_lag(t),
                         additional=t[(365,"accepted")]/runs-(rows[0]["accepted"] if rows else annual["accepted"]),
                         saved_hours=saved,saved_fraction=_ratio(saved,reference) if saved is not None else None,
                         saved_hours_mc95=_delta_interval(paired,baseline),
                         zero_batches=sum(1 for _,n in paired if not n)/runs,
                         stages=stages,snapshots=snapshots,**annual))
    label,detail = (LABOR[name][:2] if name in LABOR else STRESS[name])
    return dict(id=name,label=label,detail=detail,rows=rows)


def experiment(seed=41,runs=1000,profiles=None,calibration=None):
    if type(runs) is not int or not 2<=runs<=5000 or type(seed) is not int:
        raise ValueError("Use an integer seed and 2 to 5000 matched batches.")
    settings,meta=parameters(calibration,DEFAULTS)
    for key in TASKS:
        if settings.get(key+"_saved_minutes",0) >= settings[key+"_minutes"]:
            raise ValueError(f"Keep positive human time for {key} after savings.")
    day, rows, pool = population(profiles)
    # Exercise the same internal planning handoff as the operator workflow.
    # Retain only coverage counts, never company identities or route text.
    opportunities=None
    if profiles is None:
        planned=plan(rows,"studio-scope-v1")
        opportunities=sum(len(entry["channels"]) for entry in planned["rows"])
        if (planned["eligible"]!=len(pool) or opportunities!=len(pool)*len(CHANNELS)
                or any(e["approved_for_contact"] or bool(e["hold"])!=(profile(row) is None)
                       or set(e["channels"])!=(set() if e["hold"] else set(CHANNELS))
                       for e,row in zip(planned["rows"],rows,strict=True))):
            raise ValueError("Review disagreement between channel planning and public profile holds.")
    worlds=[]
    for stress in ("base",*STRESS):
        groups=[market(batch(pool,seed,i),settings,stress) for i in range(runs)]
        worlds.extend(summarize(groups,settings,len(rows),k)
                      for k in (LABOR if stress=="base" else (stress,)))
        del groups
    return dict(**GUARDS,seed=seed,runs=runs,profiles_as_of=day,total=len(rows),eligible=len(pool),
                held=len(rows)-len(pool),frozen_source=profiles is None,
                internal_plans_checked=opportunities,
                calibration=meta,worlds=worlds,channels=[
                    dict(id=k,label=v,role=PLAYBOOK[k][0],check=PLAYBOOK[k][1]) for k,v in CHANNELS.items()])


def build(destination,seed=41,runs=1000,profiles=None,calibration=None):
    dest=Path(destination).resolve()
    if dest.exists() or (dest.is_relative_to(PROJECT) and not dest.is_relative_to(PROJECT/"acquisition_flow")):
        raise ValueError("Choose a fresh output directory under acquisition_flow/ or a temporary directory.")
    template=Path(__file__).with_name("channels.html").read_text(encoding="utf-8")
    if template.count("__CHANNEL_DATA__")!=1:
        raise ValueError("Inspect the offline channel report template.")
    result=experiment(seed,runs,profiles,calibration)
    dest.mkdir(parents=True,exist_ok=False)
    review.write(dest/"results.json",result)
    page=template.replace("__CHANNEL_DATA__",encode(result).replace("<","\\u003c"))
    (dest/"Channels.html").write_text(page,encoding="utf-8")
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--seed",type=int,default=41)
    parser.add_argument("--runs",type=int,default=1000)
    parser.add_argument("--profiles",type=Path)
    parser.add_argument("--calibration",type=Path)
    args=parser.parse_args()
    result=build(args.out,args.seed,args.runs,args.profiles,args.calibration)
    print("Synthetic only. No messages, agreements, approvals or policy changes.")
    for row in result["worlds"][0]["rows"]:
        print(row["label"],"manual",row["manual_hours_per_delivery"],"assisted",row["hours_per_delivery"])
    print(args.out/"Channels.html")
