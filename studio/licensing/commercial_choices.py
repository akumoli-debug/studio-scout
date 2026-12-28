"""Exploratory second experiment. One proposed example and one fee per willing holder."""
from dataclasses import dataclass, replace
from random import Random
from statistics import NormalDist

from .commercial_market import BASE

SEEDS=(81,82,83)
REPLICATION=(91,92,93)
QUESTION="Would either of two existing examples from the same revision meet this checklist? You can nominate one, or neither."
FEE="If you want to indicate a range, which of these fixed fees would merit review for the same scope? It is fine to skip this."
# The boundaries represent a hypothetical low and standard fee's quote propensity.
# The reference seller scale is 35 units. No individual economics enter the choice.
LOW_CUTOFF=.686
STANDARD_CUTOFF=BASE[1]
NORMAL=NormalDist()


@dataclass(frozen=True)
class Assumptions:
    label: str
    available: float
    shared: float
    disclosure: float
    correlation: float


CASES=(
    Assumptions("Same blocker, uninformative fees",.50,1,.60,0),
    Assumptions("Partial flexibility",.50,.50,.60,.60),
    Assumptions("High flexibility",.80,.20,.80,.90),
)


def quantile(x):
    return NORMAL.inv_cdf(min(1-1e-15,max(1e-15,x)))


def simulate_indication(c,rng,case):
    """Generate a noisy voluntary indication before a quote is simulated.

    The independent rank determines the visible band. The latent quote draw in
    all paired arms shares part of that rank but stays marginally uniform.
    The selector sees only the band, never the rank, quote draw or buyer outcome.
    """
    rank=rng.random()
    band="low" if rank<LOW_CUTOFF else "fixed" if rank<STANDARD_CUTOFF else "high"
    s=c.situation
    rho=case.correlation
    if rho:
        shock=rho*quantile(rank)+(1-rho**2)**.5*quantile(s.draws[10])
        s=replace(s,draws=(*s.draws[:10],NORMAL.cdf(shock),*s.draws[11:]))
    return replace(c,situation=s,indication=band if rng.random()<case.disclosure else None)


def replay(data,case):
    """Fresh follow-up waves only. The underlying signals stay paired across scenarios."""
    batches=[]
    for seed,sample in data:
        for index,batch in enumerate(sample):
            rng=Random(f"fee-indication/{seed}/{index}")
            calls=tuple(simulate_indication(c,rng,case) for c in batch.calls)
            batches.append(replace(batch,calls=calls))
    return batches
