"""Internal peer review for acquisition. Inputs are categories, never contact or transcript text."""
from dataclasses import dataclass

from .. import channels, offers
from . import approach
from .dialogue import Reply, Room


ROLES = dict(review="Review", targeting="Targeting", evidence="Evidence", authority="Rights",
             commercial="Commercial", technical="Technical", approach="Approach", coach="Call coach")

STOPS = {
    "suppressed": "Contact is blocked. Respect the suppression across every route.",
    "closed": "The case has a recorded disposition. Stop further approaches.",
    "invalid": "A case check failed. Reconcile the local records before continuing.",
    "incomplete": "Complete the missing intake evidence and buyer requirements before drafting.",
    "stale": "The inputs changed. Reconcile the case and repeat the affected human review.",
    "revoked": "A reviewer rejected or revoked a decision. Keep the case on hold.",
    "excluded": "The intake checks blocked this lead. Keep it out of the working queue.",
}
GAPS = {
    "wrong_holder": "The reviewed counterparty is the wrong rights holder.",
    "wrong_title": "The reviewed evidence covers a different title.",
    "no_mandate": "The proposed representative lacks a mandate.",
    "split_rights": "Control is split across rights holders.",
    "missing_rights": "The review found a missing right for the requested scope.",
    "declined": "The counterparty declined.",
}
EVIDENCE = {
    "unsupported": "There is no reviewed support for this route. Pause it.",
    "relationship": "The records show a past working relationship. A new introduction still needs permission.",
    "workflow": "The production workflow looks relevant. A partner relationship remains unproven.",
    "artifact": "A public artifact suggests a lead. It does not establish a relationship.",
    "studio": "The research points to the studio directly. Confirm the business route.",
    "ungraded": "No route-specific evidence grade is available.",
}
COVERAGE = {
    "confirmed": "A reviewed scope confirmation is recorded. The signed inventory still needs a separate check.",
    "linked": "The relevant inventory counts are positive. Exact scope still needs confirmation.",
    "gap": "At least one required inventory count is zero. Recheck the scope and matching revisions.",
    "unknown": "I have no confirmed coverage count. Keep estimates separate from verified scope.",
}
STAGES = {"research", "intake", "outreach", "awaiting_terms", "terms", "awaiting_outcome",
          "verify", "final", "reviewed", *STOPS}


@dataclass(frozen=True)
class _Concerns:
    focus: str | None
    obstacle: str | None


def _route_team(room, channel, grade, pages, permission, rights):
    role, check = channels.PLAYBOOK[channel]

    def evidence(request):
        counts = f" The evidence check counted {pages} source page{'s' if pages != 1 else ''}." if pages else ""
        return Reply(EVIDENCE[grade] + counts, grade, ("Channel evidence",),
                     "challenge" if grade == "unsupported" else "reply")

    def access(request):
        if rights in GAPS:
            return Reply(GAPS[rights], "negative", ("Authority review",), "hold")
        if not permission:
            missing = ("Both sides must opt in. Verify the introduction and any fee conflicts."
                       if channel in channels.PARTNERS else "Independent permission for this route is still missing.")
            return Reply(missing, "permission", ("Route checks",), "hold")
        return Reply("The route checks passed. Licensing authority is a separate check.",
                     "ready", ("Route checks",))

    def mandate(request):
        if rights == "verified":
            return Reply("The authority review covers this title and the required rights. Legal review stays separate.",
                         True, ("Authority review",))
        return Reply("I have no verified mandate for the full scope. Keep commercial commitments on hold.",
                     False, ("Authority review",), "challenge")

    def route(request):
        support = room.ask("targeting", "evidence", "route evidence",
                           f"What supports the {channels.CHANNELS[channel].lower()} route?")
        if support == "unsupported":
            return Reply("I’m dropping this route from consideration until the evidence changes.",
                         "unsupported", (), "revise")
        follow_up = {
            "relationship": "Does that past relationship include permission for a new introduction?",
            "workflow": "Do we have permission beyond that workflow match?",
            "artifact": "Is there separate permission beyond the published artifact?",
        }.get(support, f"Can we consider the {role.lower()} route for review?")
        result = room.ask("targeting", "authority", "permission", follow_up)
        if result != "ready":
            if result == "permission":
                buyer = room.ask("targeting", "coach", "buyer concern",
                                 "Which buyer concern should guide the internal research?")
                if buyer:
                    check_focus = {
                        "budget": "Look for separate preparation costs and licensing terms.",
                        "proof": "Look for a documented failure with a repeatable check.",
                        "adoption": "Check which revision and replay formats are documented.",
                    }.get(buyer, f"Flag {buyer} for the scope review.")
                    return Reply(f"Keep this as internal research. {check} {check_focus}",
                                 result, ("Channel playbook",), "hold")
            return Reply("I’m pausing this route. " + (GAPS[rights] if result == "negative" else check),
                         result, ("Channel playbook",), "hold")
        return Reply(f"Keep the {role.lower()} route for human review. {check}",
                     result, ("Channel playbook",))

    room.register("evidence", "route evidence", evidence)
    room.register("authority", "permission", access)
    room.register("authority", "mandate", mandate)
    room.register("targeting", "route", route)


def _scope_team(room, coverage, quoted, signed, stage):
    def scope(request):
        return Reply(COVERAGE[coverage], coverage, ("Scope register",),
                     "challenge" if coverage == "gap" else "reply")

    def terms(request):
        scope_state = room.ask("commercial", "technical", "coverage",
                               "Can the inventory support the proposed scope?")
        verified = room.ask("commercial", "authority", "mandate",
                            "Does the authority review cover all required rights for this title?")
        if scope_state == "gap":
            text = "I’m setting pricing aside. Resolve the coverage gap first."
        elif not verified:
            text = "Hold any commitment until a person verifies the rights holder and exclusions."
        elif signed:
            text = "A signature is recorded. Delivery still needs its own evidence and review."
        elif quoted:
            text = "A qualified quote is recorded. Review its fees, duration and exclusions independently."
        else:
            text = "Separate preparation costs from license fees. We have no qualified quote yet."
        return Reply(text, (scope_state, verified), ("Commercial milestones",),
                     "revise" if scope_state == "gap" or not verified else "reply")

    def delivery(request):
        if stage == "verify":
            return Reply("The signed inventory still needs a local file check by an independent verifier.",
                         False, ("Package check",), "hold")
        return Reply("The final checkpoint is pending. An independent person must assess the recorded outcome.",
                     True, ("Final checkpoint",))

    def boundary(request):
        # Reuse the two answers already received during the terms discussion.
        scope_state, scope_turn = room.recall("commercial", "technical", "coverage")
        verified, rights_turn = room.recall("commercial", "authority", "mandate")
        sources = (f"Turn {scope_turn}", f"Turn {rights_turn}")
        if not verified:
            return Reply("Keep this exploratory. If there is no buyer priority, identify who can review the rights first.",
                         "authority", sources)
        if scope_state == "unknown":
            return Reply("Coverage is unknown. Check scope before assuming any records can be delivered.",
                         "scope", sources)
        return Reply("We can discuss scope. Avoid promising a price or a transfer.", "scope", sources)

    room.register("technical", "coverage", scope)
    room.register("commercial", "terms", terms)
    room.register("commercial", "limits", boundary)
    room.register("technical", "delivery", delivery)


def _wording_team(room, focus, obstacle, kinds):
    questions = dict(approach.ASK)
    if set(kinds) != {"code", "art"}:
        material = ", ".join(offers.LABELS[k] for k in kinds)
        questions["authority"] = f"Who can review licensing rights for the requested material ({material})?"
        questions["isolation"] = f"Could you identify a separate inventory for the requested material ({material})?"
    if "trace" not in kinds:
        questions["proof"] = "What check could confirm the requested material is usable without transferring files?"
        questions["adoption"] = "Which formats could you describe without sharing files?"

    def priority(request):
        text = (f"Reviewed growth calls flagged {focus}. Treat that as a hypothesis for this case."
                if focus else "No reviewed growth blocker stands out. Use the open case questions.")
        return Reply(text, focus, ("Growth call aggregates",))

    def critique(request):
        if not obstacle:
            return Reply("No reviewed publisher concern changes that question.", None,
                         ("Publisher call aggregates",))
        if request.value == questions[obstacle]:
            return Reply(f"The proposed question already addresses {obstacle}.", None,
                         ("Publisher call aggregates",))
        return Reply(f"Publisher calls flagged {obstacle}. Check that constraint before using this wording.",
                     obstacle, ("Publisher call aggregates",), "challenge")

    def wording(request):
        fallback = room.ask("approach", "commercial", "limits",
                            "What did you learn from Technical and Rights that should constrain my question?")
        topic = room.ask("approach", "coach", "buyer concern", "Which buyer concern should I address first?")
        initial = questions[topic or fallback]
        constraint = room.ask("approach", "coach", "publisher concern",
                              f"I’d start with “{initial}” Does publisher feedback change that?",
                              proposal=initial, sources=("Question library",))
        proposed = initial
        if constraint and topic in approach.LIMITED and initial == approach.ASK[topic]:
            proposed = approach.question(_Concerns(topic, constraint))
            if topic == "proof" and "tickets" not in kinds:
                proposed = initial
        if constraint and proposed == initial:
            # A remaining objection takes priority over the generic first question.
            proposed = questions[constraint]
        if proposed != initial:
            return Reply(f"I’d account for {constraint} first. “{proposed}”", proposed,
                         ("Question library",), "revise")
        return Reply(f"My suggestion for human review is “{proposed}”", proposed, ("Question library",))

    room.register("coach", "buyer concern", priority)
    room.register("coach", "publisher concern", critique)
    room.register("approach", "first question", wording)


def _review(room, namespace, stage, channel, rights):
    def finish(*args, **kwargs):
        return room.finish(namespace, *args, **kwargs)

    if stage in STOPS and rights not in GAPS:
        owner = "evidence" if stage in {"invalid", "incomplete", "excluded"} else "authority"
        return finish("hold", owner, STOPS[stage], blockers=[stage])
    if stage == "reviewed" and rights not in GAPS:
        return finish("reviewed", "technical", "The final review is recorded. Keep the case closed.")

    route = room.ask("review", "targeting", "route", "Which route can we justify for this case?")
    if route == "negative":
        return finish("hold", "authority", GAPS[rights] + " Stop this approach.", blockers=[rights])
    if route == "unsupported":
        return finish("hold", "evidence", "Review sources for this route before considering an introduction.",
                      blockers=["unsupported route"])
    if route == "permission":
        action = ("Verify both opt-ins and resolve any fee conflicts before an introduction."
                  if channel in channels.PARTNERS else "Verify the route and permission before drafting.")
        return finish("hold", "authority", action, blockers=["permission unconfirmed"])
    if stage in {"research", "intake"}:
        return finish("hold", "evidence", "Complete intake and recheck eligibility.", blockers=["intake"])

    coverage, verified = room.ask("review", "commercial", "terms",
                                  "What can we discuss without overpromising on scope or rights?")
    issues = [] if verified else ["licensing authority unconfirmed"]
    if coverage == "gap":
        return finish("hold", "technical", "Reconcile the inventory with the requested scope.",
                      blockers=["coverage gap", *issues])
    if stage in {"verify", "final"}:
        ready = room.ask("review", "technical", "delivery", "What remains before a final decision?")
        if not ready:
            return finish("hold", "technical", "Have a separate verifier compare local files to the signed inventory.",
                          blockers=["package verification", *issues])
        return finish("human review", "technical", "Review the recorded outcome at the final checkpoint.",
                      blockers=issues)
    if stage == "outreach":
        question = room.ask("review", "approach", "first question",
                            "What single question would help a person assess this opportunity?")
        return finish("human review", "approach", "Compare the suggestion with the draft at the outreach checkpoint.",
                      question=question, blockers=issues)
    action = {
        "awaiting_terms": "Wait for a documented response. Record any quote separately from acceptance.",
        "terms": "Have a person review the commercial evidence at the terms checkpoint.",
        "awaiting_outcome": "Wait for the recorded outcome. A reviewed quote alone cannot establish delivery.",
    }[stage]
    return finish("human review", "commercial", action, blockers=issues)


def _discuss(namespace, *, stage, channel="direct", grade="ungraded", pages=0,
             permission=False, authority="pending", coverage="unknown",
             focus=None, obstacle=None, quoted=False, signed=False, kinds=("code", "art")):
    if (namespace not in {"simulation", "operator", "research"} or stage not in STAGES
            or channel not in channels.CHANNELS or grade not in EVIDENCE or coverage not in COVERAGE
            or type(pages) is not int or not 0 <= pages <= 10**7
            or any(type(flag) is not bool for flag in (permission, quoted, signed))
            or authority not in {"pending", "verified", *GAPS}
            or not kinds or any(k not in offers.LABELS for k in kinds)
            or any(t is not None and t not in approach.ASK for t in (focus, obstacle))):
        raise ValueError("Expected validated case categories.")
    room = Room(ROLES)
    _route_team(room, channel, grade, pages, permission, authority)
    _scope_team(room, coverage, quoted, signed, stage)
    _wording_team(room, focus, obstacle, kinds)
    return _review(room, namespace, stage, channel, authority)


def discuss_case(group):
    """Read a fresh case snapshot. Do not retain the transcript or edit the approved plan."""
    from .case_context import case_context
    return _discuss("operator", **case_context(group))


def discuss_route(entry, channel):
    """Read just the selected branch of a computed channels.plan result."""
    if channel not in channels.CHANNELS:
        raise ValueError("Choose a registered channel.")
    if entry["hold"]:
        return _discuss("research", stage="excluded")
    plan = entry["channels"][channel]
    evidence = plan["evidence"]
    return _discuss("research", stage="research", channel=channel, pages=evidence["pages"],
                    grade=evidence.get("grade", "ungraded"),
                    focus=plan["coach"]["focus"], obstacle=plan["coach"]["obstacle"])
