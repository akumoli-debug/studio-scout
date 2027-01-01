"""Offline replay of commercial choices, with fixed gates and paired studio batches.

Only the two fictional remarks are available to a selector. The simulator owns
the economics, true objections, permissions, chances and outcomes. The same
anonymous profile frame is reused on independent draws, so this cannot test
generalization to new studios or the quality of free-form prose.
"""
from itertools import product
from math import sqrt
from random import Random
from statistics import stdev

from ..licensing import commercial_calls as calls, commercial_market as market
from ..licensing import commercial_trial as trial, holder_trial as holder


TRAIN_SEED = 5041
TEST_SEED = 5042
TRAIN_RUNS = 2000
HORIZON = 365


def contexts():
    return list(product(calls.STUDIO, calls.BUYER))


def menu():
    return {axis: {key: item["label"] for key, item in options.items()}
            for axis, options in calls.describe().items()}


def situation(studio_key, buyer_key):
    """No dialogue coaching suggestions, hidden draws or studio identifiers."""
    return {"studio": calls.STUDIO[studio_key][1], "buyer": calls.BUYER[buyer_key][1]}


def training():
    """One independently randomized assignment per encounter, no counterfactual labels.

    Count a question only after fit and authority. An offer and price are
    observed only if scope was reached. Never count a stage's success as a
    delivery, and never select on a future outcome at that stage.
    """
    _, cards, pool, methods = holder.frame()
    # Two studios can share identical anonymous features. Count the original
    # profile instances, not the number of distinct feature combinations.
    profiles = {id(profile) for profile in pool}
    seen = set()
    rng = Random(f"peer-assignment/{TRAIN_SEED}")
    counts = {axis: {topic: {key: dict(n=0, accepted=0) for key in options}
                     for topic in calls.contexts(axis)}
              for axis, options in zip(calls.AXES, calls.OPTIONS, strict=True)}
    contacted = called = questions = scoped = accepted = 0
    for rep in range(TRAIN_RUNS):
        batch = market.prepare(pool, methods, TRAIN_SEED, rep)
        contacted += batch.contacted
        called += len(batch.calls)
        for call in batch.calls:
            arm = rng.choice(calls.ARMS)
            path = market.decide(call, arm, market.WORLDS["base"]).path
            if not call.verified or path.reason in ("manual_outreach_hold", "fit_unverified"):
                continue
            seen.add(id(call.situation.profile))
            hit = int(path.accepted(HORIZON))
            reached = len(path.days) >= 2 and path.days[1] <= HORIZON
            questions += 1
            scoped += reached
            accepted += hit
            for axis, option in zip(calls.AXES, arm, strict=True):
                if axis != "question" and not reached:
                    continue
                topic = call.need if axis == "price" else call.obstacle
                cell = counts[axis][topic][option]
                cell["n"] += 1
                cell["accepted"] += hit
    if len(profiles) != len(pool) or seen != profiles:
        raise ValueError("The training wave did not cover every eligible studio.")
    return dict(**trial.GUARDS, seed=TRAIN_SEED, runs=TRAIN_RUNS, horizon_days=HORIZON,
                studios=len(cards), eligible=len(pool), studios_seen=len(seen),
                contacted=contacted, called=called, questions=questions, scoped=scoped,
                accepted=accepted, counts=counts,
                sample="Randomized simulation on the same studio profiles as evaluation, with independent draws.",
                denominator="Questions after fit and authority. Offers and prices after scope. One arm per call.")


def best_observed(memory, studio_key, buyer_key):
    """Select the historical winner for each stage. Never read an evaluation outcome."""
    if (memory.get("namespace") != "simulation" or memory.get("synthetic") is not True
            or memory.get("seed") != TRAIN_SEED or memory.get("horizon_days") != HORIZON):
        raise ValueError("Use the synthetic peer training wave only.")
    selections = {}
    for axis, options in menu().items():
        topic = buyer_key if axis == "price" else studio_key
        rows = memory["counts"][axis][topic]
        scores = {}
        for key in options:
            n, hits = rows[key]["n"], rows[key]["accepted"]
            if type(n) is not int or type(hits) is not int or not 0 <= hits <= n:
                raise ValueError("Invalid simulated delivery counts.")
            if n:
                scores[key] = (hits / n, n)
        if not scores:
            raise ValueError("Missing synthetic observations for a decision.")
        selections[axis] = max(scores, key=scores.get)
    return selections


def lessons(memory, studio_key, buyer_key):
    """Render registered option labels and integer aggregates only."""
    parts = []
    labels = menu()
    for axis, key in best_observed(memory, studio_key, buyer_key).items():
        topic = buyer_key if axis == "price" else studio_key
        row = memory["counts"][axis][topic][key]
        parts.append(f"{axis} {labels[axis][key]} ({row['accepted']}/{row['n']})")
    return ("Simulated 365-day deliveries per trial at each stage. Highest observed rates, "
            "with other choices randomized. " + ", ".join(parts) + ". Treat as uncertain.")


def _freeze(policies):
    # This is the frozen adaptive policy from commercial_lab/run/results.json.
    # A regression test checks equality without loading holdout outcomes here.
    cells = contexts()
    fixed = {"adaptive": {(s, b): (s, s, "fixed") for s, b in cells},
             "control": dict.fromkeys(cells, calls.CONTROL)}
    for name, policy in policies.items():
        if type(name) is not str or not name.strip() or name in fixed:
            raise ValueError("Choose a distinct policy name.")
        if not isinstance(policy, dict) or set(policy) != set(cells):
            raise ValueError("Supply one frozen choice for each pair of fictional remarks.")
        fixed[name] = {}
        for cell in cells:
            arm = policy[cell]
            if (type(arm) not in (tuple, list) or not all(type(k) is str for k in arm)
                    or tuple(arm) not in calls.ARMS):
                raise ValueError("Use a registered question, offer and price.")
            fixed[name][cell] = tuple(arm)
    return fixed


def _paired_rate(wins, reference, contacts):
    """Paired ratio of totals. The independent sampling unit is a 30-studio batch."""
    total = sum(contacts)
    if not total:
        return None, None
    differences = [a-b for a, b in zip(wins, reference, strict=True)]
    rate = sum(differences) / total
    n = len(differences)
    if n < 30:
        return 100 * rate, None
    # Delta method for a shared random denominator. Keep within-batch covariance.
    residuals = [d - rate*c for d, c in zip(differences, contacts, strict=True)]
    radius = 1.96 * stdev(residuals) * sqrt(n) / total
    return 100 * rate, [100 * (rate-radius), 100 * (rate+radius)]


def evaluate(policies, runs=1000):
    """Freeze all selectors before drawing a fresh, common evaluation wave."""
    if type(runs) is not int or runs < 2:
        raise ValueError("Use at least two simulated batches.")
    plans = _freeze(policies)
    _, cards, pool, methods = holder.frame()
    batches = [market.prepare(pool, methods, TEST_SEED, i) for i in range(runs)]
    contacts = [b.contacted for b in batches]
    worlds, memory_effect = {}, {}
    for key in ("base", "flat", "scrambled"):
        rows = worlds[key] = {}
        reference = None
        series = {}
        for name, plan in plans.items():
            stats, wins = trial.evaluate(batches, market.WORLDS[key],
                                         lambda s, b: plan[s, b], reference)
            series[name] = wins
            if name == "adaptive":
                reference = wins
            delta, interval = _paired_rate(wins, reference, contacts)
            row = {k: stats[k] for k in (*trial.STAGES, "contacted", "verified",
                   "empty", "empty_rate", "per100_contacted", "operator_hours_per_batch",
                   "operator_hours_per_acceptance", "units_per_acceptance")}
            rows[name] = dict(**row, paired_delta_per100=delta, paired_mc95_per100=interval,
                              paired_empty_delta=stats["paired_delta"],
                              paired_empty_mc95=stats["paired_mc95"],
                              hours_if_one_extra_minute_per_call=(
                                  (stats["minutes"] + stats["called"]) / (60 * stats["accepted"])
                                  if stats["accepted"] else None))
        if "cold" in series and "memory" in series:
            diff, bounds = _paired_rate(series["memory"], series["cold"], contacts)
            memory_effect[key] = dict(paired_delta_per100=diff, paired_mc95_per100=bounds)
    return dict(**trial.GUARDS, runs=runs, seed=TEST_SEED, horizon_days=HORIZON,
                studios=len(cards), eligible=len(pool), held=len(cards)-len(pool),
                baseline="adaptive", worlds=worlds, memory_vs_cold=memory_effect,
                comparison="Policy minus saved adaptive rules. Paired 95% intervals measure simulation noise only.",
                limits="New draws on the same studio profiles. Only the selected menu choices affect outcomes. "
                       "Operator hours exclude model runtime and any additional review of its advice.")
