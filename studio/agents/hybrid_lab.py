"""Replayable, offline test of memory-assisted challenges to a fixed offer policy."""
import argparse
from pathlib import Path
import json

from . import hybrid, hybrid_trial, peer_ai, peer_lab, peer_trial

TITLES = {
    "adaptive": ("adaptive", "Original adaptive rules"),
    "partial": ("prepared", "Preparation only"),
    "tasks_only": ("tasks_only", "AI checks only"),
    "rules": ("full", "All checks · rules only"),
    "hybrid": ("hybrid", "Preparation + AI checks"),
    "reviewed": ("reviewed", "Hybrid + offer review"),
    "protected": ("protected", "All checks + AI review"),
}
WORLDS = dict(moderate="Moderate", overlap="Half overlap", flat="No extra benefit")


def jobs(history):
    return [hybrid.exercise(history, pair) for pair in peer_trial.contexts()]


def freeze(history, answers):
    """The policy only consumes model choices. Gold labels are for scoring, never selection."""
    requests = jobs(history)
    if not isinstance(answers, list) or len(answers) != len(requests):
        raise ValueError("Incomplete review recording.")
    options = {label: key for key, label in peer_trial.menu()["offer"].items()}
    checks = {label: key for key, label in hybrid.CHECKS.items()}
    policy, cases = {}, []
    for pair, request, answer in zip(peer_trial.contexts(), requests, answers, strict=True):
        choice = peer_ai._validate(request, answer)["choice"]
        policy[pair] = dict(offer=options[choice["offer"]], task=checks[choice["checks"]])
        s, b = pair
        claim, expected = hybrid.CLAIMS[pair]
        cases.append(dict(**peer_trial.situation(*pair), memory=hybrid.training_notes(history, pair),
                          label=peer_trial.calls.STUDIO[s][0] + " / " + peer_trial.calls.BUYER[b][0],
                          original=peer_trial.menu()["offer"][s], alternative=choice["offer"],
                          challenge=answer["messages"][0]["text"], checks=choice["checks"],
                          claim=claim, verdict=choice["verdict"], expected=expected))
    return policy, cases


def accuracy(cases):
    return dict(total=len(cases), correct=sum(c["verdict"] == c["expected"] for c in cases),
                flagged=sum(c["verdict"] != "Supported" for c in cases),
                unsupported=sum(c["expected"] != "Supported" for c in cases),
                false_positives=sum(c["expected"] == "Supported" != c["verdict"] for c in cases),
                missed=sum(c["expected"] != "Supported" == c["verdict"] for c in cases))


def _row(key, data):
    name, title = TITLES[key]
    return dict(id=name, title=title, empty_rate=data["empty_rate"], interval=[data["lower"], data["upper"]],
                accepted=data["accepted"], per100=data["per100_contacted"],
                hours=data["operator_hours_per_acceptance"], changes=data["offer_changes"],
                contacted=data["contacted"], signed=data["signed"], quoted=data["quoted"])


def render(report):
    results = []
    for phase, study in (("Advisory", report["confirmation"]), ("Initial", report)):
        for name, world in WORLDS.items():
            for wave in ("validation", "replication", "pooled"):
                rows = study["waves"][wave][name]
                results.append(dict(phase=phase, world=world, wave=wave.capitalize(),
                                    runs=rows["adaptive"]["runs"],
                                    arms=[_row(k, rows[k]) for k in TITLES if k in rows]))
    data = dict(results=results, cases=report["cases"], guard=report["guard"])
    template = Path(__file__).resolve().parents[2] / "agent_room" / "hybrid.html"
    page = template.read_text(encoding="utf-8")
    marker = "<!--SCOUT_JSON-->"
    if page.count(marker) != 1:
        raise ValueError("Expected one hybrid study placeholder.")
    text = json.dumps(data, allow_nan=False, ensure_ascii=False, separators=(",", ":"))
    return page.replace(marker, text.replace("<", "\\u003c"))


def run(out, runs=2000, replay=None, *, confirmation_runs=None):
    if confirmation_runs is None:
        confirmation_runs = runs
    if any(type(v) is not int or v < 2 for v in (runs, confirmation_runs)):
        raise ValueError("Require at least two batches per wave.")
    out.mkdir(parents=True, exist_ok=False)
    # Separate training seed, regenerated independently of both test waves.
    history = peer_trial.training()
    requests = jobs(history)
    if replay is None:
        responses = peer_ai.generate(requests)
    else:
        recording = peer_lab._read(replay)
        if (recording.get("namespace") != "simulation" or recording.get("version") != "hybrid-1"
                or recording.get("requests") != requests):
            raise ValueError("Recording does not match the frozen synthetic prompts.")
        responses = recording["responses"]
    policy, cases = freeze(history, responses)
    peer_lab._write(out / "recording.json", dict(namespace="simulation", version="hybrid-1",
                                                requests=requests, responses=responses))
    report = hybrid_trial.evaluate(policy, runs)
    report.update(cases=cases, guard=accuracy(cases), training_seed=history["seed"],
                  training_batches=history["runs"])
    report["below_half"] = {key: all(report["waves"][w][key]["reviewed"]["upper"] < .5
                                     for w in ("validation", "replication")) for key in WORLDS}
    confirm = hybrid_trial.evaluate(policy, confirmation_runs, confirm=True)
    confirm["below_half"] = {key: all(confirm["waves"][w][key]["protected"]["upper"] < .5
                                      for w in ("validation", "replication")) for key in WORLDS}
    confirm["assumptions"].append("After the initial test, the advisory policy retains the original "
                                  "offer and all three checks. Only review time can differ from full rules.")
    report["confirmation"] = confirm
    peer_lab._write(out / "results.json", report)
    with (out / "index.html").open("x", encoding="utf-8") as stream:
        stream.write(render(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument("--generate", action="store_true", help="Generate on this Mac with fictional inputs")
    operation.add_argument("--replay", type=Path, help="Use a saved hybrid simulation recording")
    parser.add_argument("--runs", type=int, default=2000, help="Batches per independent wave")
    parser.add_argument("--confirmation-runs", type=int, default=5000, help="Fresh batches per advisory wave")
    parser.add_argument("--out", type=Path, required=True, help="A new directory")
    args = parser.parse_args()
    report = run(args.out, args.runs, args.replay, confirmation_runs=args.confirmation_runs)
    print(json.dumps(dict(synthetic=True, initial=report["below_half"],
                          advisory=report["confirmation"]["below_half"], guard=report["guard"]), indent=2))


if __name__ == "__main__":
    main()
