"""Build local replays from invented contexts. No operator input or connectors."""
import argparse
import json
from pathlib import Path

from .conversation import _discuss


def examples():
    desk = dict(stage="outreach", channel="desk", grade="studio", pages=3, focus="budget",
                permission=True, authority="verified", coverage="linked")
    examples = [
        ("A publisher worries about files",
         "Pine Reel’s desk can discuss costs. The call coach brings up a security concern. Watch the proposed question change.",
         dict(desk, obstacle="security")),
        ("Same deal, no security concern",
         "Only the publisher feedback changes. Compare the question about costs with the first case.",
         desk),
        ("A referral without permission",
         "A contractor worked on Pine Reel’s game. The team has no record that both sides opted in to an introduction.",
         dict(stage="intake", channel="freelancer", grade="relationship", pages=2, focus="proof")),
        ("The wrong rights holder",
         "A publisher distributed the game. The authority review found no mandate to license the production data.",
         dict(stage="closed", channel="publisher", grade="relationship", authority="no_mandate")),
        ("No matching revisions",
         "The studio can discuss pricing. The inventory has no fixes linked to both a build and a QA result.",
         dict(desk, coverage="gap")),
        ("A quote awaits review",
         "The desk has supplied a quote for the confirmed scope. A person still needs to review its commercial terms.",
         dict(desk, stage="terms", coverage="confirmed", quoted=True)),
        ("Signed, awaiting verification",
         "The parties signed an inventory. The files have yet to be checked against it.",
         dict(desk, stage="verify", coverage="confirmed", quoted=True, signed=True)),
        ("The studio opts out",
         "A withdrawal stops the workflow immediately. No other agent needs the studio’s details.",
         dict(stage="suppressed")),
    ]
    return [dict(title=title, description=description, report=_discuss("simulation", **facts))
            for title, description, facts in examples]


def render():
    template = Path(__file__).resolve().parents[2] / "agent_room" / "view.html"
    page = template.read_text(encoding="utf-8")
    token = "<!--SCOUT_JSON-->"
    if page.count(token) != 1:
        raise ValueError("Expected one conversation placeholder.")
    data = json.dumps(examples(), ensure_ascii=False, separators=(",", ":"))
    return page.replace(token, data.replace("<", "\\u003c"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Fresh local directory for the offline viewer")
    args = parser.parse_args()
    page = render()
    args.out.mkdir(parents=True, exist_ok=False)
    path = args.out / "index.html"
    path.write_text(page, encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
