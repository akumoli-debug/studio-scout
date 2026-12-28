"""One repeatable call-coaching cycle with a local wiki preview."""
import json
import os
from pathlib import Path
import tempfile

from . import coach, coach_wiki, review

ROOT = Path(__file__).resolve().parents[1]


def options(parser):
    parser.add_argument("--batch", type=Path, help="Complete, redacted operator snapshot. Default uses invented calls.")
    parser.add_argument("--engine", choices=["rules", "apple"], default="rules",
                        help="Use offline keyword rules or the on-device Apple language model.")
    parser.add_argument("--out", type=Path, help="Dedicated output directory. Default is under private/.")
    parser.add_argument("--notion-page", help="Explicit wiki page UUID, used to bind a preview")
    parser.add_argument("--notion-block", help="Explicit managed paragraph UUID")
    parser.add_argument("--live", action="store_true", help="Authorize one operator Notion sync only")
    parser.add_argument("--approve", help="Exact approval code from a destination-specific local preview")


def _save(path, content):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as f:
        try:
            f.write(content)
            f.close()
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def save(folder, report):
    folder = Path(folder).resolve()
    if any(folder.is_relative_to(ROOT / p) for p in ("demo", "publisher", "coach/fixtures")):
        raise ValueError("Choose a dedicated coaching directory outside the reference artifacts.")
    synthetic = report["namespace"] == "simulation"
    if not synthetic and not folder.is_relative_to(ROOT / "private"):
        raise ValueError("Keep operator reports under private/.")
    with review.lock(folder):
        path = folder / "report.json"
        files = {f.name for f in folder.iterdir()} - {".writer"}
        if files and (not path.is_file() or files - {"report.json", "Call_Coach.html", "sales_wiki.txt", ".DS_Store"}
                      or review.read(path).get("namespace") != report["namespace"]):
            raise ValueError("Use a separate empty directory or the same coach namespace.")
        template = Path(__file__).with_name("call_coach.html").read_text(encoding="utf-8")
        data = json.dumps(report, ensure_ascii=True).replace("<", r"\u003c").replace(">", r"\u003e")
        review.write(path, report)
        _save(folder / "Call_Coach.html", template.replace("__COACH_REPORT__", data))
        _save(folder / "sales_wiki.txt", coach_wiki.managed(coach_wiki.wiki(report)) + "\n")


def run(args):
    if args.live and (not args.batch or not args.approve or not args.notion_page or not args.notion_block):
        raise ValueError("Notion needs an approved operator preview, a page and a block.")
    if args.approve and not args.live:
        raise ValueError("Approval is only used with an explicit live sync.")
    if args.notion_page or args.notion_block:
        if not args.batch or not (args.notion_page and args.notion_block):
            raise ValueError("Only operator snapshots can target a page and paragraph.")
        coach_wiki.target(args.notion_page, args.notion_block)
    report = coach.analyze(args.batch, args.engine)
    folder = args.out or ROOT / "private" / ("operator-coach" if args.batch else "fictional-coach")
    save(folder, report)
    print("Operator snapshot" if args.batch else "Synthetic rehearsal", "·", report["engine"],
          "·", report["held"], "held")
    for motion, group in report["motions"].items():
        print(motion, "·", group["calls"], "calls ·", group["companies"], "companies")
        for card in group["cards"]:
            print(" ", card["companies"], "·", card["title"], "·", card["decision"])
    print(folder / "Call_Coach.html")
    print(folder / "sales_wiki.txt")
    if args.live:
        print("Notion", coach_wiki.publish(report, live=True, page=args.notion_page,
                                         block=args.notion_block, approved=args.approve))
    elif args.notion_page:
        print("Preview approval code", coach_wiki.approval(args.notion_page, args.notion_block, coach_wiki.wiki(report)))
