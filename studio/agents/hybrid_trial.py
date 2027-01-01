"""Paired offline test of a frozen 16-context proposal table.

The simulator alone receives private random draws. Every policy sees the same
opportunities, permissions, voluntary indications, review gates and deadlines.
The proposal author sees fictional remarks, a claim, the original offer and
earlier aggregate simulation counts. No outcome from these waves is available.
"""
from collections import Counter
from dataclasses import replace
from random import Random

from .. import issue_review
from ..licensing import blocker_model, buyer_model as buyer, buyer_trial
from ..licensing import commercial_calls as calls, commercial_market as market
from ..licensing import commercial_trial, holder_trial
from . import peer_trial


SEEDS = {"validation": 6041, "replication": 6042}
CONFIRMATION_SEEDS = {"validation": 6141, "replication": 6142}
WORLDS = {"moderate": buyer.MODERATE, "overlap": buyer.STRESS["overlap"],
          "flat": buyer.STRESS["flat"]}
TASKS = tuple(key for key in buyer.ARMS if "_" in key)
ARMS = ("adaptive", "partial", "tasks_only", "rules", "hybrid", "reviewed")
REVIEW_MINUTES = 3
HORIZON = 365
NO_FLEX = replace(buyer.PARTIAL, available=0)


def _freeze(policy):
    cells = peer_trial.contexts()
    if type(policy) is not dict or set(policy) != set(cells):
        raise ValueError("Supply all sixteen observed dialogue contexts.")
    plan = {}
    for cell in cells:
        row = policy[cell]
        if (type(row) is not dict or set(row) != {"offer", "task"}
                or type(row["offer"]) is not str or row["offer"] not in calls.OFFERS
                or type(row["task"]) is not str or row["task"] not in TASKS):
            raise ValueError("Only a registered offer and two or three buyer checks are allowed.")
        plan[cell] = row["offer"], row["task"]
    return plan


def _eligible(e):
    return e.call.verified and e.prior.path.reason not in ("manual_outreach_hold", "fit_unverified")


def _fixed(e, prior):
    """Remove incremental scope and fee benefits without redrawing a quote."""
    c = e.call
    return replace(e, call=replace(c, indication=None), prior=prior, price="fixed",
                   scope=market.scope_probability(c, buyer.BASE, c.obstacle, None),
                   terms=market.commercial_terms(c, buyer.BASE, c.obstacle, "fixed"))


def _custom_schedule(e, task, world, offer, *, partial):
    """Use the existing response, gate and timing functions for two nonstandard schedules.

    buyer.decide always charges for two examples and uses the same topic for
    question and offer. Here the question stays fixed while only the offer
    schedule or the extra work changes. The shared case never gets a retry.
    """
    if not _eligible(e):
        return e.prior
    c = e.call
    terms = e.terms
    if offer != c.obstacle and world != WORLDS["flat"]:
        terms = market.commercial_terms(c, buyer.BASE, offer, e.price)
    enabled = buyer.STEPS[task]
    rates = [buyer.adjusted(p, i, e, world) if enabled[i] else p
             for i, p in enumerate((e.scope, terms.quote, terms.buyer))]
    s = c.situation
    q, o = calls.QUESTIONS[c.obstacle], calls.OFFERS[offer]
    path = market.review_path(s, c.day, *rates, .765 + .07*(s.profile.segment == "qa"),
                              quote_extra=o.days + terms.days + 3*partial)
    path = market.reschedule(s, path, market.PARALLEL)
    scoped = len(path.days) >= 2
    reviewed = len(path.days) >= 3 and path.reason not in ("manual_terms_hold", "budget_hold")
    work = [buyer.WORK[key] if use and reached else (0, 0)
            for key, use, reached in zip(buyer.TASKS, enabled, (True, scoped, reviewed), strict=True)]
    path = buyer.delayed(path, [days for _, days in work])
    elapsed = sum(day <= HORIZON for day in path.days)
    units = terms.cost(scoped, elapsed >= 3, elapsed >= 4, elapsed >= 6)
    minutes = market.variable_minutes(path) + q.minutes + 8*partial
    minutes += (o.minutes + terms.minutes + 5*partial)*scoped + sum(m for m, _ in work)
    return market.Outcome(path, minutes, units, scoped and c.indication is not None)


def _challenge(e, outcome, proposed, evidence):
    """An alternative must coincide with two corroborating observations before an offer."""
    original = e.call.obstacle
    if not _eligible(e) or len(outcome.path.days) < 2 or proposed == original:
        return False, False
    corroborated = issue_review.scope_topic(original, evidence.first, evidence.second)
    return True, corroborated == proposed


def _outcomes(e, evidence, proposal):
    offer, task = proposal
    c = e.call
    arm = (c.obstacle, c.obstacle, "fixed")
    # buyer.batch already applied simulate_indication. Ignore its visible band
    # for the baseline but retain that same correlated quote draw everywhere.
    legacy = market.decide(c, arm, buyer.BASE)
    fixed = _fixed(e, legacy)
    neutral = replace(fixed, prior=market.decide(fixed.call, arm, buyer.BASE,
                                                alternatives=NO_FLEX, ask_fee=True))
    for name, world in WORLDS.items():
        current = neutral if name == "flat" else e
        full = buyer.decide(current, buyer.FULL, world)
        selected = full if task == buyer.FULL else buyer.decide(current, task, world)
        only = _custom_schedule(fixed, task, world, c.obstacle, partial=False)
        challenge, change = _challenge(current, selected, offer, evidence)
        reviewed = (_custom_schedule(current, task, world, offer, partial=True)
                    if change else selected)
        yield name, dict(adaptive=legacy, partial=current.prior, tasks_only=only, rules=full,
                         hybrid=selected, reviewed=reviewed), challenge, change


class _Totals:
    def __init__(self):
        self.counts = Counter()
        self.wins = []

    def start(self, batch):
        self.counts["minutes"] += batch.minutes
        self.counts["contacted"] += batch.contacted
        self.wins.append(0)

    def add(self, result, task_review, challenge, change):
        c = self.counts
        minutes = REVIEW_MINUTES * (task_review + challenge)
        c["task_reviews"] += task_review
        c["offer_challenges"] += challenge
        c["offer_changes"] += change
        c["review_minutes"] += minutes
        c["minutes"] += result.minutes + minutes
        c["units"] += result.units
        for key, day in zip(commercial_trial.STAGES, result.path.days):
            c[key] += day <= HORIZON
        self.wins[-1] += result.path.accepted(HORIZON)

    def extend(self, other):
        self.counts.update(other.counts)
        self.wins.extend(other.wins)

    def comparison(self, reference, contacts):
        delta, interval = peer_trial._paired_rate(self.wins, reference.wins, contacts)
        empty = [int(a == 0)-int(b == 0) for a, b in zip(self.wins, reference.wins, strict=True)]
        return dict(paired_delta_per100=delta, paired_mc95_per100=interval,
                    paired_empty_delta=sum(empty)/len(empty), paired_empty_mc95=buyer_trial.mc95(empty))

    def report(self, arms, contacts):
        n, empty = len(self.wins), self.wins.count(0)
        low, high = commercial_trial.interval(empty, n)
        c = self.counts
        if sum(self.wins) != c["accepted"] or c["contacted"] != sum(contacts):
            raise ValueError("Unpaired deliveries or contact counts.")
        vs = {key: self.comparison(ref, contacts) for key, ref in arms.items() if ref is not self}
        baseline = vs.get("adaptive") or self.comparison(self, contacts)
        return dict(runs=n, **{k: c[k] for k in (*commercial_trial.STAGES, "contacted", "minutes",
                    "task_reviews", "offer_challenges", "offer_changes", "review_minutes")},
                    empty=empty, empty_rate=empty/n, lower=low, upper=high,
                    per100_contacted=buyer_trial.ratio(100*c["accepted"], c["contacted"]),
                    operator_hours_per_batch=c["minutes"]/(60*n),
                    operator_hours_per_acceptance=buyer_trial.ratio(c["minutes"], 60*c["accepted"]),
                    units_per_acceptance=buyer_trial.ratio(c["units"], c["accepted"]),
                    vs=vs, **baseline)


def _groups(keys):
    return {world: {key: _Totals() for key in keys} for world in WORLDS}


def _panel(groups, contacts):
    return {name: {key: item.report(arms, contacts) for key, item in arms.items()}
            for name, arms in groups.items()}


def evaluate(policy, runs=2000, *, confirm=False):
    """Evaluate a single frozen plan on two independent waves, without model calls."""
    if type(runs) is not int or runs < 1:
        raise ValueError("Choose a positive number of batches per wave.")
    plan = _freeze(policy)
    _, cards, pool, methods = holder_trial.frame()
    seeds = CONFIRMATION_SEEDS if confirm else SEEDS
    keys = ("adaptive", "rules", "protected") if confirm else ARMS
    pooled, all_contacts, waves = _groups(keys), [], {}
    for wave, seed in seeds.items():
        groups, contacts = _groups(keys), []
        for rep in range(runs):
            batch, cases = buyer.batch(pool, methods, seed, rep)
            contacts.append(batch.contacted)
            evidence = Random(f"blocker-reviews/{seed}/{rep}")
            for arms in groups.values():
                for item in arms.values():
                    item.start(batch)
            for e in cases:
                proposal = plan[e.call.obstacle, e.call.need]
                signals = blocker_model.observe(e, evidence)
                for name, results, challenge, change in _outcomes(e, signals, proposal):
                    if confirm:
                        # An advisory review cannot earn an invented accuracy bonus or
                        # silently remove a check. Charge all reviews on the full path.
                        full = results["rules"]
                        groups[name]["adaptive"].add(results["adaptive"], False, False, False)
                        groups[name]["rules"].add(full, False, False, False)
                        flag, _ = _challenge(e, full, proposal[0], signals)
                        groups[name]["protected"].add(full, _eligible(e), flag, False)
                        continue
                    for key, outcome in results.items():
                        task_review = key in ("tasks_only", "hybrid", "reviewed") and _eligible(e)
                        groups[name][key].add(outcome, task_review, key == "reviewed" and challenge,
                                             key == "reviewed" and change)
        waves[wave] = _panel(groups, contacts)
        all_contacts.extend(contacts)
        for name, arms in groups.items():
            for key, item in arms.items():
                pooled[name][key].extend(item)
    waves["pooled"] = _panel(pooled, all_contacts)
    return dict(**commercial_trial.GUARDS, seeds=dict(seeds), runs=runs, horizon_days=HORIZON,
                studios=len(cards), eligible=len(pool), held=len(cards)-len(pool),
                baseline="adaptive", waves=waves, review_minutes_each=REVIEW_MINUTES,
                comparison="Each wave has the requested number of batches. Paired changes subtract the "
                           "adaptive baseline unless another reference is named. Wilson bounds cover empty batches.",
                assumptions=[
                    "The same studio profiles recur on independent draws. Intervals describe Monte Carlo error only.",
                    "All arms share the fee-indication draw. Only the optional example and fee workflow uses the band.",
                    "The flat scenario disables incremental benefits while retaining the added work and deadlines.",
                    "A person is assumed to review the selected tasks after fit and authority, and each different "
                    "offer after scope, even when the challenge fails. No model runtime is charged.",
                    "Two noisy observations of the scope concern are a speculative proxy for reviewing the offer. "
                    "They cannot reveal the actual seller or buyer constraint to the model."])
