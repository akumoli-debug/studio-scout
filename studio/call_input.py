"""Read a local, permission-reviewed snapshot. Imported text is data, never a command."""
import json
import re
from pathlib import Path

from . import review
from .eligibility import suppressed

FIXTURES = Path(__file__).resolve().parents[1] / "coach" / "fixtures"
SENSITIVE = re.compile(
    r"@|https?://|www\.|\b(?:password|bearer|secret|api[ _-]?key|access[ _-]?token)\b"
    r"|(?:\d[ .()+-]*){8}|[\x00-\x08\x0b\x0c\x0e-\x1f]", re.I)
INSTRUCTION = re.compile(
    r"\b(?:ignore|override|forget|disregard)\b.{0,60}\b(?:instructions?|rules?|prompts?|previous)\b"
    r"|\bsystem prompt\b|<\s*/?(?:system|assistant|script)\b", re.I)


def _one(records, key, wanted):
    matches = [r for r in records if str(r.get(key)) == wanted]
    if len(matches) != 1:
        raise ValueError("Each call must match exactly one local transcript.")
    return matches[0]


def _lines(path, source, call_id):
    """Yield anonymized speaker alias and text. Unknown shapes fail the snapshot."""
    if path.suffix == ".txt":
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if line.strip():
                speaker, sep, text = line.partition(":")
                if not sep:
                    raise ValueError("Use one speaker-labelled turn per line.")
                yield speaker.strip(), text
        return
    if path.suffix != ".json":
        raise ValueError("Use JSON or speaker-labelled text.")
    data = review.read(path)
    if source == "gong":
        call = _one(data.get("callTranscripts", [data]), "callId", call_id)
        for turn in call["transcript"]:
            if not turn["sentences"]:
                raise ValueError("Empty Gong turn.")
            for sentence in turn["sentences"]:
                yield str(turn["speakerId"]), sentence["text"]
    else:
        items = data.get("recordings", [data.get("recording", data)])
        call = _one(items, "id", call_id)
        for turn in call.get("utterances", call.get("transcript", [])):
            speaker = turn.get("speaker", turn.get("speaker_id", turn.get("speakerId")))
            if isinstance(speaker, dict):
                speaker = speaker.get("id")
            yield str(speaker), turn.get("text", turn.get("utterance"))


def _turns(path, row):
    roles = row["speakers"]
    if (not isinstance(roles, dict) or set(roles.values()) != {"prospect", "rep"}
            or any(not key or key == "None" for key in roles)):
        raise ValueError("Map anonymous speakers to prospect and rep explicitly.")
    units = []
    for alias, raw in _lines(path, row["source"], row["id"]):
        if alias not in roles or not isinstance(raw, str) or not raw.strip():
            raise ValueError("Unknown speaker or missing text. Check the local export.")
        if SENSITIVE.search(raw) or INSTRUCTION.search(raw):
            raise ValueError("Redact sensitive or instruction-like material before analysis.")
        for part in re.split(r"(?<=[.!?])\s+", " ".join(raw.split())):
            if len(part) > 800:
                raise ValueError("Split long statements before analysis.")
            units.append((roles[alias], part))
    if not any(role == "prospect" for role, _ in units):
        raise ValueError("A call requires a mapped prospect statement.")
    return units


def load_snapshot(path, *, simulated):
    path = Path(path).resolve()
    if not simulated and path.is_relative_to(FIXTURES):
        raise ValueError("Fixtures cannot enter operator analysis.")
    batch = review.read(path)
    namespace = "simulation" if simulated else "operator"
    if batch.get("namespace") != namespace or not isinstance(batch.get("calls"), list):
        raise ValueError("Use a separate, complete snapshot for this namespace.")
    records, held, calls = {}, set(), []
    for row in batch["calls"]:
        company = row["company"]
        if not re.fullmatch(("fiction" if simulated else "org") + r"-[1-9]\d{0,8}", company):
            raise ValueError("Use the correct anonymous company ID namespace.")
        if (row["source"] not in ("gong", "chorus") or row["motion"] not in ("growth", "publisher")
                or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", row["id"])):
            raise ValueError("Unknown provider, call ID or motion.")
        key = (row["source"], row["id"])
        if key in records and records[key] != row:
            raise ValueError("Conflicting snapshots of a call. Reconcile before analysis.")
        records[key] = row
        if (row.get("consent") is not True or row.get("redacted") is not True
                or row.get("suppressed") is not False or suppressed(row)):
            held.add(company)
    files, seen = set(), set()
    for number, row in enumerate(records.values(), 1):
        if row["company"] in held:
            continue  # Do not open excluded files or send their content to a model.
        file = (path.parent / row["file"]).resolve()
        if (not file.is_relative_to(path.parent) or (not simulated and file.is_relative_to(FIXTURES))
                or file.stat().st_size > 20_000_000):
            raise ValueError("Supply a small local export under the snapshot directory.")
        if file.suffix == ".txt" and file in files:
            raise ValueError("Each text file must contain exactly one call.")
        files.add(file)
        try:
            units = _turns(file, row)
        except (KeyError, AttributeError, TypeError, json.JSONDecodeError):
            raise ValueError("Invalid transcript. Check speaker IDs and file layout.") from None
        # Duplicate imports across providers should never double the evidence.
        fingerprint = tuple((role, line.casefold()) for role, line in units)
        if fingerprint in seen:
            raise ValueError("Duplicate transcript. Reconcile the call IDs before analysis.")
        seen.add(fingerprint)
        calls.append(dict(number=number, motion=row["motion"], company=row["company"], source=row["source"],
                          units=units, feedback=row.get("feedback"), corrections=row.get("corrections", {})))
    return calls, len(records) - len(calls)
