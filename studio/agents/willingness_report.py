"""Rebuild a static, research-only report from local annotations and a separate synthetic trial."""
from collections import Counter
import json
from pathlib import Path

from .. import pipeline, review, sim
from . import discovery_trial, willingness


def audit():
    data = review.read(sim.ROOT / "willingness/public_cases.json")
    pages = willingness.screen({**data, "panels":{**data["panels"], "holdout":data["holdout"]}})
    holdout = pages.pop("holdout")
    prior = [willingness.inspect(row) for row in pipeline.scout(sim.load("studios.json"))]
    return dict(namespace="public_research", summary=pages, reviewed=data["review_date_utc"],
                existing=dict(records=len(prior), hints=dict(Counter(k for row in prior for k in row["hints"])),
                              states=dict(Counter(row["status"] for row in prior))),
                panels=data["panels"], examples=data["examples"], channels=willingness.CHANNELS,
                holdout={**data["holdout"], "counts":holdout})


def save(root, public, trial):
    root = Path(root).resolve()
    reserved = ("demo","publisher","coach","acquisition","evidence_lab","private/cases","private/state","data")
    if (public.get("namespace") != "public_research" or trial.get("namespace") != "simulation"
            or trial.get("synthetic") is not True or any(root.is_relative_to(sim.ROOT / p) for p in reserved)):
        raise ValueError("Keep this research separate from prior work and operator feedback.")
    with review.lock(root):
        if any(p.name != ".writer" for p in root.iterdir()):
            raise ValueError("Choose an empty directory for this run.")
        data = dict(audit=public, trial={k:v for k,v in trial.items() if k != "runs"})
        template = Path(__file__).with_name("willingness.html").read_text(encoding="utf-8")
        safe = json.dumps(data, allow_nan=False, ensure_ascii=True).replace("<",r"\u003c").replace(">",r"\u003e")
        review.write(root/"audit.json", public)
        review.write(root/"simulation.json", trial)
        (root/"Willingness.html").write_text(template.replace("__SCOUT_DATA__", safe), encoding="utf-8")


def run(args):
    public = audit()
    trial = discovery_trial.run(args.first, args.seeds, args.slots)
    save(args.out, public, trial)
    print("Public listings · paid source and named visuals · linked to a playable title")
    for key, counts in public["summary"].items():
        print(key, counts["listings"], counts["named_visuals"], counts["title_with_visuals"])
    print("Synthetic pilot decisions · direct fallback on ties or insufficient support", trial["decisions"]["pilot"])
    print("Fictional day-60 acceptances · direct / pilot / learned / refreshed / slots")
    for world, cells in trial["totals"].items():
        print(world, *(cells[k]["accepted"] for k in ("direct","pilot","learned","refreshed")), cells["direct"]["slots"])
    print(args.out/"Willingness.html")
