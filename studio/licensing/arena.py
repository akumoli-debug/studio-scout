"""Controlled synthetic experiment. No contacts, actual histories or real labels enter training."""
from collections import Counter
from dataclasses import dataclass
from random import Random
from statistics import mean
from .agents import POINTS

# Each function of the policy has a separate challenger and feedback stream.
ARMS = {
    "Discovery": ("Balanced", "Production tooling", "Favor studios with documented in-house tooling and maintenance."),
    "Targeting": ("Balanced", "Stable commercial team", "Give more weight to staffing and commercial track record."),
    "Evidence": ("All cues", "Linked records", "Favor QA process and replay evidence over standalone components."),
    "Approach": ("Inventory", "One resolved issue", "Test a narrow count of linked records before a wider inventory."),
    "Call coach": ("General scope", "Address the blocker", "Rehearse a specific response to a buyer or supplier concern."),
}
WORLDS = {
    "Aligned": "Workflow history and a focused question predict usable production records.",
    "Neutral": "All cues and conversation choices are uninformative. Common draws should give identical outcomes.",
    "Quote trap": "A tightly scoped question generates more offers but often uncovers unusable deliveries.",
    "File demand": "The buyer values existing code and art packages. An extensive production history adds little.",
}
DELAY = 2
BATCH = 32
CYCLES = 64
SUPPORT = 32
REPEATS = 40


@dataclass(frozen=True)
class Profile:
    """Only anonymous modeled covariates. No identities, links, outcomes or free text."""
    points: int
    files: int
    tools: int
    team: int
    process: int

    @classmethod
    def make(cls, flags, band):
        return cls(sum(POINTS[x] for x in flags) + 25 * band,
                   sum(x in flags for x in ("code","art","trace")),
                   int("technology" in flags) + int("history" in flags),
                   int(band) + int("sales" in flags),
                   int("workflow" in flags) + int("trace" in flags))


def profiles(cards):
    """Hold current eligibility constant in every simulated arm. Ties use the same label order."""
    if len(cards) != 30 or any(c["namespace"] != "public_research" for c in cards):
        raise ValueError("Expected the frozen public study.")
    return tuple(Profile.make(c["flags"], c["team"] == "band")
                 for c in sorted(cards, key=lambda c:c["studio"].casefold()) if c["rank"] is not None)


def invented(rng):
    flags = ["release"]
    for key, rate in (("sales",.5), ("technology",.4), ("history",.6), ("code",.35),
                      ("art",.4), ("trace",.15), ("workflow",.35)):
        if rng.random() < rate:
            flags.append(key)
    return Profile.make(flags, rng.random() < .5)


def prioritize(p, actions):
    if "Legacy" in actions or "Old order" in actions:
        return p.files * 12
    return (p.points + 20*p.tools*("Discovery" in actions) + 20*p.team*("Targeting" in actions)
            + 25*p.process*("Evidence" in actions))


def outcome(p, actions, draws, world):
    """Single synthetic trajectory. Safety veto, technical check and reviews cannot be optimized."""
    gate, pending, scope, price, human_terms, contract, qa, human_final, again = draws
    if gate < .09:
        return "blocked"
    if pending < .13:
        return "unknown"
    focused = "Approach" in actions
    coached = "Call coach" in actions
    quote_first = "Legacy" in actions or "Quote first" in actions
    workflow = (.09*p.process + .045*p.tools + .07*p.team)
    if world == "Neutral":
        fit, offer, usable = .5, .6, .6
    elif world == "File demand":
        fit = .28 + .16*p.files + .08*quote_first - .09*focused
        offer = .52 + .1*quote_first - .06*coached
        usable = .34 + .16*p.files
    elif world in ("Aligned", "Quote trap"):
        fit = .22 + workflow + .08*focused - .06*quote_first
        offer = .53 + .10*coached
        usable = .28 + workflow + .06*focused + .04*coached
        if world == "Quote trap":
            offer = .52 + .24*focused + .17*coached
            usable = .60 + .06*p.files - .40*focused - .12*coached
    else:
        raise ValueError("Unknown scenario.")
    if scope >= fit:
        return "failed_scope"
    if price >= offer:
        return "scoped"
    if human_terms >= .87 or contract >= .78:
        return "quoted"
    if qa >= usable or human_final >= .93:
        return "signed"
    return "repeat" if again < .46 else "accepted"


def reward(result):
    if result in ("blocked","unknown"):
        return None
    return int(result in ("accepted","repeat"))


def learn(seed, world, agent, cycles=CYCLES):
    """One decision at a time. Delayed paired feedback, followed by fresh confirmation.

    Training is counterfactual: both versions can be run on the same invented situation.
    Only changed decisions count as evidence for an agent. Ties revert to fixed.
    """
    rng = Random(f"licensing/train/{seed}/{agent}")
    variant = frozenset({agent})
    counts = [Counter(), Counter()]
    history, waiting = [], []
    active = False
    online = Counter(trials=0, variant=0, accepted=0, baseline=0)
    for cycle in range(cycles + DELAY):
        if cycle >= DELAY:
            phase, result = waiting.pop(0)
            counts[phase].update(result)
            # Provisional switches affect the next fictional batch only. We can still
            # run the unchosen arm as a shadow counterfactual in this environment.
            active = all(s["observed"] >= SUPPORT and s["wins"] > s["losses"]
                         for s in counts[:phase+1])
            history.append(dict(cycle=cycle+1, phase=phase+1, active=active, **counts[phase]))
        if cycle >= cycles:
            continue
        batch = Counter(assigned=BATCH, identical=0, unknown=0, observed=0, wins=0, losses=0)
        for _ in range(BATCH):
            # A new two-company margin for ranking challenges. Other arms see the same supplier.
            pool = (invented(rng), invented(rng))
            baseline = max(pool,key=lambda p:p.points)
            alternate = max(pool,key=lambda p:prioritize(p,variant))
            draws = [rng.random() for _ in range(9)]
            base = reward(outcome(baseline, (), draws, world))
            guided = reward(outcome(alternate, variant, draws, world))
            online["trials"] += 1
            online["variant"] += int(active)
            online["accepted"] += int((guided if active else base) == 1)
            online["baseline"] += int(base == 1)
            if alternate == baseline and agent in ("Discovery","Targeting","Evidence"):
                batch["identical"] += 1
                continue
            if base is None or guided is None:
                batch["unknown"] += 1
                continue
            batch["observed"] += 1
            batch["wins"] += int(guided > base)
            batch["losses"] += int(guided < base)
        waiting.append((int(cycle >= cycles//2),batch))
    supported = all(s["observed"] >= SUPPORT for s in counts)
    choose = supported and all(s["wins"] > s["losses"] for s in counts)
    return dict(choice=ARMS[agent][int(choose)], changed=choose, supported=supported,
                online=dict(online), history=history)


def train(seed, world, cycles=CYCLES):
    if world not in WORLDS or type(cycles) is not int or not 2 <= cycles <= 128:
        raise ValueError("Use a defined scenario and 2–128 cycles.")
    book = {agent:learn(seed,world,agent,cycles) for agent in ARMS}
    return frozenset(k for k, v in book.items() if v["changed"]), book


def evaluate(pool, actions, trials, world):
    picks = sorted(pool, key=lambda p:prioritize(p, actions), reverse=True)[:10]
    if len(picks) != 10:
        raise ValueError("Require ten eligible profiles.")
    events = Counter(outcome(picks[i%10], actions, draws, world) for i,draws in enumerate(trials))
    repeat = events["repeat"]
    accepted = repeat + events["accepted"]
    signed = accepted + events["signed"]
    quoted = signed + events["quoted"]
    scoped = quoted + events["scoped"]
    # Illustrative effort and cost of all attempts, including unsuccessful ones.
    minutes = 15*len(trials) + 30*scoped + 30*quoted + 90*signed
    return dict(slots=len(trials), blocked=events["blocked"], unknown=events["unknown"],
                scoped=scoped, quoted=quoted, signed=signed, accepted=accepted, repeat=repeat,
                minutes=minutes, cost=minutes + 300*signed + 50*accepted)


def summarize(totals):
    n = totals["accepted"]
    return dict(totals, hours=round(totals["minutes"]/60,2),
                cost_per_accepted=round(totals["cost"]/n,2) if n else None,
                accepted_per_hour=round(n*60/totals["minutes"],4))


def run(pool, first=41, seeds=20, cycles=CYCLES):
    if type(seeds) is not int or not 2 <= seeds <= 100 or any(type(p) != Profile for p in pool):
        raise ValueError("Use 2–100 seeds and anonymous profiles only.")
    counts = {k:Counter() for k in ARMS}
    labels = ("legacy","fixed","learned","refreshed")
    totals = {w:{k:Counter() for k in labels} for w in WORLDS}
    diagnostics = {w:Counter() for w in WORLDS}
    audit = []
    for seed in range(first,first+seeds):
        frozen, book = train(seed,"Aligned",cycles)
        for agent,record in book.items():
            counts[agent][record["choice"]] += 1
        rng = Random(f"licensing/eval/{seed}")
        trials = [[rng.random() for _ in range(9)] for _ in range(REPEATS*10)]
        log = dict(seed=seed, worlds={})
        for world in WORLDS:
            fresh, training = (frozen,book) if world == "Aligned" else train(seed,world,cycles)
            results = {}
            for name,actions in zip(labels, (("Legacy",), (), frozen, fresh)):
                result = evaluate(pool, actions, trials, world)
                totals[world][name].update(result)
                results[name] = result
            # Isolate ranking versus the first question. Leave-one-out results are
            # conditional on the other selected actions, so they need not add up.
            probes = {"old_order_fixed_question": ("Old order",),
                      "new_order_legacy_question": ("Quote first",),
                      **{"without_"+k: frozen-{k} for k in ARMS}}
            ablation = {k:evaluate(pool,v,trials,world)["accepted"] for k,v in probes.items()}
            diagnostics[world].update(ablation)
            log["worlds"][world] = dict(training=training, evaluation=results, ablation=ablation)
        audit.append(log)
    scenarios = []
    for world,description in WORLDS.items():
        results = [record["worlds"][world]["evaluation"] for record in audit]
        delta = [r["learned"]["accepted"]-r["fixed"]["accepted"] for r in results]
        scenarios.append(dict(name=world, description=description,
                              policies={k:summarize(v) for k,v in totals[world].items()},
                              ablation=dict(diagnostics[world]),
                              wins=sum(x>0 for x in delta), ties=delta.count(0), losses=sum(x<0 for x in delta),
                              mean_gain_per_100=round(mean(delta)/REPEATS*10,3)))
    agents = [dict(name=k,baseline=v[0],description=v[2],choices={a:counts[k][a] for a in v[:2]})
              for k,v in ARMS.items()]
    return (dict(namespace="simulation", synthetic=True, seeds=seeds, first=first, cycles=cycles,
                 delay=DELAY, pairs_per_agent_per_seed=BATCH*cycles, support_per_phase=SUPPORT,
                 world_profiles=len(pool), worlds=scenarios, agents=agents,
                 automatic_activation=False, sending_enabled=False), audit)
