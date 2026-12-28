"""Fictional pricing schedules for paired offline experiments.

All values are dimensionless budget units per opportunity. Nothing is an
observed price, a budget authorization or an offer. Draw the latent economics
once per opportunity from a separate stream, then reuse them for every arm.
None of these draws can reveal a future decision or change a human gate.
"""
from dataclasses import dataclass
from math import exp


CAP = 100
PRICES = {
    "fixed": "Fixed fee · 80",
    "low": "Lower fixed fee · 60",
    "high": "Higher fixed fee · 100",
    "credit": "Credited feasibility fee",
    "milestone": "Two milestones",
    "unit": "Capped price per lot",
    "floor": "Seller floor and acceptance bonus",
}
DETAILS = {
    "fixed": "80 at signature, including the work of retrieval.",
    "low": "60 at signature on exactly the same scope.",
    "high": "100 at signature on exactly the same scope.",
    "credit": "4–12 for a separately approved feasibility report at quote. Credit it toward 80 at signature. The studio keeps the report fee if no license follows.",
    "milestone": "25 at signature and 55 after final acceptance.",
    "unit": "20 per scoped lot, payable only when the entire package passes final review. Two to five lots, capped at 100.",
    "floor": "60 at signature and a 20 bonus after final acceptance.",
}
WORLDS = ("base", "flat", "tight", "cautious")


@dataclass(frozen=True)
class Economics:
    lots: int
    preparation: int
    tight_cap: int
    signing_belief: float
    acceptance_belief: float
    seller_scale: float
    buyer_scale: float

    def __post_init__(self):
        for x,lo,hi in ((self.lots,2,5),(self.preparation,4,12),(self.tight_cap,60,CAP)):
            if type(x) is not int or not lo<=x<=hi:
                raise ValueError("Check the simulated lot count, report fee and budget.")
        for x,lo,hi in ((self.signing_belief,.4,.7),(self.acceptance_belief,.6,.9),
                        (self.seller_scale,20,50),(self.buyer_scale,20,50)):
            if type(x) not in (int,float) or not lo<=x<=hi:
                raise ValueError("Check the simulated beliefs and price sensitivity.")


def draw(rng):
    """Independent uniform assumptions, unrelated to a studio's identity."""
    return Economics(
        2+int(4*rng.random()), 4+int(9*rng.random()), 60+int(41*rng.random()),
        .4+.3*rng.random(), .6+.3*rng.random(),
        20+30*rng.random(), 20+30*rng.random(),
    )


@dataclass(frozen=True)
class Schedule:
    quote: float
    buyer: float
    days: int
    minutes: int
    cap: int
    report: int
    signing: int
    acceptance: int

    def cost(self, scoped, quoted, signed, accepted):
        """Accrued outlay through the observed stages, including incomplete deals."""
        if (any(type(v) is not bool for v in (scoped,quoted,signed,accepted))
                or not accepted<=signed<=quoted<=scoped):
            raise ValueError("Record scope, quote, signature and acceptance in order.")
        if signed and self.report+self.signing+self.acceptance>self.cap:
            raise ValueError("The maximum commitment exceeds the simulated budget.")
        return self.report*quoted + self.signing*signed + self.acceptance*accepted


# Report fee, signing fee, acceptance fee, added calendar days, review minutes.
# Report fees assume a distinct approved service completed at quote. They are
# sunk even after a later commercial refusal. No other fee precedes signature.
_TERMS = {
    "fixed": (0,80,0,0,0),
    "low": (0,60,0,0,0),
    "high": (0,100,0,0,0),
    "milestone": (0,25,55,2,7),
    "floor": (0,60,20,2,5),
}


def _shift(p,delta):
    """Shift log odds while preserving the control and structural zero or one."""
    if not delta or p in (0,1):
        return p
    return p/(p+(1-p)*exp(-delta))


def evaluate(price, econ, *, quote=.795, buyer=.725, world="base"):
    """Compute commercial probabilities relative to the fixed 80-unit control.

    A report fee on an unsigned quote increases expected cost per signature by
    fee * (1 - p_signed) / p_signed. The unpaid completion balance discounts
    expected receipts by balance * (1 - p_accepted). Both parties share these
    subjective beliefs except in the cautious scenario. Each side's scale is
    the change in expected units that shifts its log odds by one. The effects
    have opposite signs. No shape has an independent conversion bonus.
    """
    if price not in PRICES or world not in WORLDS or not isinstance(econ,Economics):
        raise ValueError("Choose a registered synthetic price, scenario and economic draw.")
    if any(type(p) not in (int,float) or not 0<=p<=1 for p in (quote,buyer)):
        raise ValueError("Use probabilities from zero through one.")
    if price=="credit":
        terms=(econ.preparation,80-econ.preparation,0,5,10)
    elif price=="unit":
        terms=(0,0,20*econ.lots,3,12)
    else:
        terms=_TERMS[price]
    report,signing,acceptance,days,minutes=terms
    cap=econ.tight_cap if world=="tight" else CAP
    if world!="flat":
        guaranteed=signing+report/econ.signing_belief
        buyer_value=guaranteed+econ.acceptance_belief*acceptance
        seller_value=buyer_value-(.25*acceptance if world=="cautious" else 0)
        quote=_shift(quote,(seller_value-80)/econ.seller_scale)
        buyer=_shift(buyer,(80-buyer_value)/econ.buyer_scale)
    # A quote can still exceed an internal purchasing limit. Test the maximum,
    # including contingent awards, even if the expected outlay is affordable.
    if report+signing+acceptance>cap:
        buyer=0.0
    return Schedule(quote,buyer,days,minutes,cap,report,signing,acceptance)
