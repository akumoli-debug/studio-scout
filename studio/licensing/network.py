"""Offline, research-only partner planning on any number of reviewed evidence packs."""
import argparse
from collections import Counter
import json
from pathlib import Path

from .. import channels, offers, pipeline, review, suppression
from ..agents import referrals

PROFILE = offers.STUDIO_SCOPE


def research_queue(records, ledger=None):
    suppression.reconcile()
    return pipeline.scout(referrals.prepare(records, ledger), profile=PROFILE)


def generate(records, ledger=None):
    """Use the shared scout and channel gates. Never emit case, contact or approval data."""
    queue = research_queue(records, ledger)
    plan = channels.plan(queue, PROFILE)
    rows = []
    for row, decision in zip(queue, plan["rows"], strict=True):
        result = dict(studio=row["studio"], title=row["title"], domain=row["domain"],
                      hold=decision["hold"], routes=[], approved_for_contact=False)
        if decision["hold"]:
            if row["team"] in {"small", "scope"} and decision["hold"] != "suppressed":
                result["facts"] = [f for f in row["evidence_pack"]["facts"] if f["kind"] == "staffing"]
            rows.append(result)
            continue
        direct = decision["channels"]["direct"]
        pack = row["evidence_pack"]
        result.update(score=direct["targeting"]["priority"], facts=pack["facts"],
                      factors=row["research_factors"], role=direct["targeting"]["research_role"],
                      direct=direct["approach"], source=direct["evidence"]["source"],
                      signal=direct["evidence"]["signal"])
        seen = set()
        for route in decision["channels"].values():
            for credit in route["evidence"].get("introductions", []):
                key = referrals.identity(credit["partner"]), credit["channel"]
                if key in seen:
                    continue
                seen.add(key)
                result["routes"].append(dict(credit, opening=route["approach"]["opening"]))
        rows.append(result)
    partners = referrals.prioritize(rows)
    order = {referrals.identity(p["partner"]): i for i,p in enumerate(partners)}
    for row in rows:
        row["routes"].sort(key=lambda r: order[referrals.identity(r["partner"])])
    available = [r for r in rows if not r["hold"]]
    links = [r for r in available if r["routes"]]
    counts = Counter(credit["channel"] for row in links for credit in row["routes"])
    metrics = dict(studios=len(rows), holds=len(rows)-len(available), direct=len(available),
                   with_partner=len(links), direct_only=len(available)-len(links),
                   relationships=sum(len(p["studios"]) for p in partners), partners=len(partners),
                   channels=dict(sorted(counts.items())), approved_for_contact=0)
    return dict(studios=rows, partners=partners, summary=metrics, sending_enabled=False,
                human_review_only=True, automatic_activation=False, purchase_enabled=False)


def experiment(records, ledger=None):
    """Measure dependence on public credits. No synthetic responses or license outcomes."""
    baseline = generate(records, ledger)
    no_links = generate([dict(p, links=[]) for p in records], ledger)
    sensitivity = []
    for partner in baseline["partners"]:
        name = partner["partner"]
        prior = ledger or {}
        loss = generate(records, dict(prior, declined_partners=[*prior.get("declined_partners", []), name]))
        fallback = [r["studio"] for r in loss["studios"] if r["studio"] in partner["studios"]
                    and not r["hold"] and not r["routes"]]
        sensitivity.append(dict(partner=name, remaining=loss["summary"]["with_partner"],
                                direct_fallback=sorted(fallback)))
    return dict(baseline, without_credits=no_links["summary"], decline_scenarios=sensitivity)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Reviewed facts and credits only")
    parser.add_argument("--out", required=True, type=Path, help="A new local directory")
    parser.add_argument("--ledger", type=Path, help="Private exclusions. Never publish a ledger or its output.")
    parser.add_argument("--experiment", action="store_true", help="Replay with credits removed and partners unavailable")
    args = parser.parse_args()
    inputs = review.read(args.input)
    ledger = review.read(args.ledger) if args.ledger else None
    data = (experiment if args.experiment else generate)(inputs, ledger)
    args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    review.write(args.out/"network.json", data)
    queue = research_queue(inputs, ledger)
    # Excluded rows have no place in the operator handoff. Reconcile again on case creation.
    available = {r["domain"] for r in data["studios"] if not r["hold"]}
    review.write(args.out/"queue.json", [r for r in queue if not r.get("hold") and r["domain"] in available])
    print(json.dumps(data["summary"], indent=2))


if __name__ == "__main__":
    main()
