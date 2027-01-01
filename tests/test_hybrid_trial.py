"""Offline replay, fixed assignments, explicit labor and no opportunistic retries."""
from dataclasses import replace
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from studio import checkpoints
from studio.agents import hybrid_trial as trial


def policies(task=trial.buyer.FULL):
    return {(s, b): dict(offer="timing" if s == "authority" else "authority", task=task)
            for s, b in trial.peer_trial.contexts()}


class HybridTrial(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for guard in (patch.object(checkpoints, "ROOT", Path(temp.name) / "cases"),
                      patch("socket.socket.connect", side_effect=AssertionError("No network"))):
            guard.start()
            self.addCleanup(guard.stop)
        _, _, self.pool, self.methods = trial.holder_trial.frame()

    def batch(self, index):
        return trial.buyer.batch(self.pool, self.methods, trial.SEEDS["validation"], index)

    def test_table_is_frozen_before_any_draw_and_cannot_set_price_or_skip_gates(self):
        self.assertEqual(set(trial.TASKS), {"scope_quote", "scope_buyer", "quote_buyer", "scope_quote_buyer"})
        self.assertEqual(len(set(trial.SEEDS.values())), 2)
        self.assertTrue(set(trial.SEEDS.values()).isdisjoint({41, trial.peer_trial.TRAIN_SEED,
                                                              trial.peer_trial.TEST_SEED}))
        valid = policies()
        first = next(iter(valid))
        with patch.object(trial.buyer, "batch", side_effect=AssertionError("No samples yet")):
            for bad in ({}, policies("buyer"), policies("control"),
                        {**valid, first: dict(offer="timing", task="scope_quote", price="high")},
                        {**valid, first: dict(offer="invented", task="scope_quote")}):
                with self.assertRaises(ValueError):
                    trial.evaluate(bad, 5)
            frozen = trial._freeze(valid)
            valid[first]["task"] = "control"
            self.assertEqual(frozen[first][1], trial.buyer.FULL)

    def test_legacy_and_partial_match_original_simulator_on_identical_indication_draws(self):
        runs = 40
        data = [self.batch(i) for i in range(runs)]
        batches = [replace(batch, calls=tuple(e.call for e in cases)) for batch, cases in data]
        report = trial.evaluate(policies(), runs)
        moderate = report["waves"]["validation"]["moderate"]
        for arm, kwargs in (("adaptive", {}), ("partial", dict(alternatives=trial.buyer.PARTIAL, ask_fee=True))):
            stats, _ = trial.commercial_trial.evaluate(
                batches, trial.buyer.BASE, lambda s, b: (s, s, "fixed"), **kwargs)
            for key in (*trial.commercial_trial.STAGES, "empty", "minutes", "contacted"):
                self.assertEqual(moderate[arm][key], stats[key], (arm, key))
        for name in ("moderate", "overlap"):
            world = trial.WORLDS[name]
            rules = report["waves"]["validation"][name]["rules"]
            totals = trial.buyer_trial.Totals()
            for batch, cases in data:
                totals.add(batch, cases, trial.buyer.FULL, world)
            for key in (*trial.commercial_trial.STAGES, "minutes", "contacted"):
                self.assertEqual(rules[key], totals.counts[key])

    def test_variant_timing_matches_original_equations_and_charges_only_reached_work(self):
        for i in range(20):
            _, cases = self.batch(i)
            for e in cases:
                s = e.call.obstacle
                original = trial.market.decide(e.call, (s, s, "fixed"), trial.buyer.BASE)
                fixed = trial._fixed(e, original)
                for world in trial.WORLDS.values():
                    for task in trial.TASKS:
                        same = trial._custom_schedule(e, task, world, s, partial=True)
                        self.assertEqual(same, trial.buyer.decide(e, task, world))
                        baseline = trial._custom_schedule(fixed, "control", world, s, partial=False)
                        self.assertEqual(baseline, original)

    def test_fresh_confirmation_never_credits_flags_as_accepted_deliveries(self):
        self.assertTrue(set(trial.CONFIRMATION_SEEDS.values()).isdisjoint(
            {*trial.SEEDS.values(), 41, trial.peer_trial.TRAIN_SEED, trial.peer_trial.TEST_SEED}))
        result = trial.evaluate(policies("quote_buyer"), 45, confirm=True)
        self.assertEqual(result["seeds"], trial.CONFIRMATION_SEEDS)
        for worlds in result["waves"].values():
            for arms in worlds.values():
                review = arms["protected"]
                self.assertGreater(review["offer_challenges"], 0)
                self.assertEqual(review["offer_changes"], 0)
                self.assertEqual(review["vs"]["rules"]["paired_empty_mc95"], [0, 0])
                for metric in (*trial.commercial_trial.STAGES, "empty", "contacted"):
                    self.assertEqual(review[metric], arms["rules"][metric])
                self.assertEqual(review["minutes"]-arms["rules"]["minutes"],
                                 trial.REVIEW_MINUTES * (review["offer_challenges"]+review["task_reviews"]))

    def test_offer_correction_requires_both_records_and_a_scoped_verified_encounter(self):
        _, cases = self.batch(0)
        c = replace(cases[0].call, verified=True, obstacle="security", indication="high",
                    situation=replace(cases[0].call.situation, draws=(.25,)*26))
        e = trial.buyer.encounter(c, Random(12))
        def check(first, second, offer="timing", encounter=e):
            evidence = trial.blocker_model.Signals((), first, second)
            return next(trial._outcomes(encounter, evidence, (offer, "scope_quote")))

        for first, second in (("timing", None), ("timing", "security"), ("authority", "authority")):
            _, rows, challenged, changed = check(first, second)
            self.assertTrue(challenged)
            self.assertFalse(changed)
            self.assertEqual(rows["reviewed"], rows["hybrid"])
        _, rows, challenged, changed = check("timing", "timing")
        self.assertTrue(challenged and changed)
        self.assertEqual(rows["reviewed"].path.days[:2], rows["hybrid"].path.days[:2])
        self.assertEqual(rows["reviewed"].units, rows["hybrid"].units)
        self.assertEqual(rows["reviewed"].indicated, rows["hybrid"].indicated)
        self.assertNotEqual(rows["reviewed"].path.days[2], rows["hybrid"].path.days[2])
        self.assertEqual(check("timing", "timing", "security")[2:], (False, False))
        for index in (0, 5, 8, 11, 17, 22, 24, 25):
            draws = list(c.situation.draws)
            draws[index] = 0 if index == 0 else .999999
            held = replace(c, situation=replace(c.situation, draws=tuple(draws)))
            _, rows, asked, _ = check("timing", "timing", encounter=trial.buyer.encounter(held, Random(12)))
            self.assertFalse(any(r.path.accepted(365) for r in rows.values()))
            if index in (0, 5, 8):
                self.assertFalse(asked)
        missing = trial.buyer.encounter(replace(c, verified=False), Random(12))
        _, rows, asked, changed = check("timing", "timing", encounter=missing)
        self.assertFalse(asked or changed)
        self.assertTrue(all(len(r.path.days) < 3 for r in rows.values()))

    def test_waves_are_paired_neutral_model_cannot_gain_and_review_time_is_charged(self):
        report = trial.evaluate(policies(), 60)
        self.assertEqual(report, json.loads(json.dumps(report, allow_nan=False)))
        self.assertEqual((report["studios"], report["eligible"], report["held"]), (30, 25, 5))
        self.assertFalse(report["sending_enabled"] or report["purchase_enabled"] or report["automatic_activation"])
        self.assertTrue(report["synthetic"])
        waves = report["waves"]
        for name, rows in waves["pooled"].items():
            for key, row in rows.items():
                self.assertEqual(row["runs"], 120)
                self.assertEqual(row["contacted"], rows["adaptive"]["contacted"])
                self.assertGreaterEqual(row["quoted"], row["signed"])
                self.assertGreaterEqual(row["signed"], row["delivered"])
                self.assertGreaterEqual(row["delivered"], row["accepted"])
                self.assertAlmostEqual(row["per100_contacted"], 100*row["accepted"]/row["contacted"])
                self.assertAlmostEqual(row["paired_empty_delta"], row["empty_rate"]-rows["adaptive"]["empty_rate"])
                self.assertLessEqual(row["lower"], row["empty_rate"])
                self.assertGreaterEqual(row["upper"], row["empty_rate"])
                for count in ("accepted", "contacted", "empty", "minutes", "offer_changes", "review_minutes"):
                    self.assertEqual(row[count], sum(waves[w][name][key][count] for w in trial.SEEDS))
                if name == "flat":
                    self.assertEqual(row["paired_mc95_per100"], [0, 0])
                    self.assertEqual(row["paired_empty_mc95"], [0, 0])
            self.assertEqual(rows["hybrid"]["vs"]["rules"]["paired_mc95_per100"], [0, 0])
            self.assertEqual(rows["hybrid"]["minutes"]-rows["rules"]["minutes"],
                             trial.REVIEW_MINUTES * rows["hybrid"]["task_reviews"])
            reviewed = rows["reviewed"]
            self.assertGreater(reviewed["offer_challenges"], reviewed["offer_changes"])
            self.assertEqual(reviewed["review_minutes"],
                             trial.REVIEW_MINUTES * (reviewed["task_reviews"]+reviewed["offer_challenges"]))
        self.assertEqual(trial.evaluate(policies("scope_buyer"), 4),
                         trial.evaluate(policies("scope_buyer"), 4))
