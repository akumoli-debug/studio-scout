"""Offline call coaching. Neither a transcript nor a model can record a commercial result."""
from collections import Counter, defaultdict
from dataclasses import asdict
import json
from pathlib import Path
import re
import subprocess
import sys

from .battlecards import CARDS, REVIEW
from .call_input import load_snapshot, FIXTURES, SENSITIVE, INSTRUCTION

MOTIONS = ("growth", "publisher")
STRATEGIES = ("ask", "show")
WAVES = ("initial", "repeat")
LABELS = set(CARDS) | {"none", "other"}
MIN_GROUP = 5
NO_ISSUE = re.compile(
    r"^(?:(?:the |our )?[\w -]{1,35} (?:is not|isn['’]t|was not|won['’]t be) (?:a |an )?"
    r"(?:problem|concern|issue|blocker)|(?:we have )?no (?:concerns?|issues?) (?:with|about) [\w -]{1,30})[.!]?$",
    re.I)


def local_model(statements):
    if sys.platform != "darwin" or not Path("/usr/bin/swift").is_file():
        raise ValueError("Apple mode requires macOS 26+, Swift and an available on-device model.")
    data = {"statements": statements, "meanings": {key: c.meaning for key, c in CARDS.items()},
            "questions": {key: c.ask for key, c in CARDS.items()}}
    try:
        process = subprocess.run(
            ["/usr/bin/swift", str(Path(__file__).with_name("call_model.swift"))],
            input=json.dumps(data), text=True, capture_output=True, check=True,
            timeout=120 + 15 * len(statements))
        return json.loads(process.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        raise ValueError("Local model unavailable or failed. No cloud fallback. Try --engine rules.") from None


def classify(statements, engine):
    if engine not in ("apple", "rules"):
        raise ValueError("Choose apple or rules.")
    active = list(dict.fromkeys(s for s in statements if not NO_ISSUE.fullmatch(s)))
    labels, questions = {}, {}
    if engine == "apple" and active:
        data = local_model(active)
        if (not isinstance(data, dict) or set(data) != {"labels", "questions"}
                or not isinstance(data["labels"], list) or len(data["labels"]) != len(active)
                or any(not isinstance(k, str) or k not in LABELS for k in data["labels"])
                or not isinstance(data["questions"], dict)):
            raise ValueError("Invalid on-device labels.")
        labels = dict(zip(active, data["labels"]))
        for key, question in data["questions"].items():
            if key not in CARDS or key not in data["labels"] or not isinstance(question, str):
                raise ValueError("Unexpected draft question.")
            # Only a draft. The wiki preview must be approved before any Notion export.
            q = question.strip().strip('"“”')
            if (re.fullmatch(r"(?:What|Which|Who|How) [\w ,’'-]{8,156}\?", q)
                    and re.search(CARDS[key].pattern, q, re.I)
                    and not SENSITIVE.search(q) and not INSTRUCTION.search(q)):
                questions[key] = q
    else:
        priority = ["security"] + [key for key in CARDS if key != "security"]
        for s in active:
            labels[s] = next((key for key in priority
                              if re.search(CARDS[key].pattern, s, re.I)), "none")
    return [labels.get(s, "none") for s in statements], questions


def _feedback(item, topics, motion):
    if item is None:
        return None
    fields = {"reviewed", "topic", "strategy", "result", "stage", "wave"}
    stages = ("open", "next_step") if motion == "growth" else ("open", "qualified_quote", "signed", "accepted")
    if (not isinstance(item, dict) or set(item) != fields or item["reviewed"] is not True
            or item["topic"] not in CARDS or item["topic"] not in topics
            or item["strategy"] not in STRATEGIES or item["wave"] not in WAVES
            or item["stage"] not in stages or item["result"] not in ("pending", "cleared", "blocked")):
        raise ValueError("Check reviewed feedback, including the attributed objection and motion. "
                         "Use a reviewed correction if the model missed a topic.")
    return item


def compare(records, unreviewed=0):
    """Require two consistent, complete cohorts. This prioritizes practice, never a sale."""
    counts = Counter((r["strategy"], r["wave"], r["result"]) for r in records)
    scores = {}
    for strategy in STRATEGIES:
        scores[strategy] = {
            wave: {state: counts[strategy, wave, state] for state in ("cleared", "blocked", "pending")}
            for wave in WAVES}
    leads = []
    for wave in WAVES:
        a, b = (scores[s][wave] for s in STRATEGIES)
        n, m = sum(a.values()), sum(b.values())
        if unreviewed or min(n, m) < MIN_GROUP or a["pending"] or b["pending"]:
            return "ask", "Insufficient reviewed outcomes", scores
        gap = b["cleared"] * n - a["cleared"] * m
        leads.append(1 if gap * 5 >= n * m else -1 if gap * 5 <= -n * m else 0)
    if leads == [1, 1]:
        return "show", "Practice showing the example first", scores
    if leads == [-1, -1]:
        return "ask", "Practice asking the question first", scores
    return "ask", "Mixed results. Retain both approaches", scores


def _questions_after(units, index):
    # Only the first rep response is scored. Silence is separate from a statement.
    reply = []
    for role, sentence in units[index + 1:]:
        if role != "rep":
            if reply:
                break
            continue
        reply.append(sentence)
    if not reply:
        return "no_reply"
    return "question" if "?" in " ".join(reply) else "no_question"


def _summarize(topic, hits, results, questions):
    card = CARDS.get(topic, REVIEW)
    companies = {hit["company"] for hit in hits}
    preferred, decision, scores = compare(results, len(companies) - len(results))
    stages = Counter(r["stage"] for r in results)
    return dict(topic=topic, companies=len(companies), calls=len({h["call"] for h in hits}),
                question_gaps=len(companies - {h["company"] for h in hits if h["reply"] == "question"}),
                unreviewed=len(companies) - len(results), scores=scores, preferred=preferred, decision=decision,
                outcomes={state: sum(r["result"] == state for r in results)
                          for state in ("cleared", "blocked", "pending")},
                stages=dict(stages), draft=questions.get(topic),
                **{key: val for key, val in asdict(card).items() if key not in ("meaning", "pattern")})


def analyze(path=None, engine="rules"):
    simulated = path is None
    calls, held = load_snapshot(FIXTURES / "batch.json" if simulated else path, simulated=simulated)
    statements = [s for call in calls for role, s in call["units"] if role == "prospect"]
    predictions, questions = classify(statements, engine)
    labels = iter(predictions)
    groups, reviews, evidence = defaultdict(list), defaultdict(dict), []
    for call in calls:
        motion, company, units = call["motion"], call["company"], call["units"]
        corrections = call["corrections"]
        if not isinstance(corrections, dict):
            raise ValueError("Use statement numbers for reviewed corrections.")
        topics, changed = set(), set()
        for index, (role, _) in enumerate(units):
            if role != "prospect":
                continue
            raw = label = next(labels)
            position = str(index + 1)
            if position in corrections:
                correction = corrections[position]
                if (set(correction) != {"reviewed", "label"} or correction["reviewed"] is not True
                        or correction["label"] not in LABELS):
                    raise ValueError("Invalid correction.")
                label = correction["label"]
                changed.add(position)
            reply = _questions_after(units, index)
            trace = dict(call=call["number"], motion=motion, source=call["source"],
                         unit=index + 1, detected=raw, topic=label, reply=reply,
                         corrected=position in changed)
            evidence.append(trace)
            if label != "none":
                groups[motion, label].append(dict(trace, company=company))
                topics.add(label)
        if changed != corrections.keys():
            raise ValueError("Corrections must address a prospect statement.")
        try:
            feedback = _feedback(call["feedback"], topics, motion)
        except ValueError as error:
            raise ValueError(f"Call {call['number']}. {error}") from None
        if feedback:
            records = reviews[motion, feedback["topic"]]
            if company in records:
                raise ValueError("Keep one current reviewed result per company, motion and objection.")
            records[company] = feedback
    motions = {}
    for motion in MOTIONS:
        selected = [c for c in calls if c["motion"] == motion]
        cards = [_summarize(topic, hits, list(reviews[kind, topic].values()), questions)
                 for (kind, topic), hits in groups.items() if kind == motion]
        cards.sort(key=lambda c: (-c["companies"], -c["outcomes"]["blocked"], c["topic"]))
        motions[motion] = dict(companies=len({c["company"] for c in selected}), calls=len(selected), cards=cards)
    return dict(namespace="simulation" if simulated else "operator", engine=engine,
                held=held, motions=motions, evidence=evidence)
