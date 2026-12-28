"""Offline paired comparisons for the frozen 30-studio frame.

Only the simulator generates hidden constraints. The same operator selectors
receive a current record, issue IDs or visible topics, never response draws.
"""
from dataclasses import dataclass, replace
from random import Random
from typing import NamedTuple

from .. import issue_review, reuse_tasks
from . import buyer_model as buyer, commercial_market as market, holder_trial as holder
from . import commercial_choices, price_lab, reuse_model as reuse, reuse_trial
from .commercial_calls import QUESTIONS, STUDIO, topics

PILOT = holder.WORLDS["pilot"]
SCENARIOS = {
    "wrong": ("10% false matches", reuse.STRESS["wrong"][2]),
    "partial": ("Half shared", reuse.STRESS["partial"][2]),
    "same": ("Fully shared", reuse.STRESS["same"][2]),
    "joint": ("10% false + half shared", replace(reuse.BASE, false_match=.1, shared=.5)),
    "worst": ("10% false + fully shared", replace(reuse.BASE, false_match=.1, shared=1)),
}
ARMS = {
    "prior": "Previous workflow",
    "timing": "Defer unused work",
    "verify": "Add independent checks",
    "readback": "Add scope readback",
    "full": "Add separate source",
}
TOPICS = tuple(sorted(STUDIO))


class Signals(NamedTuple):
    checks: tuple
    first: str | None
    second: str | None


class Call(NamedTuple):
    encounter: buyer.Encounter
    gaps: tuple
    original: market.Outcome
    evidence: Signals


@dataclass(frozen=True)
class Addition:
    index_checks: int = 0
    records: int = 0
    contacts: int = 0
    minutes: int = 0
    calls: tuple = ()


@dataclass(frozen=True)
class Sample:
    base: market.Batch
    calls: tuple
    redundant: int
    all_sources: Addition
    half_sources: Addition
    ordinary: Addition


class Result(NamedTuple):
    outcome: market.Outcome
    claimed_false: int
    retained_false: int
    shared_skips: int
    question_changes: int
    review_minutes: int


def observe(e, rng):
    """Hypothetical classifications of the same obstacle from two other sources."""
    checks = tuple(tuple(rng.random() for _ in range(3)) for _ in reuse_tasks.STAGES)
    if rng.random() >= .70:
        return Signals(checks, None, None)
    likelihood, other = e.call.issues[0]
    issue = e.call.obstacle if likelihood < buyer.BASE.relevance else other

    def vote():
        if rng.random() < buyer.BASE.relevance:
            return issue
        return rng.choice([v for v in TOPICS if v != issue])
    return Signals(checks, vote(), vote())


def _additional_call(s, day, rng, *, verified=True):
    # Incremental encounters use their own stream. They must not consume any of
    # the original studios' economic, coverage, review, or behavioral draws.
    obstacle, need = topics(s)
    other = sorted(set(STUDIO) - {obstacle})
    issues = tuple((rng.random(), rng.choice(other)) for _ in range(3))
    conversation = market.Conversation(s, day, verified, obstacle, need, issues, price_lab.draw(rng))
    indicated = commercial_choices.simulate_indication(conversation, rng, buyer.PARTIAL)
    e = buyer.encounter(indicated, rng)
    return Call(e, reuse.draw(rng), buyer.decide(e, buyer.FULL, reuse.OVERLAP), observe(e, rng))


def screen(case):
    """One initial decision. Missing permission, a response or a veto precludes rerouting."""
    s, a, z = case.situation, case.access, case.draws
    direct, tip, permit, referral, freelance = holder.trial.routes(s, a, holder.trial.DEFAULTS, "base")
    veto = s.draws[0] < .08
    duplicate = (tip + referral) if veto or direct else 0
    eligible = issue_review.lookup_allowed(
        held=veto, contacted=False, route=direct or permit or freelance,
        candidate=tip or referral or z[0] < PILOT.availability,
        refused=(z[0] < PILOT.availability and z[1] >= holder.PERMISSION) or (tip and not permit))
    return duplicate, eligible


def sample(pool, methods, seed, rep):
    batch, cases = reuse_trial.sample(pool, methods, seed, rep)
    evidence = Random(f"blocker-reviews/{seed}/{rep}")
    calls = tuple(Call(e, flags, prior, observe(e, evidence)) for e, flags, prior in cases)
    independent = Random(f"blocker-sources/{seed}/{rep}")
    duplicate = 0
    records, contacts, minutes, added = [0]*3, [0]*3, [0]*3, [[], [], []]
    lookups = 0
    for i, case in enumerate(holder.cases(pool, methods, seed, rep)):
        repeats, allowed = screen(case)
        duplicate += repeats
        if not allowed:
            continue
        lookups += 1
        s = case.situation
        supplied, permission, correlated = (independent.random() for _ in range(3))
        if supplied >= PILOT.availability:
            continue
        # The second source is already on file. Never request an introduction or
        # assume a new response draw. Documented access follows the original
        # pilot's found-route branch, including the 12-minute authority review.
        approved = permission < holder.PERMISSION
        reply = approved and s.draws[3] < PILOT.response
        if reply:
            call_day = s.launch + 3 + 7 + 2*PILOT.extra_days + 3 + int(19*s.draws[4])
            stream = f"blocker-new/{seed}/{rep}/{i}"
            extra = _additional_call(s, call_day, Random(stream))
        # The final comparison treats the record only as permission to talk.
        # Use the same response draw at the ordinary rate and require the
        # independent receipt draw from the original studio opportunity.
        for j in (0, 1, 2):
            if j == 1 and correlated < .5:
                continue
            records[j] += 1
            minutes[j] += holder.CHECK
            if approved:
                contacts[j] += 1
                minutes[j] += holder.COST["approach"] + holder.COST["introduction"]
            if reply and (j != 2 or s.draws[3] < holder.trial.DEFAULTS["response"]):
                verified = j != 2 or case.draws[2] < PILOT.receipt
                added[j].append(extra if verified else _additional_call(s, call_day, Random(stream), verified=False))
                minutes[j] += holder.COST["discussion"] + holder.RECEIPT + holder.TERMS
    additions = tuple(Addition(lookups, records[j], contacts[j], lookups+minutes[j], tuple(added[j]))
                      for j in (0, 1, 2))
    if batch.contacted + contacts[0] > len(pool):
        raise ValueError("Duplicate opportunity.")
    return Sample(batch, calls, duplicate, *additions)


def deferred(call, result):
    """Only avoid administration associated with a step that never starts."""
    e, path = call.encounter, result.outcome.path
    if not e.call.verified or path.reason == "fit_unverified":
        return (holder.TERMS + QUESTIONS[e.call.obstacle].minutes
                + holder.COST["coverage"] * (path.reason == "missing_authority"))
    if path.reason in ("manual_terms_hold", "budget_hold", "commercial_decline"):
        return holder.COST["signature"] // 2
    return 0


def previous(call, setting):
    r = reuse.simulate(call.encounter, call.gaps, "targeted", setting, control=call.original)
    claims = sum(not step.full and d >= reuse.OVERLAP.overlap
                 for step, d in zip(r.steps, call.encounter.duplicate_draws))
    return Result(r.outcome, claims, claims, 0, 0, 0)


def _decision(stage, need, primary, signals, checks, setting, copied):
    """Build noisy evidence separately from the team's one-action selector."""
    view, extra = reuse.observe(primary, signals, setting)
    wrong = view.found and primary >= reuse.OVERLAP.overlap
    confirmed = view.found and (copied or checks[0] < (.20 if wrong else .90))
    candidates = []
    for j, reported in enumerate(view.gaps):
        duplicate = extra[j][0] < reuse.OVERLAP.overlap
        same_id = checks[j+1] < (.80 if duplicate else .10)
        candidates.append(("primary" if same_id else f"gap-{j}") if reported else None)
    key = reuse_tasks.select_verified(stage, confirmed, candidates, ("primary",), need)
    index = reuse_tasks.options(stage, need).index(key) if key else None
    retained = wrong and confirmed
    skipped = candidates.count("primary") if confirmed else 0
    confirmation = 2 * view.found
    if index is None:
        return 0., 0, wrong, retained, skipped, confirmation
    if index == 0:
        return primary, buyer.WORK[stage][0], wrong, retained, skipped, confirmation
    return extra[index-1][0], reuse.SUPPLEMENT[stage], wrong, retained, skipped, confirmation


def checked(call, setting, *, readback=True, copied=False):
    """Keep the original scope draw and one seller offer, even after a topic correction."""
    e, flags, original, evidence = call
    if not e.call.verified or original.path.reason in ("manual_outreach_hold", "fit_unverified"):
        return previous(call, setting)
    question = e.call.obstacle
    if readback and not copied:
        question = issue_review.scope_topic(question, evidence.first, evidence.second)
    changed = question != e.call.obstacle
    effort = QUESTIONS[question].minutes - QUESTIONS[e.call.obstacle].minutes
    scope = market.scope_probability(e.call, buyer.BASE, question, buyer.PARTIAL) if changed else e.scope
    steps = [_decision(stage, e.call.need, primary, gap, check, setting, copied)
             for stage, primary, gap, check in zip(reuse_tasks.STAGES, e.duplicate_draws, flags,
                                                    evidence.checks, strict=True)]
    # A changed question never changes the offer, price, buyer requirement or protected gates.
    altered = replace(e, scope=scope, duplicate_draws=tuple(step[0] for step in steps))
    outcome = buyer.decide(altered, buyer.FULL, reuse.OVERLAP)
    p = outcome.path
    reached = 1 + (len(p.days) >= 2) + (len(p.days) >= 3 and p.reason not in ("manual_terms_hold","budget_hold"))
    review = 2*readback
    claims = retained = skipped = 0
    for stage, (_, minutes, wrong, kept, blocked, verification) in zip(reuse_tasks.STAGES, steps[:reached]):
        claims += wrong
        retained += kept
        skipped += blocked
        review += verification
        effort += setting.lookup + minutes - buyer.WORK[stage][0]
    return Result(replace(outcome, minutes=outcome.minutes+effort+review),
                  claims, retained, skipped, int(changed), review)
