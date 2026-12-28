"""Replay one current, complete outcomes snapshot per policy. No implicit writes or watchers."""
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path

from .. import publishers, review
from . import calls, targeting, evidence, approach

AGENTS = {"targeting": (targeting.VERSION, "lead"),
          "evidence": (evidence.VERSION, "pair"),
          "approach": (approach.VERSION, "style")}
ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Guidance:
    context: calls.Context
    enabled: frozenset
    preview: bool = False
    actions: dict | None = None

    def __post_init__(self):
        if self.actions is not None:
            from .choices import validate
            validate(self.actions)
            if not self.context.focus:
                raise ValueError("Expanded choices need a reviewed growth blocker.")

    def topic(self, agent):
        return self.context.focus if agent in self.enabled else None


def versions(context, model):
    result = {}
    for agent, (version, key) in AGENTS.items():
        action = approach.question(context) if agent == "approach" else context.focus
        spec = [version, publishers.OFFER, action, model[key], context.simulated]
        tag = hashlib.sha256(json.dumps(spec, sort_keys=True, allow_nan=False).encode()).hexdigest()[:16]
        result[agent] = version + "-" + tag
    return result


def coordinate(context, model, feedback=None, preview=None):
    """Recompute from originals so reversals and removals have effect without replay amplification."""
    namespace = "simulation" if context.simulated else "operator"
    ids = versions(context, model)
    rows, seen, skipped, paused = {k: [] for k in AGENTS}, {}, dict.fromkeys(AGENTS, 0), []
    if feedback is not None:
        if (set(feedback) != {"namespace", "paused", "experiments"} or feedback["namespace"] != namespace
                or not isinstance(feedback["experiments"], list) or not isinstance(feedback["paused"], list)
                or not set(feedback["paused"]) <= AGENTS.keys()):
            raise ValueError("Use a separate, complete feedback snapshot for these agents.")
        paused = feedback["paused"]
        for trial in feedback["experiments"]:
            if (set(trial) != {"agent", "version", "rows"} or trial["agent"] not in AGENTS
                    or not isinstance(trial["rows"], list) or not isinstance(trial["version"], str)):
                raise ValueError("Each publisher trial must have one agent, version and list of observations.")
            agent = trial["agent"]
            for row in trial["rows"]:
                publishers.validate(row, context.simulated, publishers.COMPARISONS["guidance"])
                stamp = (agent, trial["version"], row)
                if seen.setdefault(row["group"], stamp) != stamp:
                    raise ValueError("A publisher may appear only once across experiments, arms and versions.")
                if trial["version"] == ids[agent]:
                    rows[agent].append(row)
                else:
                    skipped[agent] += 1
    active, reports = set(), {}
    for name in AGENTS:
        audit = (publishers.replay(rows[name], simulated=True, comparison="guidance") if context.simulated
                 else publishers.advisory(rows[name], comparison="guidance"))
        if name in paused:
            decision = "paused"
        elif not context.focus:
            decision = "no reviewed growth blocker"
        elif not context.simulated and rows[name]:
            decision = "asserted only. Use linked case receipts for learning"
        elif audit["research"] == "guided":
            active.add(name)
            decision = "guided"
        elif audit["research"] == "standard":
            decision = "standard confirmed"
        else:
            decision = "standard pending evidence"
        reports[name] = dict(version=ids[name], decision=decision, stale_rows=skipped[name],
                             waves=audit["history"], results=audit["by_arm"], blockers=audit["blockers"])
    if preview:
        if preview not in AGENTS or preview in paused or not context.focus:
            raise ValueError("Select one available agent with a reviewed hypothesis.")
        active = {preview}  # One factor changes. All others use their standard decisions.
    report = dict(namespace=namespace, growth=asdict(context.growth) if context.growth else None,
                  publisher=asdict(context.publisher) if context.publisher else None,
                  proposed_question=approach.question(context), agents=reports,
                  enabled=sorted(active), preview=preview)
    return Guidance(context, frozenset(active), bool(preview)), report


def load(model, coach_file=None, feedback_file=None, preview=None):
    simulated = coach_file is None
    if simulated:
        if feedback_file:
            raise ValueError("The built-in demonstration cannot use operator feedback.")
        coach_file = ROOT / "coach/preview/report.json"
    report = review.read(coach_file)
    context = calls.extract(report, simulated=simulated)
    feedback = review.read(feedback_file) if feedback_file else None
    return coordinate(context, model, feedback, preview)
