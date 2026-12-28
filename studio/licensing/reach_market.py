"""Synthetic one-decision calendar. No external data, action, contact or purchase."""
from dataclasses import dataclass
from itertools import product
from typing import NamedTuple

from .growth_market import Path, review_path
from .planning import response as reviewed_response
from .speed import BID_PREP
from .speed_agents import PARALLEL, reschedule


SIGNALS = {
    "now": ("No timing signal", "Use the approved one-scene bid without a recent event. In a timed plan this is the deadline fallback."),
    "handoff": ("Port sign-off", "At platform handoff, check whether an original release scene is already packaged. Exclude the porting partner’s work."),
    "migration": ("Tool retirement", "Before an old toolchain is archived, check whether one original scene and its test still run."),
    "patch": ("Patch closeout", "After a maintenance release is verified, consider one regression case from that finished patch."),
    "catalog": ("Catalog review", "When a licensing team reopens a backlist, check custody of one release and its artwork before any discussion."),
}
ROUTES = {
    "owner": ("Direct business route", "Use the independently approved commercial route for the title."),
    "partner": ("Producer introduction", "A port, QA or tool partner can invite a producer to opt in. Neither project materials nor private contact records pass through the partner."),
    "desk": ("Seller-led bid review", "An opted-in publisher or licensing representative reviews an anonymized buyer requirement at an existing rights meeting. The rights holder decides whether to participate."),
}
OFFERS = {
    "license": ("As-is license", "A fixed fee for one existing scene with matching source, first-party artwork and an existing test. No additional engineering."),
    "prep": ("Archive retrieval fee", "Separately budget a capped fee for the studio’s retrieval effort. No rights or license credit come with the fee."),
    "test": ("Return a regression test", "Include a reusable check the studio can keep alongside the paid evaluation license. Scope the maintenance obligation first."),
    "terms": ("Seller’s own agreement", "Begin with the seller’s form and one narrow evaluation schedule. Preserve separate review of AI use, security, scope and recipient."),
}
EVENTS = tuple(k for k in SIGNALS if k != "now")
ACTIONS = tuple(product(ROUTES,OFFERS))
ARMS = tuple(product(SIGNALS,ROUTES,OFFERS))
# Assumptions, not actual industry rates. The independent timing draws describe a
# possible event during a 90-day watch, followed by verification. No use of targets.
INCIDENCE = dict(handoff=.22, migration=.11, patch=.52, catalog=.24)
DELTA = dict(now=0, handoff=.16, migration=.10, patch=.12, catalog=.14)
CHANNEL = dict(now="desk",handoff="partner",migration="partner",patch="partner",catalog="desk")
MATCH = dict(now="license",handoff="license",migration="prep",patch="test",catalog="terms")
INTEREST = dict(license=0, prep=.12, test=.04, terms=.035)
EXTRA = dict(license=0, prep=12, test=6, terms=3)
DEADLINE = 90


@dataclass(frozen=True)
class World:
    label: str
    detail: str
    frequency: float = 1
    network: float = 1
    verification: float = .80
    neutral: bool = False
    slow: bool = False
    weak_delivery: bool = False
    shared: float = .35
    quiet: float = 0
    pairing: bool = True


WORLDS = {
    "base": World("Working assumptions", "Unverified baseline assumptions about event frequency and opt-in access. The three reference rows stay fixed throughout."),
    "network": World("Established partner network", "Same event frequency. Double the chance of a separately permitted introduction, capped at 95%.", network=2),
    "dense": World("Frequent events and strong access", "An upside test with 1.5 times the event frequency and twice the opt-in access. No such network has been confirmed.",1.5,2),
    "scarce": World("Rare, stale signals", "Half the event frequency and access. Only half the events can be verified.",.5,.5,.5),
    "weak": World("Calls without delivery", "Extra paid work draws attention but rarely produces a usable package.", weak_delivery=True),
    "slow": World("Slower negotiations", "New proposals face another 60–120 days of review. Reference results stay fixed.", slow=True),
    "neutral": World("No commercial effect", "No tactic improves call or conversion rates. Waiting and missed introductions still cost time.", neutral=True),
    "linked": World("Overlapping channels", "Both channel checks depend on the same relationships. Having two channels may add little.", shared=1),
    "quiet": World("Persistent inactivity", "For half of those without a verified event, the next 90 days are also quiet. Tests the extra watch period.", quiet=.5),
    "unmatched": World("No offer matching advantage", "Remove the assumed benefit of matching an offer to a particular event. Keep timing, access and general offer effects.", pairing=False),
}


class Conditions(NamedTuple):
    events: tuple
    access: float
    fallback: float
    alternate: float
    common: float


class Window(NamedTuple):
    signal: str
    day: int  # offset from assigned launch


class Attempt(NamedTuple):
    path: Path
    signal: str
    route: str


def conditions(rng):
    # Additional draws never shift the previous calendar, identities or approvals.
    return Conditions(tuple((rng.random(),rng.random(),rng.randint(1,DEADLINE)) for _ in EVENTS),
                      rng.random(),rng.random(),rng.random(),rng.random())


def calendar(profile, draws, world):
    """Observed arrivals in chronological order. Neither agent sees future rows."""
    verified = []
    for signal,(arrival,check,day) in zip(EVENTS,draws.events,strict=True):
        frequency = INCIDENCE[signal]
        if signal in ("handoff","migration") and profile.segment=="tools":
            frequency += .08
        if signal=="patch" and profile.segment=="qa":
            frequency += .10
        if arrival < min(.95,frequency*world.frequency) and check < world.verification:
            verified.append(Window(signal,day))
    return sorted(verified,key=lambda w:w.day)


def first(arrivals, deadline=DEADLINE, signal=None):
    """A registered trigger or a single fallback at expiry. No best-event hindsight."""
    if signal=="now":
        return Window("now",0)
    for observed in arrivals:
        if observed.day>deadline:
            break
        if signal is None or observed.signal==signal:
            return observed
    return Window("now",deadline)


def access_odds(signal,route):
    if route=="owner":
        return 0.
    if signal=="now":
        return .18 if route=="partner" else .16
    return (.42 if route=="partner" else .32) + .12*(CHANNEL[signal]==route)


def response(signal, route, offer, world):
    if world.neutral:
        return .21
    rate = .21 + DELTA[signal] + INTEREST[offer]
    if route!="owner":
        rate += (.24 if route=="partner" else .30) + .065*(CHANNEL[signal]==route)
    if world.pairing and signal!="now" and MATCH[signal]==offer:
        rate += .06
    if world.weak_delivery and offer=="prep":
        rate += .08
    return min(.95,rate)


def after_call(case,call,signal,offer,world):
    # Match effects are assumptions. They never change ownership, eligibility,
    # approvals, delivery checks or the technical review requirement.
    fit = .5
    if not world.neutral:
        if signal!="now":
            fit += .10 + (.32 if world.pairing and MATCH[signal]==offer else 0)
        if offer=="prep":
            fit -= .23
    scope, quote, buyer, quality = .55+.18*fit, .65+.17*fit, .59+.17*fit, .68+.17*fit
    quality += .07*(case.profile.segment=="qa")
    if not world.neutral:
        if offer=="prep":
            quote += .09
            quality -= .12
            if world.weak_delivery:
                quote, buyer, quality = .95, .45, .22
        if offer=="test":
            quality += .04
        if offer=="terms":
            buyer += .035
    raw = review_path(case,call,scope,quote,buyer,quality,quote_extra=EXTRA[offer],
                      long_review=world.slow)
    return reschedule(case,raw,PARALLEL)


def attempt(case, draws, window, action, world, backup=False):
    """At most one permitted route. Permission failure is different from silence."""
    if action not in ACTIONS or window.signal not in SIGNALS or not 0<=window.day<=2*DEADLINE:
        raise ValueError("Use a listed intervention and a valid calendar window.")
    if case.draws[0]<.08:
        return Attempt(Path((),case.launch,"manual_outreach_hold"),"","")
    route,offer = action
    signal = window.signal
    start = case.launch + window.day + BID_PREP
    if route!="owner":
        # No invitation was made if the channel was unavailable. An independently
        # allowed business route can substitute BEFORE a single approach.
        start += 12 if backup or route=="desk" else 7
        availability = {"partner":draws.access,
                        "desk":draws.access if draws.common < world.shared else draws.alternate}
        if availability[route] >= min(.95,world.network*access_odds(signal,route)):
            other = "desk" if route=="partner" else "partner"
            if backup and availability[other] < min(.95,world.network*access_odds(signal,other)):
                route = other
            elif draws.fallback >= .80:
                return Attempt(Path((),start,"no_permitted_introduction"),signal,"")
            else:
                route = "owner"
    if case.draws[3] >= reviewed_response(response(signal,route,offer,world)):
        path = Path((),start+28,"no_response")
    else:
        call = start+3+int(case.draws[4]*19)
        path = after_call(case,call,signal,offer,world)
    return Attempt(path,signal,route)
