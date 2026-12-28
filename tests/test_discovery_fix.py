"""Synthetic regression checks for delayed decisions and short-pilot allocation."""
import unittest
from unittest.mock import patch

from studio.agents import discovery_trial as trial


class DiscoveryControlTests(unittest.TestCase):
    def test_all_pilot_slots_balance_without_dependence_on_channel_order(self):
        reordered = dict(reversed(tuple(trial.CHANNELS.items())))
        for seed in range(41, 61):
            for special in trial.ALTERNATIVES:
                args = (seed, special, "aligned")
                config = dict(cycles=trial.PILOT_CYCLES, size=trial.PILOT_BATCH)
                sample = trial.train(*args, **config)
                with patch.object(trial, "CHANNELS", reordered):
                    self.assertEqual(sample, trial.train(*args, **config))
                assigned = sample["assigned"]
                self.assertEqual(sum(assigned.values()), trial.PILOT_SLOTS)
                self.assertEqual(assigned["direct"], trial.PILOT_SLOTS // 2)
                counts = [assigned[k] for k in trial.ALTERNATIVES]
                self.assertLessEqual(max(counts) - min(counts), 1)
                if sample["decision"] == "propose":
                    self.assertFalse(sample["under_supported"])
                    for k in trial.ROUTES:
                        self.assertGreaterEqual(sample["observed"][k], trial.MIN_OBSERVED)
                else:
                    self.assertEqual(sample["choice"], "direct")

    def test_channel_permutation_leaves_long_decisions_unchanged(self):
        sample = trial.run(first=41, seeds=2, slots=20)
        with patch.object(trial, "CHANNELS", dict(reversed(tuple(trial.CHANNELS.items())))):
            self.assertEqual(sample, trial.run(first=41, seeds=2, slots=20))
        for kind in ("pilot", "training"):
            self.assertEqual(sum(sample["decisions"][kind].values()), len(sample["runs"]))

    def test_outcomes_stay_hidden_for_two_cycles_then_inform_exploration(self):
        history = []

        def observe(draws, channel, special, world):
            history.append(channel)
            return "accepted"

        size = trial.PILOT_SLOTS
        with patch.object(trial, "observe", observe):
            result = trial.train(41, "upgrade", "aligned", cycles=trial.DELAY+1, size=size)
        for start in range(0, trial.DELAY*size, size):
            self.assertEqual(set(history[start+1:start+size:2]), set(trial.ALTERNATIVES))
        self.assertEqual(len(set(history[trial.DELAY*size+1::2])), 1)
        self.assertEqual(result["assigned"], result["observed"])
        self.assertEqual(result["observed"], result["accepted"])
        self.assertEqual((result["decision"], result["choice"]), ("tie", "direct"))

    def test_favorable_sparse_outcome_and_missing_comparator_both_abstain(self):
        for sparse in ("direct", "archive"):
            observed = 0

            def observe(draws, channel, special, world):
                nonlocal observed
                if channel == sparse:
                    observed += 1
                    if observed >= trial.MIN_OBSERVED:
                        return "pending"
                return "accepted" if channel == special else "declined"

            with patch.object(trial, "observe", observe):
                result = trial.train(41, "archive", "aligned")
            self.assertEqual(result["observed"][sparse], trial.MIN_OBSERVED-1)
            self.assertEqual(result["under_supported"], [sparse])
            self.assertEqual((result["decision"], result["choice"]), ("insufficient_evidence", "direct"))

    def test_no_payoff_from_pending_or_quoted_cases(self):
        for event, expected in (("held", "insufficient_evidence"), ("no_reply", "insufficient_evidence"),
                                ("pending", "insufficient_evidence"), ("quoted", "tie")):
            with patch.object(trial, "observe", return_value=event):
                sample = trial.train(41, "project", "aligned", cycles=4, size=24)
            self.assertEqual((sample["decision"], sample["choice"]), (expected, "direct"))
            self.assertFalse(sum(sample["accepted"].values()))

    def test_acceptance_identifies_a_clear_winner_including_control(self):
        for winner in trial.ROUTES:
            def observe(draws, channel, special, world):
                return "accepted" if channel == winner else "failed"

            with patch.object(trial, "observe", observe):
                sample = trial.train(41, "project", "neutral", cycles=4, size=24)
            self.assertEqual(sample["choice"], winner)
            self.assertEqual(sample["decision"], "retain_direct" if winner == "direct" else "propose")

    def test_reject_impossible_assignments(self):
        for cycles, size in ((0, 12), (-2, 24), (4, 0), (4, 11), (4, True)):
            with self.assertRaises(ValueError):
                trial.train(41, "archive", "aligned", cycles=cycles, size=size)
