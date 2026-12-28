"""Independent read-only audit. Run python3 -B -m licensing_review.recheck from project root.

Only the temporary fixture from tests/test_rl.py receives fictional records.
No existing operator records, providers, messaging systems or exports are used.
"""
from collections import Counter
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path
from runpy import run_path
from unittest.mock import patch
import re

from publisher_screen.build import rank
from studio import checkpoints, learning, pipeline, publishers, review
from studio.agents import discovery_trial as trial, willingness

ROOT = Path(__file__).resolve().parents[1]


def shortlist():
    data = rank(review.read(ROOT / "publisher_screen/research.json"))
    for field in ("sites", "selected", "covered", "excerpts", "paired"):
        print(field, sum(row[field] for row in data["groups"]))
    grades = [row["points"] for row in data["candidates"]]
    print("Curated rows / AI / named pair / both", len(grades),
          sum(r[0] > 0 for r in grades), sum(r[4] for r in grades),
          sum(r[0] > 0 and r[4] == 1 for r in grades))


def channels():
    sim = review.read(ROOT / "willingness/run/simulation.json")
    if not sim["synthetic"]:
        raise ValueError("Requires the saved fictional run.")
    runs = sim["runs"]
    saved = [r["pilot"] for r in runs]
    reverse = {k: trial.CHANNELS[k] for k in ("direct", *reversed(trial.ALTERNATIVES))}

    def play():
        return [trial.train(r["seed"], r["special"], "aligned",
                            cycles=trial.PILOT_CYCLES, size=trial.PILOT_BATCH) for r in runs]

    original = play()
    with patch.object(trial, "CHANNELS", reverse):
        other = play()
    print("Synthetic pilots", len(runs), "observed arms per run",
          dict(Counter(sum(n > 0 for n in r["observed"].values()) for r in original)))
    for label, results in [("Historical", saved), ("Revised", original), ("Reversed alternatives", other)]:
        print(label, dict(Counter(r["choice"] for r in results)),
              "choices without resolved observations",
              sum(not r["observed"].get(r["choice"]) for r in results))
    print("Changed choices", sum(a["choice"] != b["choice"] for a, b in zip(original, other)))
    print("Revised decisions", dict(Counter(r["decision"] for r in original)))
    if original != other or any(not r["observed"].get(r["choice"]) for r in original):
        raise AssertionError("Check channel order and missing credit.")
    for world, totals in sim["totals"].items():
        print("Saved synthetic", world, "quotes / acceptances",
              {k: (totals[k]["quoted"], totals[k]["accepted"]) for k in ("direct", "learned")})
    print("Minimum companies for two fully observed waves", 2 * 2 * publishers.MIN_PAIRS)


@contextmanager
def isolated():
    # Fixture installs network, provider, subprocess and export guards before any probe.
    case = run_path(str(ROOT / "tests/test_rl.py"))["Checkpoints"]()
    try:
        case.setUp()
        if not checkpoints.ROOT.resolve().is_relative_to(case.root.resolve()):
            raise RuntimeError("Fixture isolation required.")
        yield case
    finally:
        case.doCleanups()


def probe(label, *, row=None, manifest=None, age=False):
    with isolated() as c:
        c.write("prospect", dict(c.row, **(row or {})))
        c.write("manifest", dict(c.manifest, **(manifest or {})))
        snapshots = []
        for step in checkpoints.STEPS:
            try:
                receipt = c.approve(step)  # fictional fixture only
            except ValueError:
                print(label, "blocked at", step)
                return
            if receipt["sending_enabled"] or receipt["purchase_enabled"]:
                raise RuntimeError("Requires inert checkpoints.")
            snapshots.append((c.folder / "preview.json").read_bytes())
        result = checkpoints.lessons()
        accepted = sum(arm["accepted"] for p in result["proposals"] for arm in p["samples"].values())
        print(label, "accepted credits after fictional reviews", accepted)
        if age:
            print("Distinct previews across three steps", len(set(snapshots)))

            class Later(date):
                @classmethod
                def today(cls):
                    return date.today() + timedelta(days=91)

            with patch("studio.outreach.date", Later):
                later = checkpoints.lessons()
                print("Held cases before / after 91 days", len(result["held"]), len(later["held"]),
                      "stale for new use", len(later["stale"]))


def controls():
    with isolated() as c:
        for flag in ("do_not_contact", "opt_out", "external_opt_out", "suppressed"):
            row = dict(c.row, **{flag: True})
            print(flag, "discovery", willingness.inspect(row)["status"], "legacy",
                  pipeline.research(row, learning.policy(), mode="business")["status"])
    probe("Unchanged", age=True)
    probe("Opt-out", row={"opt_out": True})
    probe("Unrelated recipient", manifest={"recipient": "Other Fictional Laboratory"})
    with isolated() as c:
        outputs = []
        for arm in ("standard", "guided"):
            c.write("case", dict(c.case, arm=arm, agent="evidence", candidate="strong"))
            c.check()
            outputs.append(review.read(c.folder / "preview.json"))
        print("Changed evidence or copy in one-pair test",
              any(outputs[0][k] != outputs[1][k] for k in ("sources", "subject", "body")),
              "distinct exposure", outputs[1]["different_output"])


def ferry():
    # Algebraic check of the displayed scoring rule. No browser or game is run.
    html = (ROOT / "publisher/Docking_Test.html").read_text(encoding="utf-8")
    if "path[layout.ticks]+a.left+51" not in html or "pic.width=left+51+right" not in html:
        raise ValueError("Reinspect the current scorer.")
    pier = int(re.search(r"pier:(\d+)", html)[1])
    exports = re.findall(r"frame\((\d+),(\d+)\)", html)
    if len(exports) != 3:
        raise ValueError("Reinspect the current exports.")
    for lpad, rpad in exports:
        left = int(lpad)
        x = pier - left - 51
        print("Padding", lpad, rpad, "shortcut gap", pier - (x + left + 51))


if __name__ == "__main__":
    shortlist()
    channels()
    controls()
    ferry()
