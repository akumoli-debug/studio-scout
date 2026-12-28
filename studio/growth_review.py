"""Local final review across acquisition, preparation, delivery and learning.

This prints an operator snapshot only. It accepts no imported metrics, never
activates changes and keeps case identifiers and raw call material out.
"""
from collections import Counter
import json

from . import buyer_field, cases, clock, funnel


def _preparation(cohort):
    counts = Counter(cohort["counts"])
    minutes = counts["logged_minutes"]
    if not (0 <= counts["confirmation_minutes"] <= counts["preparation_minutes"] <= minutes
            and 0 <= counts["gap_tasks_completed"] <= counts["gap_tasks_proposed"]
            and 0 <= counts["accepted"] <= counts["signed"] <= counts["quoted"] <= counts["assigned"]):
        raise ValueError("Reconcile the case and preparation ledgers.")
    # Elapsed work includes preparation once. A proposed gap may have been
    # superseded or closed. Never generate a retry from an outstanding count.
    summary = {key:counts[key] for key in (
        "assigned","contacted","quoted","signed","accepted","unresolved","missing_minutes",
        "coverage_checks","confirmed_matches","rejected_candidates","shared_blockers_skipped",
        "gap_tasks_proposed","gap_tasks_completed","preparation_minutes","confirmation_minutes",
        "logged_minutes")}
    return dict(**{k:cohort[k] for k in ("scope","channel","offer","method","reuse_study","design","arm")},
                **summary, other_logged_minutes=minutes-counts["preparation_minutes"],
                gap_receipts_to_reconcile=counts["gap_tasks_proposed"]-counts["gap_tasks_completed"])


def report():
    """Recompute from current local evidence. Invalid inputs withhold the combined view."""
    base = dict(namespace="operator", approved_for_contact=False, **cases.SAFE)
    issues = []
    with clock.at():
        try:
            flow = funnel.report()
            study = buyer_field.report()
            for record in (flow, study):
                if (record["namespace"]!="operator" or record["as_of"]!=clock.today().isoformat()
                        or any(record[k] is not v for k,v in cases.SAFE.items())):
                    raise ValueError("Review context mismatch.")
            summary = flow["summary"]
            if flow["problems"]:
                issues.append("case_or_package")
            if study["withheld"] or any(b["counts"].get("withheld") for b in study["batches"]):
                issues.append("evidence_or_enrollment")
            if summary["counts"]["asserted_acceptances"]:
                issues.append("unverified_delivery")
            if issues:
                return dict(base,status="reconcile",checks=issues)
            cohorts = [_preparation(c) for c in study["cohorts"]]
            if (sum(c["assigned"] for c in cohorts)>summary["assigned"]
                    or sum(c["accepted"] for c in cohorts)>summary["counts"]["accepted"]
                    or sum(c["logged_minutes"] for c in cohorts)>summary["logged_minutes"]):
                raise ValueError("Reconcile study membership and work.")
            checks = []
            for group in flow["access_learning"]["cohorts"]:
                for hint in group["checks"]:
                    checks.append(dict(scope=group["scope"],channel=group["channel"],
                                       offer=group["offer"],**hint))
            result = dict(base, as_of=flow["as_of"], status="review_only" if summary["assigned"] else "no_cases",
                          all_time=dict(assigned=summary["assigned"],counts=summary["counts"],
                                        logged_minutes=summary["logged_minutes"],
                                        missing_time_cases=summary["missing_time_cases"]),
                          study_days=study["days_from_assignment"], cohorts=cohorts, batches=study["batches"],
                          study_incomplete=study["incomplete"], route_checks=checks,
                          note="Study effort is a subset of all-time work. Keep briefs, routes and study arms separate. Review any proposed changes manually.")
            return result
        except (ValueError,KeyError,TypeError,AttributeError,IndexError,OSError):
            return dict(base,status="reconcile",checks=["local_records"])


if __name__=="__main__":
    print(json.dumps(report(),indent=2,allow_nan=False))
