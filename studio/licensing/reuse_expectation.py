"""Numerical cross-check of the annual simulation mean, independent of its seeds.

Sum the discrete branches and integrate over fee sensitivity and seller
indication. No calls, synthetic draws, or external inputs enter this check.
"""
from math import exp, fsum, pi, prod, sqrt
from statistics import NormalDist

from . import buyer_model, channel_trial, commercial_choices, commercial_market
from . import holder_trial, price_lab, reuse_model

NORMAL = NormalDist()
PILOT = holder_trial.WORLDS["pilot"]
PARTIAL = buyer_model.PARTIAL
OVERLAP = reuse_model.OVERLAP


def _integrate(f, a, b, n):
    """Composite Simpson integration over n equal intervals."""
    if type(n) is not int or n < 2 or n % 2:
        raise ValueError("Use a positive even number of intervals.")
    step = (b-a)/n
    return step/3 * (f(a)+f(b)+fsum((4 if k%2 else 2)*f(a+k*step) for k in range(1,n)))


def _joint(rank, quote, correlation, n):
    """Probability of a rank below rank AND a quote draw below quote.

    Integrate the derivative of the bivariate normal CDF with respect to
    correlation (the joint density at the two cutoffs), starting at independence.
    """
    if rank == 0 or rank == 1 or correlation == 0:
        return rank*quote
    x,y = NORMAL.inv_cdf(rank),NORMAL.inv_cdf(quote)
    def density(r):
        v = 1-r*r
        return exp(-(x*x-2*r*x*y+y*y)/(2*v))/(2*pi*sqrt(v))
    return rank*quote+_integrate(density,0,correlation,n)


def _new_information(setting):
    """Probability the single selected item is useful and not a duplicate."""
    fresh = 1-OVERLAP.overlap
    if setting is None:
        return fresh
    # A mistaken coverage check can also displace a fresh primary.
    def replacement(different):
        good_flag = different*setting.gap_signal
        no_flag = 1-good_flag-(1-different)*setting.redundant_signal
        return good_flag*(1+no_flag)*setting.useful
    different = fresh*(1-setting.shared)
    return (fresh*(1-setting.false_match) +
            fresh*setting.false_match*replacement(different+setting.shared) +
            OVERLAP.overlap*setting.coverage*replacement(different))


def _response(p, world, fresh=1):
    """Probability and threshold for a mismatch, a repeat or a relevant new item."""
    return ((1-world.relevance,p*(1-world.mismatch)),
            (world.relevance*(1-fresh),p),
            (world.relevance*fresh,p+(1-p)*world.recovery))


def _stage(index, fresh, transform, cdf=lambda x:x):
    return fsum(w*v*cdf(q)
                for w,p in _response(commercial_market.BASE[index],buyer_model.BASE) if w
                for v,q in _response(transform(p),OVERLAP,fresh) if v)


def _commercial(fresh, n):
    # Quote and buyer sensitivities are independent uniforms over 20–50.
    # Integrate the two marginals separately inside each indication band.
    def terms(price,scale,p):
        return price_lab.evaluate(price,price_lab.Economics(2,4,100,.5,.7,scale,scale),
                                  quote=p,buyer=p)
    def contribution(price,lower,upper):
        def band(p):
            return (_joint(upper,p,PARTIAL.correlation,n)-_joint(lower,p,PARTIAL.correlation,n))
        def seller(scale):
            return _stage(1,fresh,lambda p:terms(price,scale,p).quote,band)
        def buyer(scale):
            return _stage(2,fresh,lambda p:terms(price,scale,p).buyer)
        if price=="fixed":
            return seller(35)*buyer(35)
        return _integrate(seller,20,50,n)/30 * _integrate(buyer,20,50,n)/30
    low,mid = commercial_choices.LOW_CUTOFF,commercial_choices.STANDARD_CUTOFF
    indicated = (contribution("low",0,low)+contribution("fixed",low,mid)+
                 contribution("high",mid,1))
    return PARTIAL.disclosure*indicated+(1-PARTIAL.disclosure)*contribution("fixed",0,1)


def _verified_call():
    settings = channel_trial.DEFAULTS
    direct = settings["direct_access"]
    partner = settings["gap_nomination"]*settings["gap_permission"]
    freelancer = settings["freelancer_coverage"]*settings["freelancer_inbound"]
    route = direct+(1-direct)*(1-(1-partner)*(1-freelancer))
    found = PILOT.availability*holder_trial.PERMISSION
    return .92*(found*PILOT.response+(1-found)*route*settings["response"]*PILOT.receipt)


def _empty(pool,setting,n):
    fresh = _new_information(setting)
    scope = _stage(0,fresh,lambda p:p+p*(1-p)*PARTIAL.available*(1-PARTIAL.shared))
    # Outreach/reply and all remaining mandatory reviews are independent.
    fixed = _verified_call()*scope*_commercial(fresh,n)*.91*.82*.95*.92*.94
    return prod(1-fixed*(.84 if p.team_clue else .53)*(.90 if p.sales_clue else .67)*
                (.765+.07*(p.segment=="qa")) for p in pool)


def check(pool):
    """Expected empty shares and a resolution diagnostic for the fixed annual model."""
    # Worst launch, approach, call wait, scope, quote, offer, two examples,
    # signing, extension, delivery, delay, final review and all new tasks.
    # No credit for parallel preparation. All three eligible fee bands have zero wait.
    latest = (28+3+7+PILOT.extra_days+21+10+11+
              max(o.days for o in buyer_model.OFFERS.values())+3+74+90+28+42+10+
              sum(days for _,days in buyer_model.WORK.values()))
    if latest>365 or len(pool)!=25:
        raise ValueError("Recheck the 25 eligible profiles and the 365-day cutoff.")
    plans = dict(control=None,targeted=reuse_model.BASE)
    coarse = {k:_empty(pool,s,32) for k,s in plans.items()}
    fine = {k:_empty(pool,s,64) for k,s in plans.items()}
    return dict(**fine,latest_day_bound=latest,intervals=[32,64],
                max_change=max(abs(fine[k]-coarse[k]) for k in plans),
                control_fresh=_new_information(None),
                targeted_fresh=_new_information(reuse_model.BASE))
