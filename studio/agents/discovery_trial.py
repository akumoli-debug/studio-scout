"""Fictional search allocation with delayed outcomes. No public companies or labels enter this file."""
from collections import Counter
from math import log, sqrt
from random import Random

from .arena import DELAY
from .willingness import CHANNELS

ALTERNATIVES = tuple(sorted(k for k in CHANNELS if k != "direct"))
ROUTES = ("direct", *ALTERNATIVES)
WORLDS = ("aligned", "neutral", "quote_trap", "direct_advantage")
CYCLES = 32
BATCH = 96
PILOT_CYCLES = 4
PILOT_BATCH = 24
PILOT_SLOTS = PILOT_CYCLES * PILOT_BATCH
MIN_OBSERVED = 3  # Simulation exploration floor only. No live policy is promoted here.


def observe(draws, channel, special, world):
    """A listing has already passed research screening. External gates cannot be changed by a policy."""
    if channel not in CHANNELS or special not in ALTERNATIVES or world not in WORLDS:
        raise ValueError("Unknown fictional route or market.")
    hold, veto, unresolved, reply, quote, terms, sign, pending, quality = draws
    if hold < .07 or veto < .08:
        return "held"
    if unresolved < .10:
        return "unknown"
    if reply >= .58:
        return "no_reply"
    p_quote, p_delivery = .48, .58
    if world == "aligned" and channel == special:
        p_quote, p_delivery = .68, .80
    elif world == "quote_trap" and channel == special:
        p_quote, p_delivery = .76, .16
    elif world == "direct_advantage" and channel != "direct":
        p_quote, p_delivery = .37, .38
    if quote >= p_quote:
        return "declined"
    if terms >= .84 or sign >= .75:
        return "quoted"
    if pending < .06:
        return "pending"
    return "accepted" if quality < p_delivery else "failed"


def reward(reason):
    if reason in ("held", "unknown", "pending", "no_reply"):
        return None
    if reason not in ("accepted", "declined", "quoted", "failed"):
        raise ValueError("Unknown outcome.")
    return int(reason == "accepted")


def _comparison(counts, returns):
    """Abstention keeps the control in the held-out simulation, without declaring a win."""
    missing = [arm for arm in ROUTES if counts[arm] < MIN_OBSERVED]
    decision, selected = "insufficient_evidence", "direct"
    if not missing:
        # Exclude exploration bonuses and priors from the final comparison.
        rates = {arm: returns[arm]/counts[arm] for arm in ROUTES}
        best = max(rates.values())
        winners = [arm for arm in ROUTES if rates[arm] == best]
        if len(winners) > 1:
            decision = "tie"
        elif winners[0] == "direct":
            decision = "retain_direct"
        else:
            decision, selected = "propose", winners[0]
    return dict(choice=selected, decision=decision, under_supported=missing)


def train(seed, special, world, *, cycles=CYCLES, size=BATCH):
    """Balance early assignments, then explore with delayed upper confidence bounds."""
    if type(cycles) is not int or cycles < 1 or type(size) is not int or size < 2 or size % 2:
        raise ValueError("Use positive cycles with an even number of slots.")
    rng = Random(f"discovery/train/{seed}/{special}/{world}")
    # Neither the hidden market nor the winning channel enters assignment randomization.
    assignment = Random(f"discovery/assignment/{seed}")
    counts, returns, assigned = Counter(), Counter(), Counter()
    waiting, block = [], []

    def explore():
        total = sum(counts.values())
        def score(arm):
            n = counts[arm]
            bonus = sqrt(.5 * log(2+total) / (n+1))
            return (returns[arm]+1)/(n+5) + bonus
        scores = {k:score(k) for k in ROUTES}
        best = max(scores.values())
        return assignment.choice([k for k in ROUTES if scores[k] == best])

    def balanced():
        if not block:
            block.extend(ALTERNATIVES)
            assignment.shuffle(block)
        return block.pop()

    for cycle in range(cycles + DELAY):
        if cycle >= DELAY:
            for arm, outcome in waiting.pop(0):
                if outcome is not None:
                    counts[arm] += 1
                    returns[arm] += outcome
        if cycle < cycles:
            batch = []
            # Half the slots always use direct. The other half rotates in shuffled
            # blocks until the pilot budget and every arm's mature floor are met.
            warming_up = cycle * size < PILOT_SLOTS or any(counts[k] < MIN_OBSERVED for k in ROUTES)
            arm = None if warming_up else explore()
            for i in range(size):
                selected = (arm or balanced()) if i % 2 else "direct"
                assigned[selected] += 1
                result = observe([rng.random() for _ in range(9)], selected, special, world)
                batch.append((selected, reward(result)))
            waiting.append(batch)
    return dict(**_comparison(counts, returns), assigned=dict(assigned),
                observed=dict(counts), accepted=dict(returns))


def funnel(events):
    signed = events["accepted"] + events["failed"] + events["pending"]
    quoted = signed + events["quoted"]
    return dict(slots=sum(events.values()), held=events["held"], replied=quoted+events["declined"],
                quoted=quoted, signed=signed, accepted=events["accepted"],
                unobserved=sum(n for reason,n in events.items() if reward(reason) is None))


def test(seed, special, world, frozen, recent, pilot, slots):
    # Shared uniform draws give the same gates across policies. No test rewards go to training.
    rng = Random(f"discovery/test/{seed}/{special}")
    policies = {**{k:k for k in ROUTES}, "learned":frozen, "refreshed":recent, "pilot":pilot}
    totals = {name:Counter() for name in policies}
    for i in range(slots):
        draws = [rng.random() for _ in range(9)]
        ordinary = observe(draws, "direct", special, world)
        for name, route in policies.items():
            event = observe(draws, route, special, world) if i % 2 else ordinary
            totals[name][event] += 1
    return {k:funnel(v) for k,v in totals.items()}


def run(first=41, seeds=20, slots=480):
    if not (2 <= seeds <= 100 and 20 <= slots <= 5000 and slots % 2 == 0):
        raise ValueError("Choose 2–100 seeds and 20–5000 even evaluation slots per run.")
    runs, totals = [], {}
    for seed in range(first, first+seeds):
        # Every candidate gets exactly one turn being informative. No preferred channel baked in.
        for special in ALTERNATIVES:
            prior = train(seed, special, "aligned")
            pilot = train(seed, special, "aligned", cycles=PILOT_CYCLES, size=PILOT_BATCH)
            entry = dict(seed=seed, special=special, training=prior, pilot=pilot, tests={})
            for world in WORLDS:
                recent = prior if world == "aligned" else train(seed, special, world)
                cells = test(seed, special, world, prior["choice"], recent["choice"], pilot["choice"], slots)
                entry["tests"][world] = dict(recent=recent["choice"], decision=recent["decision"], results=cells)
                summary = totals.setdefault(world,{})
                for name, cell in cells.items():
                    summary.setdefault(name,Counter()).update(cell)
            runs.append(entry)
    return dict(namespace="simulation", synthetic=True, first=first, seeds=seeds, slots=slots,
                cycles=CYCLES, batch=BATCH, pilot_slots=PILOT_SLOTS, delay=DELAY,
                alternatives=list(ALTERNATIVES), min_observed=MIN_OBSERVED,
                decisions={k:dict(Counter(r[k]["decision"] for r in runs)) for k in ("pilot","training")},
                totals=totals, runs=runs)
