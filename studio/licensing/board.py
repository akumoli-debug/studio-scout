"""Rebuild the public research board from the frozen desk study, with no adapters."""
import argparse
from collections import Counter
import json
from pathlib import Path

from .__main__ import PROJECT, desk
from .reach_cards import WINDOWS
from .. import cases, channels, deals, offers, pipeline, review
from ..agents import paths

PROFILE = offers.STUDIO_SCOPE


def compare(rows, scores, labels):
    """Join retrospective outcomes only after freezing the order. Average over boundary ties."""
    eligible = [r for r in rows if not r["hold"]]
    top = eligible[:10]
    threshold = scores[top[-1]["id"]]
    above = [r for r in eligible if scores[r["id"]] > threshold]
    tied = [r for r in eligible if scores[r["id"]] == threshold]

    def metrics(key):
        def hits(group):
            return sum(labels[r["id"]][key]["found"] for r in group)
        return dict(top10=hits(top), all_eligible=hits(eligible),
                    mean_over_ties=round(hits(above) + (10 - len(above)) * hits(tied) / len(tied), 2))

    return dict(top10_ids=[r["id"] for r in top], distinct_scores=len(set(scores.values())),
                public_fixes=metrics("validation"), structured_reports=metrics("secondary"))


def build():
    """No operator inputs, call data or contact fields belong in a published board."""
    date, studied = desk()
    leads = cases.candidates(dict(namespace="offline_study", rows=studied))
    # The former planner used the generic evidence weights and fallback on every channel.
    legacy = deals.source(leads, profile=PROFILE)
    old_questions = {route["approach"]["question"] for row in legacy if not row["hold"]
                     for route in channels._briefs(row, channels.CHANNELS, None, PROFILE).values()}
    queue = pipeline.scout(leads, profile=PROFILE)
    plan = channels.plan(queue, PROFILE)
    if len(queue) != 30 or len(plan["rows"]) != 30 or plan["eligible"] != 25:
        raise ValueError("Stop and resolve changes to the frozen cohort, holds or suppression.")
    board = []
    checks = []
    for row, entry in zip(queue, plan["rows"]):
        key = row["studio"], row["title"]
        path = paths.notes()[1][key]
        if (row["id"] != path["id"] or path["source"] not in row["urls"]
                or entry["approved_for_contact"] or entry["hold"] != row["hold"]
                or bool(entry["hold"]) != (path["evidence"] == "hold")):
            raise ValueError("Resolve title, evidence, suppression or access changes before rebuilding.")
        record = {k: row[k] for k in ("id", "studio", "title", "note", "urls", "hold")}
        record.update({k: path[k] for k in ("channel", "source", "signal", "evidence", "action", "stop")})
        if not entry["hold"]:
            routes = entry["channels"]
            checks.extend(routes.values())
            supported = {k for k, v in routes.items() if v["targeting"]["priority"] is not None}
            if supported != {"direct", path["channel"]}:
                raise ValueError("Recheck the studio and alternative route evidence.")
            direct, other = routes["direct"], routes[path["channel"]]
            _, index, trigger, verification, _ = WINDOWS[row["title"]]
            record.update(access=other["approach"]["access_check"],
                          direct_access=direct["approach"]["access_check"],
                          alternate_verification=path.get("verification", verification))
            record.update(score=direct["targeting"]["priority"], factors=row["research_factors"],
                          trigger=path.get("trigger", trigger), verification=verification, timing_source=row["urls"][index],
                          direct_role=direct["targeting"]["research_role"],
                          direct=direct["approach"]["opening"], role=other["targeting"]["research_role"],
                          alternative=other["approach"]["opening"], priority=other["targeting"]["priority"])
        board.append(record)
    labels = {r["id"]: r for r in review.read(PROJECT / "licensing/run/study.json")["rows"]}
    if any((r["studio"], r["title"]) != (labels[r["id"]]["studio"], labels[r["id"]]["title"]) for r in board):
        raise ValueError("Study labels do not match the frozen titles.")
    questions = [c["approach"]["question"] for c in checks if c["approach"]["question"]]
    before = compare(legacy, {r["id"]: r["priority_score"] for r in legacy if not r["hold"]}, labels)
    after = compare(board, {r["id"]: r["score"] for r in board if not r["hold"]}, labels)
    before.update(distinct_questions=len(old_questions))
    after.update(distinct_questions=len(set(questions)), checks=len(checks), unscored=len(checks)-len(questions),
                 channels=dict(sorted(Counter(r["channel"] for r in board if r["channel"]).items())),
                 evidence=dict(sorted(Counter(r["evidence"] for r in board).items())))
    result = dict(date=date, studios=len(board), eligible=plan["eligible"], approved_for_contact=0,
                  before=before, after=after,
                  limits="Retrospective public evidence only. No response, time, license or delivery outcomes.")
    return dict(rows=board, summary=result)


def script(data):
    return "window.STUDIO_RESEARCH = " + json.dumps(data, ensure_ascii=False, indent=2).replace("<", "\\u003c") + ";\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    out = parser.parse_args().out
    data = build()
    out.mkdir(parents=True, exist_ok=False)
    (out / "research.js").write_text(script(data), encoding="utf-8")
    report = json.dumps(data["summary"], ensure_ascii=False, indent=2)
    (out / "comparison.json").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
