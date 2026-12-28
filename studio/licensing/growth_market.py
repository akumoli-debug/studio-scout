"""Calendar-day synthetic market. No optimizer can set a permission, review or receipt."""
from dataclasses import dataclass
from math import sqrt
from typing import NamedTuple

from .growth_calls import BUYER, STUDIO, Profile, dialogue, Bundle
from .planning import response

DAYS = (30,60,90,120,180,270,365)
HORIZON = 180
STAGES = ("called","scoped","quoted","signed","delivered","accepted")
WORLDS = {
    "base": ("Production fit", "Technical introductions and offers matched to a stated concern help. Partners can still be unavailable."),
    "neutral": ("No preference", "Every strategy has identical probabilities and delays. This checks for accidental differences."),
    "slow": ("Long review", "The same commercial fit faces a second 60–120 day review. Follow the cohort beyond day 180."),
    "trap": ("Easy quotes", "Some extras attract quotes but delay or derail delivery. A quote carries no acceptance reward."),
    "simple": ("Simple terms preferred", "The studio favors direct discussion and a standard license over workshops and extra deliverables."),
}

# Each coefficient describes a hypothetical environment, not estimated behavior.
# Both control and challengers go through the same stages and use the same draws.
REACH = {
    "qa":    dict(direct=.21, demo=.41, port=.32, archive=.24),
    "tools": dict(direct=.21, demo=.28, port=.43, archive=.29),
    "other": dict(direct=.21, demo=.23, port=.27, archive=.34),
}
QUESTION_FIT = {"proof":"trace", "adoption":"trace", "authority":"rights", "budget":"burden"}
OFFER_FIT = {"isolation":"test", "security":"boundary", "authority":"boundary", "timing":"prep"}
ROUTE_WAIT = {"direct":(0,0),"demo":(2,7),"port":(7,28),"archive":(5,14)}
OFFER_WAIT = {"pilot":0,"test":6,"boundary":4,"prep":12}


@dataclass(frozen=True)
class Situation:
    profile: Profile
    launch: int
    buyer: str
    blocker: str
    draws: tuple


def situation(rng, profile, launch):
    if type(profile) is not Profile or launch < 0:
        raise ValueError("Use anonymous feature profiles and nonnegative calendar offsets.")
    buyer = rng.choice(sorted(BUYER))
    blocker = rng.choice(sorted(STUDIO))
    return Situation(profile,launch,buyer,blocker,tuple(rng.random() for _ in range(26)))


class Path(NamedTuple):
    days: tuple  # prefix of STAGES, starting with the first simulated conversation
    end: int
    reason: str

    def accepted(self, cutoff=HORIZON):
        return len(self.days) == len(STAGES) and self.days[-1] <= cutoff

    def pending(self, cutoff):
        return bool(self.days and self.days[0] <= cutoff < self.end)


def _span(x,low,high):
    return low + int(x * (high+1-low))


def legal_days(x):
    """Developer-chosen triangular 14 / 35 / 74, centered on a 41-day comparator."""
    return round(14 + sqrt(x*60*21) if x<21/60 else 74 - sqrt((1-x)*60*39))


def simulate(s, arm, market="base"):
    if market not in WORLDS or type(arm) is not Bundle:
        raise ValueError("Unknown intervention or market.")
    p, u = s.profile, s.draws
    r,q,o = arm.route, arm.question, arm.offer
    start = s.launch
    if u[0] < .08:
        return Path((),start,"manual_outreach_hold")
    neutral = market == "neutral"
    simple = market == "simple"
    trap = market == "trap"
    if not neutral and r=="port" and u[1] >= .80:
        return Path((),start+14,"no_permitted_introduction")
    reach = REACH[p.segment][r]
    if neutral:
        reach = .25
    elif simple:
        reach = .31 if r=="direct" else .19
    start += 0 if neutral else _span(u[2],*ROUTE_WAIT[r])
    if u[3] >= response(reach):
        return Path((),start+28,"no_response")
    call = start + _span(u[4],3,21)
    matched_q = QUESTION_FIT[s.buyer] == q
    matched_o = OFFER_FIT[s.blocker] == o
    scope_odds = .55 + .18*matched_q - .06*(q!="inventory" and not matched_q)
    quote_odds = .65 + .17*matched_o - .06*(o!="pilot" and not matched_o)
    buyer_odds = .59 + .09*matched_q + .08*matched_o
    quality = .68 + .07*(p.segment=="qa") + .10*matched_q + .07*matched_o
    if neutral:
        scope_odds,quote_odds,buyer_odds,quality = .55,.65,.59,.68
    elif simple:
        scope_odds = .68 if q=="inventory" else .51
        quote_odds = .75 if o=="pilot" else .52
        buyer_odds = .68 if o=="pilot" else .50
        quality = .76 if o=="pilot" else .59
    elif trap and o!="pilot":
        quote_odds = .94
        buyer_odds = .52
        quality = .27
    return review_path(s, call, scope_odds, quote_odds, buyer_odds, quality,
                       quote_extra=0 if neutral else OFFER_WAIT[o],
                       long_review=market=="slow", delivery_extra=21 if trap and o!="pilot" else 0)


def review_path(s, call, scope_odds, quote_odds, buyer_odds, quality, *,
                quote_extra=0, long_review=False, delivery_extra=0):
    """Common fictional review sequence. Market scenarios cannot set a gate result."""
    p, u = s.profile, s.draws
    if u[0] < .08:
        return Path((),s.launch,"manual_outreach_hold")
    # Studio eligibility and the ability to clear the assets are independent of pitch.
    if u[5] >= (.84 if p.team_clue else .53) or u[6] >= (.90 if p.sales_clue else .67):
        return Path((call,),call+7,"fit_unverified")
    scope = call + _span(u[7],3,10)
    if u[8] >= scope_odds:
        return Path((call,),scope,"no_scope")
    quote = scope + _span(u[9],2,11) + quote_extra
    if u[10] >= quote_odds:
        return Path((call,scope),quote,"no_qualified_quote")
    # A reviewed commercial quote is neither a signature nor acceptance.
    commercial = (call,scope,quote)
    if u[11] >= .91:
        return Path(commercial,quote+7,"manual_terms_hold")
    if u[12] >= buyer_odds:
        return Path(commercial,quote+14,"commercial_decline")
    signing = quote + legal_days(u[13])
    if u[14] < .23:
        signing += _span(u[15],30,90)
    if long_review:
        signing += _span(u[16],60,120)
    # Elapsed time cannot convert failed authority or an unmatched recipient into approval.
    if u[17] >= .82 or u[18] >= .95:
        return Path(commercial,signing,"rights_or_recipient_hold")
    contracted = commercial+(signing,)
    delivery = signing + _span(u[19],14,28)
    if u[20]<.15:
        delivery += _span(u[21],14,42)
    delivery += delivery_extra
    if u[22] >= .92:
        return Path(contracted,delivery,"delivery_failed")
    delivered = contracted+(delivery,)
    final = delivery + _span(u[23],3,10)
    if u[24] >= quality:
        return Path(delivered,final,"failed_reproduction")
    if u[25] >= .94:
        return Path(delivered,final,"manual_final_hold")
    return Path(delivered+(final,),final,"accepted")


def adapt(policy, s):
    # The simulator can evaluate an entire contingent plan in advance. A later
    # component has no causal effect on a preceding event or its date.
    r = policy.route(s.profile)
    context = dialogue(s.buyer,s.blocker)
    return Bundle(r,policy.question(context.focus),policy.offer(context.obstacle))
