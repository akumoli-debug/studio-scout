"""One preparation decision per stage, shared by the simulation and field protocol.

A human records evidence and unresolved questions. The planner takes no
probabilities, outcomes, approvals or underlying simulator state.
"""
from collections.abc import Iterable

from .buyer_tasks import NEEDS, TASKS


STAGES=tuple(TASKS)
KEYS={
    "scope":("scope_example","scope_boundary","scope_fixture"),
    "quote":("quote_totals","quote_exceptions","quote_exit"),
    "buyer":("buyer_packet","buyer_gap","buyer_owner"),
}
SOURCES={
    "scope":"Existing synthetic pass and near miss, acceptance checklist and proposed revision.",
    "quote":"Current fee indication, retrieval estimate and scope worksheet for the same offer.",
    "buyer":"Reviewed quote, checklist and evidence references for the buyer’s stated need.",
}
QUESTIONS={
    "scope":(
        "Which single boundary condition still separates a pass from a near miss for either eligible example?",
        "Which invented input is missing to reproduce the agreed check without seller files?",
    ),
    "quote":(
        "Which excluded dependency or retrieval exception could still change the total? Flag it for review without changing the quote.",
        "If preparation stops before delivery, which already agreed amounts would remain payable?",
    ),
}
BUYER_GAPS={
    "proof":"Which remaining evaluation decision could change after reviewing the result?",
    "adoption":"Which missing compatibility check blocks the approved environment?",
    "authority":"Which already reviewed reference is missing from the component index? Stop for any missing grant.",
    "budget":"Which payment milestone still lacks a date or a stated maximum exposure?",
}


def options(stage, need=None):
    if stage not in KEYS or (stage=="buyer" and need not in NEEDS):
        raise ValueError("Select a valid stage and a documented buyer concern for buyer work.")
    return KEYS[stage]


def describe(stage, need=None):
    keys=options(stage,need)
    if stage=="buyer":
        prompts=(NEEDS[need].action,BUYER_GAPS[need],
                 "Which named buyer owner can close the remaining documented question, and by when?")
    else:
        prompts=(TASKS[stage].action,*QUESTIONS[stage])
    return dict(zip(keys,prompts,strict=True))


def choose(stage,covered: Iterable[str],gaps: Iterable[str],need=None):
    """Return a single action. No inferred gap, retry, external action or clearance."""
    keys=options(stage,need)
    existing,unresolved=set(covered),set(gaps)
    if (existing & unresolved or not (existing|unresolved).issubset(keys)):
        raise ValueError("Resolve conflicting or out-of-stage evidence before planning.")
    if keys[0] not in existing:
        return keys[0]
    return next((key for key in keys[1:] if key in unresolved),None)


def select_verified(stage,verified,gaps,blocked=(),need=None):
    """Choose one task from documented issue IDs only. No scores or outcomes.

    The caller supplies candidates in stage order, with None for missing
    evidence. Blocked IDs include the primary issue and earlier assignments.
    """
    keys=options(stage,need)
    if type(verified) is not bool or len(gaps)!=len(keys)-1:
        raise ValueError("Supply a confirmation and one issue ID or None per option.")
    if not verified:
        return keys[0]
    reserved=set(blocked)
    return next((key for key,issue in zip(keys[1:],gaps,strict=True)
                 if issue is not None and issue not in reserved),None)
