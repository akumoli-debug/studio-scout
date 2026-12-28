"""Build the portable experiment with aggregate source coverage and an inert approval rehearsal."""
from collections import Counter
import json
from pathlib import Path
from .. import review, sim
from . import arena, signals


def save(root, result):
    root = Path(root).resolve()
    if (result.get("namespace") != "simulation" or result.get("synthetic") is not True
            or any(root.is_relative_to(sim.ROOT / p) for p in ("demo","publisher","coach","acquisition","private/cases"))):
        raise ValueError("Keep the synthetic lab separate from all existing artifacts and case records.")
    with review.lock(root):
        if any(p.name != ".writer" for p in root.iterdir()):
            raise ValueError("Choose a fresh directory for this RL run.")
        data = {k:v for k,v in result.items() if k != "runs"}
        data["observed"] = sum(r["observed"] for r in result["runs"])
        data["signals"] = signals.audit(sim.load("studios.json"))
        data["selections"] = {topic:{a:dict(Counter(r["policy"][topic][a] for r in result["runs"]))
                                      for a in arena.AGENTS} for topic in arena.TOPICS}
        text = Path(__file__).with_name("rl_lab.html").read_text(encoding="utf-8")
        encoded = json.dumps(data, ensure_ascii=True).replace("<", r"\u003c").replace(">", r"\u003e")
        review.write(root / "simulation.json", result)
        review.write(root / "coverage.json", data["signals"])
        (root / "Evidence_Lab.html").write_text(text.replace("__RL_DATA__", encoded), encoding="utf-8")


def run(args):
    result = arena.run(args.first, args.seeds, args.cycles, args.slots)
    save(args.out, result)
    print("Fictional RL results · no real contact, approvals or purchases")
    for name, trial in result["worlds"].items():
        t = trial["totals"]
        print(name, "·", t["standard"]["accepted"], "standard ·", t["learned"]["accepted"],
              "learned ·", t["standard"]["slots"], "test slots")
    print(args.out / "Evidence_Lab.html")
