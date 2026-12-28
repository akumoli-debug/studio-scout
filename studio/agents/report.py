"""Save an isolated offline audit and a standalone, interactive report."""
from pathlib import Path
import json
from .. import learning, pipeline, review
from . import coordinator, experiment, market


def example(context):
    rows = []
    for name, catalog in (("Copper Quay", True), ("Bay Table", False)):
        url = "https://" + name.lower().replace(" ", "") + ".example/business"
        label = "Source code and original art" + (" catalog" if catalog else " with a regression replay")
        rows.append(dict(studio=name, publisher=name, game="Tide Marker", role="Licensing", contact=url,
                         route="catalog" if catalog else "direct", source_contact=url,
                         sources=[dict(url=url, label=label)]))
    changes = {}
    for agent in (None, *coordinator.AGENTS):
        plan = coordinator.Guidance(context, frozenset([agent]) if agent else frozenset(), True)
        ranking = pipeline.scout(rows, guidance=plan)
        draft = pipeline.research(market.example(), learning.policy(), guidance=plan)
        if draft["status"] != "draft":
            raise ValueError("The synthetic example failed its fixed checks.")
        changes[agent or "standard"] = dict(
            order=[dict(studio=row["studio"], score=row["priority_score"]) for row in ranking],
            sources=[e["text"] for e in draft["evidence"]],
            question=next(line for line in draft["body"].splitlines() if "?" in line))
    return changes


def save(root, data):
    if data.get("namespace") != "simulation" or data.get("synthetic") is not True:
        raise ValueError("This report accepts synthetic experiments only.")
    root = Path(root).resolve()
    if any(root.is_relative_to(coordinator.ROOT / p) for p in ("demo", "publisher", "coach")):
        raise ValueError("Keep the existing demos intact. Select a fresh directory.")
    with review.lock(root):
        if any(f.name != ".writer" for f in root.iterdir()):
            raise ValueError("Select an empty output directory.")
        context = coordinator.load(learning.policy())[0].context
        display = {k: v for k, v in data.items() if k != "runs"}
        display["example"] = example(context)
        encoded = json.dumps(display, ensure_ascii=True).replace("<", r"\u003c").replace(">", r"\u003e")
        template = Path(__file__).with_name("acquisition.html").read_text(encoding="utf-8")
        review.write(root / "results.json", data)
        (root / "Acquisition.html").write_text(template.replace("__EXPERIMENT__", encoded), encoding="utf-8")


def run(args):
    result = experiment.run(args.first, args.seeds, args.pairs, args.slots)
    save(args.out, result)
    print(f"Synthetic acquisition comparison · {args.seeds} seeds · {args.pairs} pairs per agent per wave")
    for name, world in result["worlds"].items():
        a, b = (world["funnels"][k] for k in ("independent", "connected"))
        print(f"{name} · {a['accepted']} → {b['accepted']} of {b['companies']} accepted "
              f"({b['difference_pp']:+.2f} pp) · {b['qualified_quotes']} quotes · {b['signed']} signed")
    print("Separate later cohort", result["followup"])
    print(args.out / "Acquisition.html")
