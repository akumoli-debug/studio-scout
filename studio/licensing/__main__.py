"""Rebuild the local study or print an advisory summary. No external services."""
import argparse
import json
from pathlib import Path

from . import agents, arena, scope
from .. import ferry_audit, review

PROJECT = Path(__file__).resolve().parents[2]
STUDY = PROJECT / "licensing/study"


def desk(coaching=agents.Coach()):
    prior = "\n".join((PROJECT/path).read_text(encoding="utf-8") for path in
                       ("data/studios.json","willingness/run/audit.json","publisher_screen/research.json"))
    frame = agents.discover(review.read(STUDY/"frame.json"), prior.casefold())
    if len(frame) != 30:
        raise ValueError("The frozen study contains exactly 30 rows.")
    evidence = review.read(STUDY/"evidence.json")
    return evidence["as_of"], agents.research(frame,evidence,coaching)


def growth_preview(aggregate):
    # Keep this separate from measured results. No names or call excerpts from the
    # aggregate are copied into the study, web report, operator feedback or simulator.
    coaching = agents.Coach.reviewed(aggregate)
    _, before = desk()
    _, after = desk(coaching)
    original = {c["id"]:c for c in before}
    return dict(namespace="review_preview", automatic_activation=False, sending_enabled=False,
                approved_for_contact=False, buyer_blocker=coaching.focus, supplier_blocker=coaching.obstacle,
                proposed=[dict(id=c["id"],old_position=original[c["id"]]["rank"], position=c["rank"],
                               role=c["role"], question=c["question"]) for c in after if c["rank"]])


def encode(data):
    return json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",",":"))


def build(folder, first=41, seeds=20, cycles=arena.CYCLES):
    dest = Path(folder).resolve()
    if dest.exists() or (dest.is_relative_to(PROJECT) and not dest.is_relative_to(PROJECT/"licensing")):
        raise ValueError("Choose a new study directory under licensing/ or a fresh temporary folder.")
    if dest.is_relative_to(STUDY):
        raise ValueError("Keep the study inputs separate.")
    as_of, rows = desk()
    profiles = arena.profiles(rows)  # strip identifiers before even reading validation labels
    primary = agents.adjudicate(rows,review.read(STUDY/"holdout.json"),"validation")
    secondary = agents.adjudicate(rows,review.read(STUDY/"secondary.json"),"secondary")
    sim, audit = arena.run(profiles,first,seeds,cycles)
    report = dict(namespace="offline_study", date=as_of, rows=rows, comparison=primary,
                  secondary=secondary, simulation=sim, sending_enabled=False, automatic_activation=False)
    encoded = encode(report)
    template = Path(__file__).with_name("report.html").read_text(encoding="utf-8")
    if template.count("__STUDY_DATA__") != 1:
        raise ValueError("Invalid report template.")
    page = template.replace("__STUDY_DATA__", encoded.replace("<","\\u003c"))
    dest.mkdir(parents=True, exist_ok=False)
    (dest/"Study.html").write_text(page,encoding="utf-8")
    (dest/"study.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
                                   encoding="utf-8")
    (dest/"learning.json").write_text(encode(dict(namespace="simulation",synthetic=True,runs=audit))+"\n",
                                     encoding="utf-8")
    receipt = ferry_audit.build(dest/"ferry")
    if receipt["status"] != "verified":
        raise ValueError("Inspect the fictional regression exercise.")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out",type=Path,help="Fresh output folder. Example: licensing/replay")
    mode.add_argument("--scope",type=Path,help="Print an advisory summary of an authorized, reviewed snapshot")
    mode.add_argument("--coach",type=Path,help="Preview new priorities from an authorized aggregate call report")
    mode.add_argument("--freelancers",type=Path,
                      help="Review anonymous freelancer roles and holds without creating a draft")
    mode.add_argument("--freelancer-trial",type=Path,
                      help="Compare fictional freelancer and direct routes in a fresh local folder")
    parser.add_argument("--studio-register",type=Path,
                        help="With --freelancers, reuse a current anonymous studio scope ledger")
    parser.add_argument("--runs",type=int,default=1000,help="Repeated batches for --freelancer-trial")
    parser.add_argument("--first",type=int,default=41)
    parser.add_argument("--seeds",type=int,default=20)
    parser.add_argument("--cycles",type=int,default=arena.CYCLES)
    args = parser.parse_args()
    if args.studio_register and not args.freelancers:
        parser.error("--studio-register requires --freelancers")
    if args.scope:
        register = review.read(args.scope)
        result = scope.review(register, campaign=register.get("campaign") if isinstance(register, dict) else None)
        print(encode(result))
        if result["problems"] or result["excluded"]:
            raise SystemExit(1)
    elif args.coach:
        print(encode(growth_preview(review.read(args.coach))))
    elif args.freelancers:
        from . import freelancers
        snapshot = freelancers.loads(args.freelancers.read_text(encoding="utf-8-sig"))
        ledger = freelancers.loads(args.studio_register.read_text(encoding="utf-8-sig")) if args.studio_register else None
        print(encode(freelancers.review(snapshot, studio_register=ledger)))
    elif args.freelancer_trial:
        from .freelancer_trial import build as trial
        trial(args.freelancer_trial, args.first, args.runs)
        print("Simulated outcomes only. No contact, payment or license.")
        print(args.freelancer_trial/"Freelancers.html")
    else:
        report = build(args.out,args.first,args.seeds,args.cycles)
        print("Public desk checks. Authorization and willingness unverified.")
        print("Visual defect", report["comparison"])
        print("Reporting guidance (exploratory)", report["secondary"])
        print("Synthetic acceptances only")
        for row in report["simulation"]["worlds"]:
            print(row["name"],{n:s["accepted"] for n,s in row["policies"].items()})
        print(args.out/"Study.html")


if __name__=="__main__":
    main()
