"""Fictional, in-memory operator validation. No case folders or external services."""
from copy import deepcopy
import unittest

from studio.licensing import scope


def fixture(n=1):
    return dict(group=f"org-{n}", title_ref=f"title-{n}", review_ref=f"review-{n}",
                reviewed=True, metadata_permitted=True, suppressed=False,
                fit=dict(team_size=18, **dict.fromkeys(scope.REQUIRED, True),
                         **dict.fromkeys(scope.EXCLUSIONS, False)),
                coverage=dict(start="2025-01-01", end="2025-03-31", internal_issues=40,
                              linked_build_code_qa=24, original_art=12, synchronized_inputs=3),
                events={}, review_minutes=45, costs_usd_cents=dict.fromkeys(scope.COSTS, 100))


def review(*rows, **changes):
    snapshot = dict(namespace="operator", campaign=scope.CAMPAIGN, as_of="2025-06-30", records=list(rows))
    return scope.review({**snapshot, **changes})


def observed():
    row = fixture()
    row["events"] = {s:dict(on=f"2025-04-{i:02d}", review_ref=f"review-{100+i}")
                     for i, s in enumerate(scope.FUNNEL, 1)}
    row["events"]["signed"]["legal_ref"] = "legal-1"
    row["events"]["accepted_delivery"]["technical_ref"] = "technical-1"
    return row


class ScopeTests(unittest.TestCase):
    def test_annotations_are_advisory_only(self):
        row = fixture()
        before = deepcopy(row)
        result = review(row)
        self.assertEqual(row, before)
        self.assertTrue(result["human_review_only"])
        for k in ("sending_enabled", "clearance_granted", "automatic_activation"):
            self.assertFalse(result[k])
        self.assertEqual(result["totals"]["ready_for_scope_review"], 1)
        self.assertEqual(result["totals"]["scope_confirmed"], 0)
        self.assertEqual(result["awaiting_stage"], {"scope_confirmed":1})
        self.assertIsNone(result["cost_per_accepted_usd"])
        self.assertIsNone(result["hours_per_accepted"])
        rates = result["studios"][0]["coverage"]["share_of_internal"]
        self.assertEqual(rates, dict(linked_build_code_qa=.6, original_art=.3, synchronized_inputs=.075))

    def test_unknowns_and_exclusions_have_distinct_meanings(self):
        first, second = fixture(), fixture(2)
        first["fit"].update(owns_code=None, stable_team=None)
        second["fit"].update(team_size=6, asset_store_or_template=True, owns_drives=False)
        result = review(first, second)
        self.assertEqual(result["totals"]["unknown"], 1)
        self.assertEqual(result["totals"]["held"], 1)
        self.assertEqual(result["unresolved"], {"owns_code":1,"stable_team":1})
        self.assertEqual(result["failed"], {"outside_size_band":1,"asset_store_or_template":1,"owns_drives":1})
        for key in scope.REQUIRED + scope.EXCLUSIONS:
            row = fixture()
            row["fit"][key] = key in scope.EXCLUSIONS
            self.assertEqual(review(row)["totals"]["held"], 1)
            row["fit"][key] = None
            self.assertEqual(review(row)["totals"]["unknown"], 1)

    def test_one_title_window_and_nested_counts(self):
        row = fixture()
        independent = review(dict(row, coverage={**row["coverage"], "original_art":25}))
        self.assertEqual(independent["studios"][0]["coverage"]["counts"]["original_art"],25)
        for change in (dict(internal_issues=-1), dict(synchronized_inputs=True), dict(original_art=-1),
                       dict(original_art=None, synchronized_inputs=25), dict(end="2024-01-01"),
                       dict(end="2026-01-01"), dict(start=None), dict(start="2025-02-30")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                review(dict(row, coverage={**row["coverage"], **change}))
        for value in (0, None):
            row["coverage"].update(dict.fromkeys(scope.COUNTS, value))
            if value is None:
                row["coverage"].update(start=None, end=None)
            result = review(row)
            self.assertEqual(result["totals"]["ready_for_scope_review"], 1)
            self.assertEqual(set(result["studios"][0]["coverage"]["share_of_internal"].values()), {None})

    def test_independent_seller_quote_and_all_attempt_costs(self):
        delivered, quoted, unsuccessful = observed(), fixture(2), fixture(3)
        quoted["events"] = dict(scope_confirmed=dict(on="2025-03-01", review_ref="review-201"),
                                seller_quote=dict(on="2025-03-02", review_ref="review-202"))
        unsuccessful["fit"]["owns_chat"] = None
        result = review(delivered, quoted, unsuccessful, deepcopy(quoted))
        self.assertEqual(result["duplicates"], 1)
        self.assertEqual(result["totals"]["studios"], 3)
        self.assertEqual(result["totals"]["scope_confirmed"], 2)
        self.assertEqual(result["totals"]["seller_quote"], 1)
        self.assertEqual(result["totals"]["commercial_offer"], 1)
        self.assertEqual(result["totals"]["accepted_delivery"], 1)
        self.assertEqual(result["totals"]["repeat_request"], 1)
        self.assertEqual(result["awaiting_stage"], {"commercial_offer":1})
        self.assertEqual(result["hours_per_accepted"], 2.25)
        self.assertEqual(result["total_usd_cents"], 1500)
        self.assertEqual(result["cost_per_accepted_usd"], 15)
        with self.assertRaises(ValueError):
            review(quoted, dict(quoted, title_ref="title-9"))

    def test_missing_evidence_skipped_stages_dates_and_duplicates(self):
        for key in scope.FUNNEL[:-1]:
            row = observed()
            row["events"].pop(key)
            with self.assertRaises(ValueError):
                review(row)
        for stage, change in [("signed",dict(legal_ref=None)), ("signed",dict(on="2025-03-31")),
                              ("accepted_delivery",dict(technical_ref="unknown")),
                              ("commercial_offer",dict(review_ref="review-101")),
                              ("repeat_request",dict(on="2026-01-01"))]:
            row = observed()
            row["events"][stage].update(change)
            with self.assertRaises(ValueError):
                review(row)
        row = observed()
        row["events"]["seller_quote"] = dict(on="2025-04-05", review_ref="review-200")
        with self.assertRaises(ValueError):
            review(row)
        row = observed()
        row["fit"]["owns_chat"] = None
        with self.assertRaises(ValueError):
            review(row)

    def test_no_simulation_other_campaign_private_fields_or_malformed_costs(self):
        for change in (dict(namespace="simulation"), dict(namespace="public_research"),
                       dict(campaign="one-move-eval-v1"), dict(as_of="2999-01-01")):
            with self.assertRaises(ValueError):
                review(fixture(), **change)
        for change in (dict(email=""), dict(synthetic=False), dict(reviewed=1), dict(review_ref=""),
                       dict(suppressed=None), dict(metadata_permitted=False), dict(review_minutes=False),
                       dict(group="fiction-1"), dict(costs_usd_cents=dict.fromkeys(scope.COSTS, -1))):
            with self.assertRaises(ValueError):
                review(dict(fixture(), **change))
