"""Generate or replay the paired commercial experiment in a fresh offline directory."""
import argparse
import json
from pathlib import Path

from . import peer_ai as ai, peer_trial as trial


def example():
    """Standalone rehearsal of a longer case discussion. Excluded from all scores."""
    facts = dict(channel="desk", stage="outreach", authority="pending", coverage="unknown",
                 focus="budget", obstacle="security", kinds=["code", "art"],
                 permission=True, quoted=False, signed=False)
    counts = dict(reviewed=3, quoted=2, signed=2, accepted=1)
    peers = dict(channels={"desk": counts}, topics={"budget": counts}, approaches={"standard": counts})
    # Preserve the wording the on-device model saw in the original v1 recording.
    job = ai._case_job(facts, peers)
    job["context"] = job["context"].replace("with the same product profile.", "with the same offer.")
    return job


def jobs(history):
    for context in trial.contexts():
        situation = trial.situation(*context)
        for note in ("", trial.lessons(history, *context)):
            yield ai.study_job(situation, trial.menu(), note)
    yield example()


def _write(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def _read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Use a regular local replay file.")
    return json.loads(path.read_text(encoding="utf-8"))


def _labels(arm):
    return {k: options[a] for (k, options), a in zip(trial.menu().items(), arm, strict=True)}


def _arm(choice):
    return tuple(next(k for k, label in options.items() if label == choice[axis])
                 for axis, options in trial.menu().items())


def score(history, answers, runs):
    """Validate all messages and lock the action table before sampling any future draws."""
    requests = list(jobs(history))
    if not isinstance(answers, list) or len(answers) != len(requests):
        raise ValueError("Supply both model conditions for every context and the separate case example.")
    for job, response in zip(requests, answers, strict=True):
        ai._validate(job, response)
    scenarios = []
    old = trial._freeze({})["adaptive"]
    policies = dict(cold={}, memory={}, lookup={})
    for i, pair in enumerate(trial.contexts()):
        s, b = pair
        cold, warm = answers[2*i:2*i+2]
        policies["cold"][pair] = _arm(cold["choice"])
        policies["memory"][pair] = _arm(warm["choice"])
        policies["lookup"][pair] = tuple(trial.best_observed(history, s, b).values())
        scenarios.append(dict(**trial.situation(s, b), studio_label=trial.calls.STUDIO[s][0],
                              buyer_label=trial.calls.BUYER[b][0], lesson=trial.lessons(history, s, b),
                              original=_labels(old[pair]), cold=cold, memory=warm))
    results = trial.evaluate(policies, runs)
    results["memory_changes"] = sum(policies["cold"][p] != policies["memory"][p] for p in old)
    results["contexts"] = len(old)
    results["training_runs"] = history["runs"]
    results["training_seed"] = history["seed"]
    results["selector"] = "Two on-device free-form turns followed by one constrained model selection per context."
    return dict(scenarios=scenarios, results=results,
                example=ai.transcript(requests[-1], answers[-1]["messages"]))


def render(data):
    template = Path(__file__).resolve().parents[2] / "agent_room" / "compare.html"
    page = template.read_text(encoding="utf-8")
    token = "<!--SCOUT_JSON-->"
    if page.count(token) != 1:
        raise ValueError("Expected one simulation placeholder.")
    contents = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return page.replace(token, contents.replace("<", "\\u003c"))


def run(out, runs=1000, replay=None):
    out.mkdir(parents=True, exist_ok=False)
    _write(out / "history.json", trial.training())
    # Reopen the durable observations. Neither live cases nor held-out data enter the prompts.
    history = _read(out / "history.json")
    requests = list(jobs(history))
    if replay is None:
        answers = ai.generate(requests)
    else:
        recorded = _read(replay)
        if (recorded.get("namespace") != "simulation" or recorded.get("version") != 1
                or recorded.get("requests") != requests):
            raise ValueError("This recording does not match the synthetic prompts and training wave.")
        answers = recorded["responses"]
    data = score(history, answers, runs)
    _write(out / "recording.json", dict(namespace="simulation", version=1,
                                         requests=requests, responses=answers))
    _write(out / "results.json", data["results"])
    with (out / "index.html").open("x", encoding="utf-8") as stream:
        stream.write(render(data))
    return data["results"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument("--generate", action="store_true", help="Run the Mac's on-device model on fictional inputs")
    operation.add_argument("--replay", type=Path, help="Replay a saved simulation recording without a model")
    parser.add_argument("--out", type=Path, required=True, help="New local directory")
    parser.add_argument("--runs", type=int, default=1000)
    args = parser.parse_args()
    if args.runs < 2:
        parser.error("Choose at least two evaluation batches.")
    report = run(args.out, args.runs, args.replay)
    print(json.dumps(report["worlds"]["base"], indent=2))


if __name__ == "__main__":
    main()
