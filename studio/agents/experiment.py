"""Matched synthetic comparison of publisher acquisition with and without call guidance."""
from collections import Counter
from dataclasses import replace
import random
from statistics import mean

from .. import learning, publishers, sim
from . import coordinator, market

ARMS = ("frozen", "independent", *coordinator.AGENTS, "all", "connected")
WORLDS = {"aligned": ("aligned", "aligned"), "unrelated": ("unrelated", "unrelated"),
          "reversal": ("aligned", "reversed"), "sparse": ("sparse", "sparse")}
METRICS = ("companies", "replies", "quotes_7d", "qualified_quotes", "signed", "accepted")


def _menus(seed, count, model, context, *, recheck=False):
    """Reproducible matched pairs, separate draws and distinct companies for the two choices."""
    rng = random.Random(f"publisher-trials/{seed}")
    for waves in ((1, 2), (3,)) if recheck else ((1, 2),):
        for agent in coordinator.AGENTS:
            for wave in waves:
                phase = f"recheck-{agent}" if wave == 3 else f"pilot-{agent}-{wave}"
                for i in range(count):
                    pool = market.shortlist(seed, phase, i)
                    twin = [replace(p, draws=tuple(rng.random() for _ in p.draws)) for p in pool]
                    yield agent, wave, pool, twin, market.scores(pool, model, context)


def trials(seed, count, model, words, context):
    """Distinct matched companies per arm. Never reveal alternative outcomes of a training company."""
    if not context.simulated:
        raise ValueError("Fictional trials require the bundled synthetic coach.")
    versions = coordinator.versions(context, model)
    histories = {world: {agent: [] for agent in coordinator.AGENTS} for world in ("aligned", "unrelated", "sparse")}
    for match, (agent, wave, pool, twin, rank) in enumerate(
            _menus(seed, count, model, context, recheck=True), 1):
        if wave == 3 and "recheck" not in histories:
            histories["recheck"] = {a: list(rows) for a, rows in histories["aligned"].items()}
        for arm, menu, enabled in (("standard", pool, ()), ("guided", twin, (agent,))):
            p, msg = market.decide(menu, rank, words, enabled)
            number = match * 2 - int(arm == "standard")
            for world in (("recheck",) if wave == 3 else histories):
                conditions = "reversed" if world == "recheck" else world
                outcome = market.outcome(p, msg, conditions)
                histories[world][agent].append(market.observed(number, match, wave, arm, outcome))
    result = {}
    for world, history in histories.items():
        batch = dict(namespace="simulation", paused=[], experiments=[
            dict(agent=a, version=versions[a], rows=history[a]) for a in coordinator.AGENTS])
        result[world] = coordinator.coordinate(context, model, batch)
    return result


def evaluate(seed, count, context, model, words, decisions):
    """One frozen policy per arm. All arms face the same unseen four-company menus and random draws."""
    frozen = learning.policy()
    initial = market.language(frozen, context)
    samples = {world: {a: [] for a in ARMS} for world in WORLDS}
    for slot in range(count):
        pool = market.shortlist(seed, "test", slot)
        rank = market.scores(pool, model, context)
        choices = {"frozen": market.decide(pool, market.scores(pool, frozen, context), initial, ()),
                   "independent": market.decide(pool, rank, words, ()),
                   "all": market.decide(pool, rank, words, coordinator.AGENTS)}
        choices.update({a: market.decide(pool, rank, words, (a,)) for a in coordinator.AGENTS})
        for world, (train, test) in WORLDS.items():
            chosen = market.decide(pool, rank, words, decisions[train][0].enabled)
            for arm, (prospect, message) in {**choices, "connected": chosen}.items():
                samples[world][arm].append(market.outcome(prospect, message, test))
    return {world: {a: publishers.funnel(rows) for a, rows in arms.items()}
            for world, arms in samples.items()}


def one(seed, pairs, slots, context):
    # Fit the existing three learners without any call signal. Freeze them for all challenger trials.
    model = sim.experiment(seed)["policy"]
    words = market.language(model, context)
    decisions = trials(seed, pairs, model, words, context)
    # Only after all choices are frozen, price the pilots in opportunities. Replay the
    # same companies under the independent policy. Counterfactuals never enter trials.
    baseline = pilot_control(seed, pairs, model, words, context)
    holdout = evaluate(seed, slots, context, model, words, decisions)
    budgets = {}
    for world, (pilot, _) in WORLDS.items():
        arms = [agent["results"] for agent in decisions[pilot][1]["agents"].values()]
        observed = sum(a["standard"]["accepted"] + a["guided"]["accepted"] for a in arms)
        budgets[world] = dict(companies=12 * pairs + slots,
                              independent=baseline[pilot] + holdout[world]["independent"]["accepted"],
                              connected=observed + holdout[world]["connected"]["accepted"])
    followup = Counter()
    for i in range(slots):
        pool = market.shortlist(seed, "later-test", i)
        rank = market.scores(pool, model, context)
        for name, enabled in [("independent", ()), ("stale", decisions["aligned"][0].enabled),
                              ("refreshed", decisions["recheck"][0].enabled)]:
            p, msg = market.decide(pool, rank, words, enabled)
            followup[name] += int(market.outcome(p, msg, "reversed")["reason"] == "accepted")
    return dict(seed=seed, tests=holdout, followup=dict(followup), budgets=budgets,
                pilots={w: report["agents"] for w, (_, report) in decisions.items()})


def pilot_control(seed, count, model, words, context):
    """Matched opportunities for the alternative that never spends slots on experiments."""
    totals = dict.fromkeys(("aligned", "unrelated", "sparse"), 0)
    for _, _, pool, twin, rank in _menus(seed, count, model, context):
        for menu in (pool, twin):
            p, msg = market.decide(menu, rank, words, ())
            for conditions in totals:
                totals[conditions] += int(market.outcome(p, msg, conditions)["reason"] == "accepted")
    return totals


def interval(deltas):
    """Paired seed bootstrap. Describes Monte Carlo variation under this simulator only."""
    rng = random.Random(731)
    draws = sorted(mean(rng.choices(deltas, k=len(deltas))) for _ in range(2000))
    return [round(draws[i], 2) for i in (49, 1949)]


def summarize(runs, world):
    results = [r["tests"][world] for r in runs]
    pilot = WORLDS[world][0]
    totals = {arm: {k: sum(r[arm][k] for r in results) for k in METRICS} for arm in ARMS}
    base = totals["independent"]
    for arm, row in totals.items():
        row["rate"] = round(100 * row["accepted"] / row["companies"], 2)
        row["difference_pp"] = round(100 * (row["accepted"] - base["accepted"]) / base["companies"], 2)
    seeds = [100 * (r["connected"]["accepted"] - r["independent"]["accepted"])
             / r["independent"]["companies"] for r in results]
    decisions = {agent: dict(Counter(r["pilots"][pilot][agent]["decision"] for r in runs))
                 for agent in coordinator.AGENTS}
    budget = {k: sum(r["budgets"][world][k] for r in runs) for k in ("companies", "independent", "connected")}
    return dict(funnels=totals, decisions=decisions, seed_interval_pp=interval(seeds), budget=budget,
                wins=sum(d > 0 for d in seeds), ties=seeds.count(0), losses=sum(d < 0 for d in seeds))


def run(first=41, seeds=20, pairs=250, slots=240):
    if any(type(x) is not int for x in (first, seeds, pairs, slots)) or not (
            2 <= seeds <= 100 and 1 <= pairs <= 1000 and 1 <= slots <= 2000):
        raise ValueError("Choose 2–100 seeds, 1–1000 pairs per wave and 1–2000 test slots.")
    standard = learning.policy()
    guidance, report = coordinator.load(standard)
    context = guidance.context
    if not context.simulated or not context.focus:
        raise ValueError("Use the fictional call rehearsal with reviewed blockers.")
    runs = [one(seed, pairs, slots, context) for seed in range(first, first + seeds)]
    later = {key: sum(r["followup"][key] for r in runs) for key in runs[0]["followup"]}
    return dict(namespace="simulation", synthetic=True, first=first, seeds=seeds, pairs=pairs, slots=slots,
                followup=later,
                coach=report, assumptions=market.MARKETS, runs=runs,
                worlds={world: summarize(runs, world) for world in WORLDS})
