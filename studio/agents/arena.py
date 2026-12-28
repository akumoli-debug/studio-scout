"""Four-stage offline RL environment with delayed, reviewed acquisition rewards."""
from collections import Counter
from functools import lru_cache
from math import log, sqrt
from random import Random

from . import choices, evidence, signals
from .. import ledger

TOPICS = tuple(signals.CATALOG)
AGENTS = tuple(choices.ACTIONS)
# Assumptions, not learned facts. Positive values make specific cues more informative.
LINK = dict(zip(TOPICS, (.90, .65, .10, -.30, .80, -.20, .25, .55)))
BUYER = dict(zip(TOPICS, ("specific", "specific", "base", "inventory", "inventory", "base", "specific", "inventory")))
PRACTICE = dict(zip(TOPICS, ("show", "show", "ask", "ask", "show", "ask", "ask", "ask")))
WORLDS = ("mixed", "unrelated", "reversed", "sparse")
BATCH, DELAY = 128, 2  # Two logical 30-day intervals before the day-60 outcome arrives.


@lru_cache(maxsize=None)
def support(topic, family, level, alias):
    """Replay generated, independently attributed descriptions from the same vocabulary as the scanner."""
    names = list(signals.CATALOG[topic])
    values = signals.CATALOG[topic][family].split("|")
    other = signals.CATALOG[topic][names[(names.index(family)+1) % len(names)]].split("|")
    a = values[alias % len(values)]
    b = values[(alias+1) % len(values)]
    if level == 0:
        a = b = "harbor scene"
    elif level == 1:
        b = "harbor scene"
    elif level == 2:
        b = other[alias % len(other)]
    pair = {"left": {"text": "Docking ferry " + a}, "right": {"text": "Docking ferry " + b}}
    exact = bool(ledger.terms(a) & ledger.terms(b) & evidence.WORDS[topic])
    return signals.pair_fit(pair, topic), float(exact)


def example(rng, topic):
    family = rng.choice(tuple(signals.CATALOG[topic]))
    levels = list(range(4))
    rng.shuffle(levels)
    options = []
    for quality in levels:
        wide, narrow = support(topic, family, quality, rng.randrange(8))
        # The outcome depends on hidden relevance, not on the policy name or detector output.
        options.append((rng.uniform(.15, .95), wide, narrow, quality / 3))
    return options


class Environment:
    """One invitation opportunity. No contact, permission or purchasing action is in the action space."""
    def __init__(self, seed, world="mixed"):
        if world not in WORLDS:
            raise ValueError("Unknown synthetic market")
        self.rng, self.world = Random(seed), world

    def reset(self):
        self.i = 0
        self.topic = self.rng.choice(TOPICS)
        self.menus = [example(self.rng, self.topic) for _ in range(2)]
        self.draws = tuple(self.rng.random() for _ in range(10))
        self.decisions = {}
        return self.topic, AGENTS[0]

    def step(self, action):
        if self.i >= len(AGENTS):
            raise ValueError("Reset before starting another opportunity.")
        agent = AGENTS[self.i]
        if action not in choices.ACTIONS[agent]:
            raise ValueError("Action outside the agent's choices.")
        self.decisions[agent] = action
        self.i += 1
        if self.i < len(AGENTS):
            return (self.topic, AGENTS[self.i]), None, False, {}
        result = self.outcome(self.decisions)
        return None, result["reward"], True, result

    def outcome(self, actions, *, narrow=0.):
        """Common draws across evaluation policies. No alternative reward goes back to training."""
        choices.validate(actions)
        selected = []
        for agent, menu in zip(AGENTS, self.menus):
            if narrow and agent == "evidence":
                idx = max(range(4), key=lambda i: (1-narrow)*menu[i][0] + narrow*menu[i][2])
            else:
                idx = choices.select([(v[0], v[1]) for v in menu], actions[agent])
            selected.append(menu[idx])
        target, pair = selected
        gate, email, unknown, export, relevant, quote, sign, legal, technical, final = self.draws
        # Fixed eligibility and human decisions. These draws are not model actions.
        def observed(reason, q=False, s=False):
            reward = None if reason in ("held", "email_veto", "unresolved", "pending_review") else int(reason=="accepted")
            return dict(reason=reason, quoted=q, signed=s, accepted=reason=="accepted", reward=reward)
        if gate < .07:
            return observed("held")
        if email < .08:
            return observed("email_veto")
        if unknown < (.40 if self.world=="sparse" else .05):
            return observed("unresolved")
        scale = {"mixed":1, "sparse":1, "reversed":-1, "unrelated":0}[self.world]
        link = scale * LINK[self.topic]
        ready = export < .50 + .30*(target[0]-.5) + .60*link*(target[3]-.5)
        detail = relevant < .50 + .26*(pair[0]-.5) + .70*link*(pair[3]-.5)
        ask_fit = int(actions["approach"] == BUYER[self.topic]) - 1/3
        show_fit = int(actions["coach"] == PRACTICE[self.topic]) - .5
        p_quote = (.20 + .13*target[0] + .13*pair[0] + .20*detail + .08*ready
                   + scale*(.18*ask_fit + .12*show_fit))
        if quote >= p_quote:
            return observed("declined")
        if legal >= .9 or sign >= .73:
            return observed("terms_blocked", True)
        if final < .05:
            return observed("pending_review", True, True)
        accepted = technical < (.92 if ready else .12)
        return observed("accepted" if accepted else "delivery_failed", True, True)


class Learner:
    """Independent contextual action values, learned from the shared, delayed episode return."""
    def __init__(self):
        self.counts, self.returns = Counter(), Counter()

    def credit(self, topic, agent, action, reward):
        if reward is None:
            return
        if (topic not in TOPICS or agent not in choices.ACTIONS or action not in choices.ACTIONS[agent]
                or type(reward) is not int or reward not in (0, 1)):
            raise ValueError("Need a known choice and an observed binary terminal result.")
        k = (topic, agent, action)
        self.counts[k] += 1
        self.returns[k] += reward

    def update(self, topic, actions, reward):
        for agent, action in choices.validate(actions).items():
            self.credit(topic, agent, action, reward)

    def policy(self, topic, explore=False):
        result = {}
        for agent, actions in choices.ACTIONS.items():
            total = sum(self.counts[topic, agent, a] for a in actions)
            def score(action):
                k = (topic, agent, action)
                n = self.counts[k]
                value = (self.returns[k] + 1) / (n + 5)
                bonus = sqrt(.65 * log(total + 2) / (n + 1)) if explore else 0.
                return value + bonus
            result[agent] = max(actions, key=score)
        return result

    def freeze(self):
        return {t:self.policy(t) for t in TOPICS}


def train(seed, cycles, world="mixed", learner=None):
    env = Environment(f"train/{seed}/{world}", world)
    learner = learner or Learner()
    waiting, history = [], []
    for cycle in range(cycles):
        if len(waiting) == DELAY:
            for record in waiting.pop(0):
                learner.update(*record)
        incoming = []
        for _ in range(BATCH):
            topic, _ = env.reset()
            actions = learner.policy(topic, explore=True)
            for name in AGENTS:
                _, reward, done, info = env.step(actions[name])
            incoming.append((topic, actions, reward))
        waiting.append(incoming)
        history.append(dict(cycle=cycle+1, mature=sum(learner.counts.values())//len(AGENTS),
                            unobserved=sum(r is None for _,_,r in incoming),
                            accepted=sum(r==1 for _,_,r in incoming)))
    # Stop enrolling and wait for all day-60 outcomes before freezing.
    for batch in waiting:
        for record in batch:
            learner.update(*record)
    return learner, history


def evaluate(seed, slots, learned, world, *, phase="test", refreshed=None):
    env = Environment(f"{phase}/{seed}", world)
    totals = {}
    for _ in range(slots):
        topic, _ = env.reset()
        trained = learned[topic]
        fixed = dict(targeting="medium", evidence="medium", approach="specific", coach="ask")
        policies = {"standard":choices.baseline(), "narrow":fixed, "matched_narrow":fixed,
                    "wide":fixed, "learned":trained}
        for level in choices.LEVELS:
            for agent in AGENTS[:2]:
                policies[agent+"_"+level] = {**fixed,agent:level}
        for agent in AGENTS:
            policies["without_" + agent] = {**trained, agent:choices.baseline()[agent]}
        if refreshed:
            policies["refreshed"] = refreshed[topic]
        for name, actions in policies.items():
            obs = env.outcome(actions, narrow={"narrow":.35,"matched_narrow":.45}.get(name, 0.))
            row = totals.setdefault(name, Counter())
            row["slots"] += 1
            row["quoted"] += obs["quoted"]
            row["signed"] += obs["signed"]
            row["accepted"] += obs["accepted"]
            row["unknown"] += obs["reward"] is None
            row[obs["reason"] + "_events"] += 1
    return {k:dict(v) for k,v in totals.items()}


def run(first=41, seeds=20, cycles=64, slots=480):
    if not (2<=seeds<=100 and 2<=cycles<=500 and 20<=slots<=5000):
        raise ValueError("Use 2–100 seeds, 2–500 cycles and 20–5000 test slots.")
    runs = []
    for seed in range(first, first+seeds):
        learner, history = train(seed, cycles)
        policy = learner.freeze()
        tests = {w:evaluate(seed, slots, policy, w) for w in WORLDS}
        # Relearn from a separate, recent cohort instead of fitting against the reversal test.
        recent, _ = train(seed, cycles, "reversed")
        later = evaluate(seed, slots, policy, "reversed", phase="later", refreshed=recent.freeze())
        runs.append(dict(seed=seed, history=history, policy=policy,
                         observed=sum(learner.counts.values())//len(AGENTS), tests=tests, later=later))
    def summary(results):
        totals = {}
        for name in results[0]:
            keys = set().union(*(row[name] for row in results))
            totals[name] = {k:sum(row[name].get(k,0) for row in results) for k in sorted(keys)}
        delta = [row["learned"]["accepted"]-row["standard"]["accepted"] for row in results]
        return dict(totals=totals, wins=sum(x>0 for x in delta), ties=delta.count(0), losses=sum(x<0 for x in delta))
    return dict(namespace="simulation", synthetic=True, first=first, seeds=seeds, cycles=cycles, slots=slots,
                batch=BATCH, delay=DELAY, runs=runs,
                worlds={w:summary([r["tests"][w] for r in runs]) for w in WORLDS},
                followup=summary([r["later"] for r in runs]))
