"""Build a static trial snapshot only from checked-in, reviewed public evidence."""
import argparse
import json
from pathlib import Path

from .network import experiment
from .. import review

ROOT = Path(__file__).resolve().parents[2]


def public_trial():
    records = review.read(ROOT / "licensing/study/new_studios.json")
    original = review.read(ROOT / "licensing/network/first_run.json")
    result = experiment(records)
    # Never publish changed results from an operator's private suppression register.
    if result["summary"] != original["summary"] or result["partners"] != original["partners"]:
        raise ValueError("Check the public cohort, holds, relationships and suppression before publication.")
    if [(r["studio"], r["title"], r["hold"]) for r in result["studios"]] != [
            (r["studio"], r["title"], r["hold"]) for r in original["studios"]]:
        raise ValueError("The frozen public cohort changed.")
    return result


def script(data):
    return "window.SCOUT_CONNECTIONS = " + json.dumps(data, ensure_ascii=False, indent=2).replace("<", "\\u003c") + ";\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    data = public_trial()
    args.out.mkdir(exist_ok=False, parents=True)
    (args.out/"connections.js").write_text(script(data),encoding="utf-8")
    review.write(args.out/"network.json",data)
    print(json.dumps(data["summary"],indent=2))
