"""Invented, in-memory fixtures exercise the operator snapshot boundary only."""
from copy import deepcopy
import unittest

from studio.licensing import scope, waits


def row(group, *days, quote=None):
    history = dict(zip(scope.FUNNEL, days))
    if quote is not None:
        history["seller_quote"] = quote
    events = {stage: dict(on=f"2025-04-{day:02}", review_ref=f"review-{group * 10 + i}")
              for i, (stage, day) in enumerate(history.items(), 1)}
    if "signed" in events:
        events["signed"]["legal_ref"] = f"legal-{group}"
    if "accepted_delivery" in events:
        events["accepted_delivery"]["technical_ref"] = f"technical-{group}"
    return dict(group=f"org-{group}", title_ref=f"title-{group}", review_ref=f"review-{group * 10}",
                reviewed=True, metadata_permitted=True, suppressed=False,
                fit=dict(team_size=50, **dict.fromkeys(scope.REQUIRED, True),
                         **dict.fromkeys(scope.EXCLUSIONS, False)),
                coverage=dict.fromkeys(("start", "end", *scope.COUNTS)),
                events=events, review_minutes=25, costs_usd_cents=dict.fromkeys(scope.COSTS, 100))


def snapshot(*records):
    return dict(namespace="operator", campaign=scope.CAMPAIGN, as_of="2025-05-01", records=list(records))


class WaitsTests(unittest.TestCase):
    def test_completed_ages_and_parallel_quote_are_separate(self):
        data = snapshot(row(1, 1, 1, 3, 6, quote=2), row(2, 2, 3, 10, 20),
                        row(3, 2, 20, quote=5), row(4, 2, 11), row(5, 30), row(6, 1, 2, 3))
        data["records"].append(deepcopy(data["records"][0]))
        before = deepcopy(data)
        result = waits.review(data)
        self.assertEqual(data, before)
        self.assertEqual((result["groups"], result["duplicates"]), (6, 1))
        intervals = result["intervals"]
        self.assertEqual(intervals["scope_confirmed_to_commercial_offer"]["median_days"], 1)
        self.assertEqual(intervals["scope_confirmed_to_commercial_offer"]["median_age_days"], 1)
        self.assertEqual(intervals["commercial_offer_to_signed"],
                         dict(completed=3, median_days=2, missing_endpoint=2,
                              median_age_days=15.5, max_age_days=20))
        self.assertEqual(intervals["signed_to_accepted_delivery"]["median_days"], 6.5)
        self.assertEqual(intervals["signed_to_accepted_delivery"]["max_age_days"], 28)
        self.assertEqual(result["scope_to_acceptance"]["median_days"], 11.5)
        self.assertEqual(result["seller_quote_to_signed"],
                         dict(completed=1, median_days=1, missing_endpoint=1,
                              median_age_days=26, max_age_days=26))
        for token in ("org-", "title-", "review-", "legal-", "technical-"):
            self.assertNotIn(token, str(result))
        self.assertTrue(result["human_review_only"])
        for field in ("sending_enabled", "clearance_granted", "automatic_activation"):
            self.assertFalse(result[field])

    def test_missing_start_has_no_clock_and_same_day_is_zero(self):
        held = row(1)
        held["fit"]["team_size"] = 4
        empty = dict(completed=0, median_days=None, missing_endpoint=0,
                     median_age_days=None, max_age_days=None)
        for data in (snapshot(), snapshot(held, row(2))):
            result = waits.review(data)
            for interval in result["intervals"].values():
                self.assertEqual(interval, empty)
        result = waits.review(snapshot(row(1, 1, 1, 1, 1)))
        self.assertEqual(result["scope_to_acceptance"]["median_days"], 0)
        self.assertEqual(result["seller_quote_to_signed"], empty)

    def test_scope_checks_apply_before_aggregation(self):
        for data in (dict(snapshot(), namespace="simulation"), dict(snapshot(), namespace="public_research"),
                     snapshot(row(1, 1), row(1, 2)), snapshot(row(1, 5, 3)),
                     snapshot(dict(row(1), suppressed=True)), snapshot(dict(row(1), reviewed=False)),
                     snapshot(dict(row(1), metadata_permitted=False)), snapshot(dict(row(1), note="extra"))):
            with self.assertRaises(ValueError):
                waits.review(data)
