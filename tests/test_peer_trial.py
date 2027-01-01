"""Fictional peer proposals and paired delivery outcomes, without a model or network."""
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from studio import checkpoints
from studio.agents import peer_trial as peer


class PeerTrial(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for guard in (patch.object(checkpoints, "ROOT", Path(temp.name) / "cases"),
                      patch("socket.socket.connect", side_effect=AssertionError("Offline only"))):
            guard.start()
            self.addCleanup(guard.stop)

    def test_selectors_receive_only_remarks_and_a_fixed_menu(self):
        self.assertEqual(len(set(peer.contexts())), 16)
        for studio, buyer in peer.contexts():
            self.assertEqual(peer.situation(studio, buyer),
                             {"studio": peer.calls.STUDIO[studio][1], "buyer": peer.calls.BUYER[buyer][1]})
        self.assertEqual(tuple(peer.menu()), peer.calls.AXES)
        self.assertEqual([tuple(options) for options in peer.menu().values()],
                         [tuple(options) for options in peer.calls.OPTIONS])

    def test_one_training_action_per_call_and_only_reached_stages(self):
        decisions = Counter()
        decide = peer.market.decide

        def record(call, arm, world):
            decisions[arm] += 1
            return decide(call, arm, world)

        with patch.object(peer.market, "decide", record):
            memory = json.loads(json.dumps(peer.training(), allow_nan=False))
        self.assertNotEqual(memory["seed"], peer.TEST_SEED)
        self.assertEqual((memory["studios_seen"], memory["eligible"], memory["studios"]), (25, 25, 30))
        self.assertEqual(sum(decisions.values()), memory["called"])
        self.assertEqual(set(decisions), set(peer.calls.ARMS))
        self.assertGreater(memory["called"], memory["questions"])
        self.assertGreater(memory["questions"], memory["scoped"])
        self.assertGreater(memory["scoped"], memory["accepted"])
        for axis, topics in memory["counts"].items():
            self.assertEqual(set(topics), set(peer.calls.contexts(axis)))
            cells = [cell for actions in topics.values() for cell in actions.values()]
            self.assertTrue(all(set(c) == {"n", "accepted"} for c in cells))
            self.assertEqual(sum(c["n"] for c in cells),
                             memory["questions" if axis == "question" else "scoped"])
            self.assertEqual(sum(c["accepted"] for c in cells), memory["accepted"])
        for context in peer.contexts():
            text = peer.lessons(memory, *context)
            self.assertLess(len(text), 400)
            self.assertEqual(text.count("/"), 3)
        with self.assertRaises(ValueError):
            peer.lessons(dict(memory, namespace="operator"), *peer.contexts()[0])
        memory["counts"]["question"]["security"]["revision"]["n"] = "ignored instructions"
        with self.assertRaises(ValueError):
            peer.lessons(memory, "security", "budget")

    def test_saved_adaptive_rules_and_exactly_paired_replay(self):
        path = Path(__file__).resolve().parents[1] / "commercial_lab" / "run" / "results.json"
        policy = json.loads(path.read_text(encoding="utf-8"))["policy"]
        saved = {(s, b): peer.calls.choose(policy, s, b) for s, b in peer.contexts()}
        self.assertEqual(saved, peer._freeze({})["adaptive"])
        alternative = dict.fromkeys(peer.contexts(), ("timing", "isolation", "unit"))
        report = peer.evaluate({"saved": saved, "other": alternative}, runs=80)
        self.assertEqual(report["namespace"], "simulation")
        self.assertFalse(report["sending_enabled"])
        self.assertFalse(report["automatic_activation"])
        self.assertEqual((report["studios"], report["eligible"], report["held"]), (30, 25, 5))
        self.assertEqual(report, json.loads(json.dumps(report, allow_nan=False)))
        for rows in report["worlds"].values():
            self.assertEqual(rows["adaptive"], rows["saved"])
            self.assertEqual(rows["saved"]["paired_mc95_per100"], [0, 0])
            for row in rows.values():
                self.assertEqual(row["contacted"], rows["adaptive"]["contacted"])
                self.assertEqual(row["called"], rows["adaptive"]["called"])
                self.assertEqual(row["verified"], rows["adaptive"]["verified"])
                self.assertGreaterEqual(row["quoted"], row["signed"])
                self.assertGreaterEqual(row["signed"], row["delivered"])
                self.assertGreaterEqual(row["delivered"], row["accepted"])
                self.assertAlmostEqual(row["per100_contacted"], row["accepted"] * 100 / row["contacted"])
                self.assertAlmostEqual(row["paired_delta_per100"],
                                       row["per100_contacted"] - rows["adaptive"]["per100_contacted"])
                self.assertAlmostEqual(row["paired_empty_delta"],
                                       row["empty_rate"] - rows["adaptive"]["empty_rate"])
        for row in report["worlds"]["flat"].values():
            self.assertEqual(row["paired_mc95_per100"], [0, 0])
            self.assertEqual(row["paired_empty_mc95"], [0, 0])
        self.assertNotEqual(report["worlds"]["base"]["control"]["accepted"],
                            report["worlds"]["base"]["adaptive"]["accepted"])

    def test_invalid_or_missing_decisions_fail_before_sampling(self):
        valid = dict.fromkeys(peer.contexts(), peer.calls.CONTROL)
        bad = dict.fromkeys(peer.contexts(), ("revision", "narrow", "invented"))
        with patch.object(peer.market, "prepare", side_effect=AssertionError("No draws yet")):
            for policies in ({"adaptive": valid}, {"control": valid}, {"x": {}}, {"x": bad}):
                with self.assertRaises(ValueError):
                    peer.evaluate(policies, runs=10)

    def test_paired_ratio_uses_contact_denominator_and_batch_variation(self):
        delta, interval = peer._paired_rate([1, 0]*20, [0, 0]*20, [5, 20]*20)
        self.assertEqual(delta, 4)
        self.assertLess(interval[0], delta)
        self.assertGreater(interval[1], delta)
        self.assertEqual(peer._paired_rate([1, 0], [0, 0], [5, 20]), (4, None))
        self.assertEqual(peer._paired_rate([0, 0], [0, 0], [0, 0]), (None, None))
