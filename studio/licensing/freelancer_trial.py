"""Matched synthetic channel test. No contact, package access, or operator updates."""
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from random import Random

from .__main__ import PROJECT, desk, encode
from .growth_calls import profile
from .growth_market import Path as Outcome, review_path, situation
from .speed_agents import PARALLEL, reschedule
from .. import review


@dataclass(frozen=True)
class Strategy:
    label: str
    detail: str
    introductions: bool = False
    preparation: bool = False
    inbound_only: bool = False


METHODS = {
    "direct": Strategy("Studio direct", "Use an approved licensing desk or business route only."),
    "intro": Strategy("Add introductions", "Only for an uncontacted studio with no direct path. Check the introduction agreement and both opt-ins first.", True),
    "helper": Strategy("Add preparation", "After the studio confirms scope, check whether it authorized help with its checklist. No project files.", False, True),
    "both": Strategy("Use both roles", "Try an introduction only for a route gap. Separately check preparation authority after scope. Count each studio once.", True, True),
    "inbound": Strategy("Inbound referrals only", "Keep the direct route. Review only referrals already offered, including duplicates and failed permission checks. Use one only for a genuine gap.", introductions=True, inbound_only=True),
}


@dataclass(frozen=True)
class Scenario:
    label: str
    detail: str
    # Hypotheses supplied before simulation. No training or winner selection.
    direct_available: float = .70
    gap_covered: float = .25
    direct_response: float = .21
    referred_response: float = .21
    helper_available: float = .50
    referral_check_minutes: int = 12
    delegated_minutes: int = 30
    long_review: bool = False
    inbound_share: float = .50
    unusable_tip_rate: float = .05


SCENARIOS = {
    "same": Scenario("Equal response", "One in four route gaps can be filled. No conversion advantage for an introduction. A helper can take on 30 minutes of coordination."),
    "none": Scenario("No new access or time savings", "All freelancer relationships overlap existing routes. Screening still takes time. No tasks can be delegated.", gap_covered=0, delegated_minutes=0),
    "scarce": Scenario("Scarce permissions", "Only 5% of route gaps have a verified introduction. Referred studios take fewer calls. Checks take 25 minutes.", gap_covered=.05, referred_response=.14, referral_check_minutes=25, delegated_minutes=10),
    "network": Scenario("Established relationships", "Half of gaps have a permitted introduction. Referred studios take a call 35% of the time. Neither assumption has been verified.", gap_covered=.50, referred_response=.35),
    "overlap": Scenario("Good direct coverage", "Direct routes already cover 90% of cleared cases. The same 25% of remaining gaps can be filled.", direct_available=.90),
    "slow": Scenario("Long review", "Every route faces the same extra 60–120 days of review. Open cases stay in the denominator.", long_review=True),
}
# Calendar days and team-minutes are distinct. No price or rate card is assumed.
MINUTES = dict(screen=8, approach=10, introduction=10, partner_intro=20, discussion=30,
               coverage=45, helper_check=5, helper_coordination=8, partner_prep=45,
               quote=35, signature=55, delivery=75)


@dataclass(frozen=True)
class Attempt:
    outcome: Outcome
    source: str
    referral_checked: bool
    helper_checked: bool
    helper: bool
    operator: int
    partner: int


def simulate(case, access, strategy, scenario):
    """One synthetic studio. A missing route can be filled, a veto cannot."""
    u = case.draws
    op, partner = MINUTES["screen"], 0
    direct, introduction, support, inbound = access
    hold = u[0] < .08
    gap = direct >= scenario.direct_available
    permitted = not hold and gap and introduction < scenario.gap_covered
    # Model unsolicited leads conditional on eligibility, never on future outcomes.
    # The operator pays for every incoming check, even for a veto or a duplicate.
    if strategy.inbound_only:
        check = inbound < (scenario.inbound_share if permitted else scenario.unusable_tip_rate)
    else:
        check = not hold and gap and strategy.introductions
    if check:
        op += scenario.referral_check_minutes
    if hold:
        return Attempt(Outcome((),case.launch,"manual_hold"),"",check,False,False,op,0)
    if gap and not (check and permitted):
        return Attempt(Outcome((),case.launch,"no_route"),"",check,False,False,op,0)
    source = "introduced" if gap else "direct"
    if gap:
        op += MINUTES["introduction"]
        partner += MINUTES["partner_intro"]
    op += MINUTES["approach"]
    start = case.launch + 3 + (7 if gap else 0)
    probability = scenario.referred_response if gap else scenario.direct_response
    if u[3]>=probability:
        return Attempt(Outcome((),start+28,"no_response"),source,check,False,False,op,partner)
    op += MINUTES["discussion"]
    call = start + 3 + int(19*u[4])
    # Reuse the previous midpoint review model for *every* channel. The first
    # conversation concerns a count only. No fee, quote or signature earns credit.
    raw = review_path(case,call,.64,.735,.675,.765+.07*(case.profile.segment=="qa"),
                      long_review=scenario.long_review)
    path = reschedule(case,raw,PARALLEL)
    scoped = len(path.days)>=2
    helper_checked = scoped and strategy.preparation
    helper = helper_checked and support < scenario.helper_available
    if scoped:
        op += MINUTES["coverage"]
    if helper_checked:
        op += MINUTES["helper_check"]
    if helper:
        # No shortcut to rights, technical checks or human final acceptance.
        op += MINUTES["helper_coordination"] - scenario.delegated_minutes
        partner += MINUTES["partner_prep"]
    # Charge work even if a quote, terms review or delivery attempt fails.
    # For unresolved attempts charge on resolution, never past the horizon.
    for n,task in ((3,"quote"),(4,"signature"),(5,"delivery")):
        if len(path.days) < n-1:
            break
        resolved = path.days[n-1] if len(path.days)>=n else path.end
        if resolved<=365:
            op += MINUTES[task]
    return Attempt(path,source,check,helper_checked,helper,op,partner)


def count(tally,a):
    path = a.outcome
    tally["assigned"] += 1
    tally["contacted"] += int(bool(a.source))
    tally["direct"] += int(a.source=="direct")
    tally["introduced"] += int(a.source=="introduced")
    tally["referral_checks"] += int(a.referral_checked)
    tally["helper_checks"] += int(a.helper_checked)
    tally["helpers"] += int(a.helper)
    tally["operator_minutes"] += a.operator
    tally["partner_minutes"] += a.partner
    for i,k in enumerate(("conversations","scopes","quotes","signed","delivered","accepted")):
        tally[k] += int(len(path.days)>i and path.days[i]<=365)
    tally["accepted60"] += int(path.accepted(60))
    tally["accepted180"] += int(path.accepted(180))
    tally["open180"] += int(path.pending(180))
    tally["open365"] += int(path.pending(365))
    tally["from_introductions"] += int(a.source=="introduced" and path.accepted(365))
    tally["assisted_deliveries"] += int(a.helper and path.accepted(365))
    tally["unanswered"] += int(path.reason=="no_response")
    tally["no_route"] += int(path.reason=="no_route")
    tally["manual_hold"] += int(path.reason=="manual_hold")


def ratio(n,d):
    return n/d if d else None


def report(tally,baseline,runs,check_minutes):
    accepted = tally["accepted"]
    op, partner = tally["operator_minutes"],tally["partner_minutes"]
    additional = accepted-baseline["accepted"]
    needed = (baseline["accepted"]*(op/baseline["operator_minutes"]-1)/runs
              if baseline["accepted"] and baseline["operator_minutes"] else None)
    limit = None
    if accepted and baseline["accepted"] and tally["referral_checks"]:
        budget = accepted * baseline["operator_minutes"] / baseline["accepted"]
        limit = check_minutes + (budget-op)/tally["referral_checks"]
        if abs(limit)<1e-9:
            limit = 0
    return dict(**{field:n/runs for field,n in tally.items()},
                per100_contacted=ratio(100*accepted,tally["contacted"]),
                per100_assigned=ratio(100*accepted,tally["assigned"]),
                operator_hours=op/(60*runs),partner_hours=partner/(60*runs),
                hours_per_delivery=ratio(op,60*accepted),
                partner_hours_per_delivery=ratio(partner,60*accepted),
                combined_hours_per_delivery=ratio(op+partner,60*accepted),
                accepted_per_100_operator_hours=ratio(6000*accepted,op),
                additional=additional/runs,needed=needed,check_limit_minutes=limit,
                monthly=accepted/(12*runs))


def experiment(seed=41,runs=1000):
    from .freelancers import examples
    if type(runs) is not int or not 2<=runs<=5000:
        raise ValueError("Use 2 to 5000 matched offline batches.")
    as_of, rows = desk()
    pool = [p for row in sorted(rows,key=lambda r:r["id"]) if (p:=profile(row)) is not None]
    if len(rows)!=30 or len({r["id"] for r in rows})!=30 or len(pool)!=25:
        raise ValueError("Recheck study holds before rerunning.")
    stats = {w:{m:Counter() for m in METHODS} for w in SCENARIOS}
    for i in range(runs):
        rng = Random(f"calls/test/{seed}/{i}")
        channel = Random(f"freelancer/access/{seed}/{i}")
        inbox = Random(f"freelancer/inbound/{seed}/{i}")
        order = list(pool)
        rng.shuffle(order)
        for index,p in enumerate(order):
            case = situation(rng,p,index//5*7)
            access = (channel.random(),channel.random(),channel.random(),inbox.random())
            for key,world in SCENARIOS.items():
                for name,method in METHODS.items():
                    count(stats[key][name],simulate(case,access,method,world))
    worlds = []
    for key,world in SCENARIOS.items():
        group = stats[key]
        outcomes = [dict(id=k,label=m.label,detail=m.detail,
                         **report(group[k],group["direct"],runs,world.referral_check_minutes))
                    for k,m in METHODS.items()]
        worlds.append(dict(id=key,label=world.label,detail=world.detail,rows=outcomes,assumptions=asdict(world)))
    return dict(namespace="simulation",synthetic=True,automatic_activation=False,
                sending_enabled=False,purchasing_enabled=False,clearance_granted=False,
                human_review_only=True,seed=seed,runs=runs,profiles_as_of=as_of,total=len(rows),
                eligible=len(pool),worlds=worlds,minutes=MINUTES,examples=examples())


def build(destination,seed=41,runs=1000):
    dest=Path(destination).resolve()
    if dest.exists() or (dest.is_relative_to(PROJECT) and not dest.is_relative_to(PROJECT/"freelancer_channel")):
        raise ValueError("Choose a fresh directory under freelancer_channel or a new temporary path.")
    template=Path(__file__).with_name("freelancer.html").read_text(encoding="utf-8")
    if template.count("__FREELANCER_DATA__")!=1:
        raise ValueError("Check the freelancer report template.")
    result=experiment(seed,runs)
    payload=encode(result).replace("<","\\u003c")
    dest.mkdir(parents=True,exist_ok=False)
    review.write(dest/"results.json",result)
    (dest/"Freelancers.html").write_text(template.replace("__FREELANCER_DATA__",payload),encoding="utf-8")
    return result
