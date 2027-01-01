"""Opt-in, tool-free peer exchanges from a local language model. No cloud fallback."""
import json
from pathlib import Path
import subprocess
import sys

from .conversation import ROLES, _discuss


def _job(context, speakers, options=None):
    return dict(context=context, roles=[dict(name=ROLES[role], task=task) for role, task in speakers],
                options=options or {})


def study_job(situation, menu, lesson=""):
    """Only called with fictional remarks, a fixed menu and simulation-only aggregates."""
    options = {axis: sorted(entries.values()) for axis, entries in menu.items()}
    context = (
        "Fictional exercise. Goal: maximize independently accepted deliveries in a year. "
        "The buyer requests one revision of original art and matching source for internal AI evaluation. "
        "Prices are fictional units. A quote or signature alone is not delivery.\n"
        f"Studio said: {situation['studio']}\nBuyer said: {situation['buyer']}\n"
        + "\n".join(f"{axis} options: " + " | ".join(labels) for axis, labels in options.items())
    )
    if lesson:
        context += "\nEarlier synthetic outcomes, uncertain and not guarantees: " + lesson
    return _job(context, [
        ("approach", "Suggest a question and matching offer for the studio. Ask your colleague about one risk."),
        ("commercial", "Respond to your colleague's concern. Challenge their proposal or suggest a fee structure suited to these constraints."),
        ("review", "Considering both colleagues' suggestions and any past evidence, select the best question, offer and fee from the options.")
    ], options)


def _validate(job, result):
    if not isinstance(result, dict) or set(result) != {"messages", "choice"}:
        raise ValueError("Local generation failed. No recommendation was applied.")
    messages, choice = result["messages"], result["choice"]
    speakers = job["roles"][:-1] if job["options"] else job["roles"]
    if not isinstance(messages, list) or len(messages) != len(speakers):
        raise ValueError("Incomplete local exchange.")
    for m, expected in zip(messages, speakers):
        if (not isinstance(m, dict) or set(m) != {"sender", "text"} or m["sender"] != expected["name"]
                or not isinstance(m["text"], str) or not 1 <= len(m["text"].strip()) <= 1600
                or any(not c.isprintable() and c not in "\n\t" for c in m["text"])):
            raise ValueError("Invalid local message.")
    if (not isinstance(choice, dict) or choice.keys() != job["options"].keys()
            or any(value not in job["options"][k] for k, value in choice.items())):
        raise ValueError("Out-of-menu recommendation.")
    return result


def transcript(job, messages):
    """Expose the actual message references supplied to each role in a case discussion."""
    result = []
    for i, (speaker, message) in enumerate(zip(job["roles"], messages, strict=True)):
        note = None
        if speaker["name"] == ROLES["authority"]:
            note = "Verify any licensing claim against the reviewed grant. This speaker cannot establish rights."
        for previous in speaker["reads"]:
            earlier = messages[previous]
            if (earlier["sender"] == speaker["name"]
                    and earlier["text"].strip().casefold() == message["text"].strip().casefold()):
                note = f"Unchanged from turn {previous+1}. A human should review the unresolved critique."
        result.append(dict(message, id=i+1, reads=[r+1 for r in speaker["reads"]], review_note=note))
    return result


def generate(jobs):
    """One JSON line per case. A fresh session for each speaker, with explicit history."""
    if sys.platform != "darwin" or not Path("/usr/bin/swift").is_file():
        raise ValueError("AI mode needs macOS 26+, Swift and an available on-device language model.")
    try:
        process = subprocess.run(
            ["/usr/bin/swift", str(Path(__file__).with_name("peer_model.swift"))],
            input="".join(json.dumps(job) + "\n" for job in jobs), text=True, capture_output=True,
            check=True, timeout=150 + 50 * sum(len(job["roles"]) for job in jobs))
        results = [json.loads(line) for line in process.stdout.splitlines()]
    except (OSError, subprocess.SubprocessError, ValueError):
        raise ValueError("On-device AI unavailable. No remote service or rule-based substitute was used.") from None
    if len(results) != len(jobs):
        raise ValueError("Incomplete on-device discussion batch.")
    return [_validate(job, result) for job, result in zip(jobs, results)]


def _cohorts(facts, memory):
    """Only fully reviewed, non-identifying summaries relevant to the active case."""
    from .. import authority, checkpoints
    from .operator_memory import MIN_COHORT
    fields = ("reviewed", "quoted", "signed", "accepted")
    rows = {}
    for group, keys in (("channels", [facts["channel"]]), ("topics", [facts.get("focus")]),
                        ("obstacles", [facts.get("obstacle")]), ("pricing", checkpoints.PRICING_MODELS),
                        ("approaches", authority.APPROACHES)):
        for key in keys:
            stats = memory[group].get(key)
            if not key or not stats or any(type(stats.get(k)) is not int for k in fields):
                continue
            n, quoted, signed, accepted = (stats[k] for k in fields)
            if n >= MIN_COHORT and n >= quoted >= signed >= accepted >= 0:
                rows.setdefault(group, {})[key] = {k: stats[k] for k in fields}
    return rows


def _case_job(facts, counts):
    """Role-specific questions, addressed replies and a small set of human-checked facts."""
    from .. import channels, offers
    material = ", ".join(offers.LABELS[k] for k in facts["kinds"])
    route = channels.CHANNELS[facts["channel"]]
    buyer = facts.get("focus") or "scope"
    publisher = facts.get("obstacle") or "preparation burden"
    context = (
        f"Our team is evaluating a license for {material} from one video game. "
        f"Route under review: {route}. Current checkpoint: {facts['stage']}. "
        f"Licensing authority: {facts['authority']}. Inventory coverage: {facts['coverage']}. "
        f"Qualified quote recorded: {facts['quoted']}. Signature recorded: {facts['signed']}. "
        f"Prior calls raised {facts.get('focus') or 'no clear concern'} for buyers and "
        f"{facts.get('obstacle') or 'no clear concern'} for publishers. "
        "Neither concern is confirmed here. No contact, file transfers or commitments are authorized."
    )
    history = {}
    for group, labels in counts.items():
        for label, row in labels.items():
            observation = (f"Among {row['reviewed']} earlier cases, {row['quoted']} reached a quote, "
                           f"{row['signed']} reached signature and {row['accepted']} reached delivery acceptance.")
            history.setdefault(observation, []).append(f"{group} ({label})")
    if history:
        context += ("\nEarlier human-reviewed cases with the same product profile. Groups overlap. Pricing covers quotes "
                    "only. These small groups cannot show causation. " +
                    "\n".join(", ".join(keys) + ". " + line for line, keys in history.items()))

    roles = []

    def turn(role, reads, task):
        roles.append(dict(name=ROLES[role], task=task, reads=reads))

    turn("targeting", [], f"What should we verify about the {route} and its mandate for this game? Ask a direct question.")
    turn("evidence", [0], "Which record from the title owner could help us answer the question about representation? Explain what to look for.")
    turn("authority", [1], f"Which third-party contributions in {material} might still need separate permission? Give one example as a possibility.")
    turn("technical", [2], "How could a producer use a revision identifier to check for that dependency without sharing files?")
    turn("commercial", [2, 3], "Why should we separate preparation costs from final acceptance? Explain one practical implication of the available history.")
    if facts["stage"] == "outreach":
        turn("approach", [3, 4], f"What single question about {buyer} would you suggest for a producer? Avoid requesting files.")
        turn("coach", [5], f"Explain a possible {publisher} objection to the proposal and suggest a way to lower the burden on the studio.")
        turn("approach", [5, 6], f"Ask a different question about {buyer}, accounting for {publisher}. Allow a rough estimate with no file transfer.")
    else:
        turn("coach", [4], "Which assumption in that commercial assessment should a human verify before relying on it?")
    turn("review", [2, 4, len(roles)-1], f"What specific evidence about {material} should a human check next, and why?")
    return dict(context=context, roles=roles, options={})


def discuss(group, *, challenge_offer=False):
    """Attach untrusted local-model advice beside the deterministic review. No state changes."""
    from .. import checkpoints as gates
    from . import assumptions, operator_memory
    from .case_context import case_context

    facts = case_context(group)
    report = _discuss("operator", **facts)
    if not facts.get("permission") or report["summary"]["status"] != "human review":
        report["ai"] = dict(status="skipped", reason="Existing hold or completed review.", messages=[])
        return report
    folder = gates.location(group)

    def snapshot():
        return gates.digest([gates._read(folder, "opportunity"), gates._history(folder)])

    original = snapshot()
    counts = _cohorts(facts, operator_memory.recall(group))
    # Once a quote is recorded the team may critique assumptions but cannot propose another offer.
    before_quote = (facts["stage"] in ("outreach", "awaiting_terms", "terms")
                    and not facts["quoted"] and not facts["signed"])
    anchor = None
    if challenge_offer and before_quote:
        from . import hybrid
        job, anchor = hybrid.operator_plan(facts, counts, gates._read(folder, "opportunity").get("approach"))
    else:
        job = _case_job(facts, counts)
    response, = generate([job])
    _validate(job, response)
    # Generation may take time. Discard stale advice after a withdrawal or changed review.
    if (original != snapshot() or facts != case_context(group)
            or counts != _cohorts(facts, operator_memory.recall(group))):
        raise ValueError("Case or peer evidence changed during generation. Discard this discussion and recheck.")
    messages = response["messages"] if anchor else transcript(job, response["messages"])
    report["ai"] = dict(status="advisory", engine="Apple Foundation Models on device",
                        evidence=False, cohorts=counts, messages=messages,
                        review_flags=assumptions.audit(messages, facts),
                        warning="Unverified AI suggestions. The existing human checkpoints govern every action.")
    if anchor:
        report["hybrid"] = hybrid.assessment(anchor, response["choice"])
    elif challenge_offer:
        report["hybrid"] = dict(status="closed to new offers", applied=False)
    return report
