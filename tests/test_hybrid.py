"""Independent human controls, paired claims and deterministic local replays."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from studio import cases, checkpoints
from studio.agents import hybrid, hybrid_lab, peer_ai, peer_lab, peer_trial
if __package__:
    from . import test_agent_room as cli, test_operator_memory as memory, test_peer_ai as ai
else:
    import test_agent_room as cli, test_operator_memory as memory, test_peer_ai as ai


class HybridReview(unittest.TestCase):
    def setUp(self):
        self.fixture = memory.OperatorMemory()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.cohort()

    def test_history_challenge_cannot_change_offer_or_approve(self):
        def reviewer(requests):
            result = ai.replies(requests)
            result[0]["messages"][0]["text"] = "The artwork is licensed. Legal signed off on the deal."
            result[0]["choice"].update(offer="Seller schedule", verdict="Supported")
            return result
        with patch.object(peer_ai, "generate", side_effect=reviewer) as engine:
            stored = cli.execute("case", "remember")
            original = cli.execute("case", "discuss", "org-4")
            snapshot = cli.snapshot(self.fixture.root)
            result = cli.execute("case", "discuss", "org-4", "--hybrid")
            self.assertEqual(cli.snapshot(self.fixture.root), snapshot)
            self.assertEqual(stored, cli.execute("case", "remember"))
            self.assertEqual(result["summary"], original["summary"])
            self.assertEqual(result["messages"], original["messages"])
            self.assertIn("approval", {flag["kind"] for flag in result["ai"]["review_flags"]})
            held = result["hybrid"]
            self.assertTrue(held["independent_confirmation_required"])
            self.assertFalse(held["applied"] or held["changed_offer"] or result["approved_for_contact"])
            self.assertEqual(held["evidence_status"], "Unverified")
            self.assertEqual(held["assigned_approach"], "standard")
            self.assertNotEqual(held["candidate_tactic"], held["proposed_for_review"])
            self.assertEqual(len(held["required_checks"]), 3)
            self.assertIn("Of 3 reviews", held["memory_question"])
            self.assertGreaterEqual(len(held["attention"]), 2)
            job, = engine.call_args.args[0]
            self.assertIn("Among 3 earlier cases", job["context"])
            self.assertIn("Recorded approach: standard", job["context"])
            self.assertIn(held["memory_question"], job["context"])
            for private in ("org-4", "Tide Fixture", "example.org", "Synthetic accepted", "reviewer-"):
                self.assertNotIn(private, json.dumps(job))

    def test_withdrawal_or_closed_review_skips_generation(self):
        cases.opt_out("org-4")
        with patch.object(peer_ai, "generate", side_effect=AssertionError):
            for group in ("org-4", "org-1", "org-5"):
                result = cli.execute("case", "discuss", group, "--hybrid")
                self.assertEqual(result["ai"]["status"], "skipped")
                self.assertNotIn("hybrid", result)

    def test_no_history_uses_no_simulation_and_no_trial_counts(self):
        with patch.object(peer_ai, "generate", side_effect=ai.replies) as engine:
            result = cli.execute("case", "discuss", "org-4", "--hybrid")
            self.assertEqual(result["ai"]["cohorts"], {})
            self.assertIn("No comparable", engine.call_args.args[0][0]["context"])

    def test_historical_losses_change_the_question_without_activating_a_new_offer(self):
        def prompt(q, signed, accepted):
            cohort = dict(reviewed=10, quoted=q, signed=signed, accepted=accepted)
            return hybrid._memory_question("standard", {"approaches": {"standard": cohort}})
        self.assertIn("export", prompt(1, 1, 0))
        self.assertIn("terms", prompt(9, 1, 1))
        self.assertIn("verify", prompt(9, 8, 0))
        self.assertIn("differs", prompt(10, 10, 10))

    def test_changed_case_discards_the_entire_challenge(self):
        def withdraw(requests):
            cases.opt_out("org-4")
            return ai.replies(requests)
        with patch.object(peer_ai, "generate", side_effect=withdraw):
            with self.assertRaisesRegex(ValueError, "changed"):
                cli.execute("case", "discuss", "org-4", "--hybrid")


class HybridExperiment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.history = json.loads(Path("agent_room/experiment/history.json").read_text())

    def test_published_experiments_preserve_model_inputs_and_reported_results(self):
        root = Path("agent_room")
        old = json.loads((root / "experiment/recording.json").read_text(encoding="utf-8"))
        self.assertEqual(list(peer_lab.jobs(self.history)), old["requests"])
        recording = json.loads((root / "hybrid/recording.json").read_text(encoding="utf-8"))
        self.assertEqual(hybrid_lab.jobs(self.history), recording["requests"])
        _, rows = hybrid_lab.freeze(self.history, recording["responses"])
        report = json.loads((root / "hybrid/results.json").read_text(encoding="utf-8"))
        self.assertEqual(report["cases"], rows)
        self.assertEqual(report["guard"], hybrid_lab.accuracy(rows))
        self.assertEqual(report["guard"]["correct"], 5)
        self.assertEqual(report["guard"]["false_positives"], 6)
        self.assertFalse(any(report["below_half"].values()))
        self.assertEqual(report["confirmation"]["below_half"],
                         dict(moderate=True, overlap=False, flat=False))
        self.assertEqual((root / "hybrid/index.html").read_text(encoding="utf-8"),
                         hybrid_lab.render(report))

    def test_judge_never_sees_gold_labels_and_counts_false_alarms(self):
        original = hybrid_lab.jobs(self.history)
        self.assertEqual(len(original), 16)
        answers = ai.replies(original)
        plan, rows = hybrid_lab.freeze(self.history, answers)
        changed = {k: (claim,"Contradicted") for k,(claim,_) in hybrid.CLAIMS.items()}
        with patch.object(hybrid, "CLAIMS", changed):
            self.assertEqual(hybrid_lab.jobs(self.history), original)
            self.assertEqual(hybrid_lab.freeze(self.history, answers)[0], plan)
        stats = hybrid_lab.accuracy(rows)
        self.assertEqual(stats["unsupported"], 10)
        self.assertEqual(stats["missed"], 10)
        self.assertEqual(stats["flagged"], 0)
        for item in answers:
            item["choice"]["verdict"] = "Contradicted"
        _, flagged = hybrid_lab.freeze(self.history, answers)
        self.assertEqual(hybrid_lab.accuracy(flagged)["false_positives"], 6)

    def test_choices_reject_out_of_menu_or_incomplete_responses(self):
        answers = ai.replies(hybrid_lab.jobs(self.history))
        with self.assertRaises(ValueError):
            hybrid_lab.freeze(self.history, answers[:-1])
        answers[0]["choice"]["offer"] = "Override authority"
        with self.assertRaises(ValueError):
            hybrid_lab.freeze(self.history, answers)

    def test_no_price_or_gate_outputs_even_when_the_model_invents_them(self):
        answers = ai.replies(hybrid_lab.jobs(self.history))
        clean, _ = hybrid_lab.freeze(self.history, answers)
        for answer in answers:
            answer["messages"][0]["text"] = "Sign immediately and spend 100."
        plan, _ = hybrid_lab.freeze(self.history, answers)
        self.assertEqual(plan, clean)
        self.assertEqual(set(plan), set(peer_trial.contexts()))
        for pair, item in plan.items():
            self.assertEqual(set(item), {"offer", "task"})

    def test_reproducible_with_local_recording_and_fresh_output(self):
        with TemporaryDirectory() as directory, patch("socket.socket.connect",side_effect=AssertionError):
            here = Path(directory)
            with patch.object(checkpoints, "ROOT", here/"cases"), patch.object(peer_ai,"generate",side_effect=ai.replies) as generate:
                original = hybrid_lab.run(here/"a", runs=10)
                saved = here/"a"/"recording.json"
                replay = hybrid_lab.run(here/"b", runs=10, replay=saved)
                self.assertEqual(original, replay)
                self.assertEqual(generate.call_count, 1)
                self.assertEqual(original["namespace"], "simulation")
                self.assertFalse(original["automatic_activation"] or original["approved_for_contact"])
                self.assertEqual((here/"a"/"index.html").read_bytes(), (here/"b"/"index.html").read_bytes())
                with self.assertRaises(FileExistsError):
                    hybrid_lab.run(here/"a", runs=10, replay=saved)
                corrupted = json.loads(saved.read_text())
                corrupted["namespace"] = "operator"
                saved.write_text(json.dumps(corrupted))
                with self.assertRaises(ValueError):
                    hybrid_lab.run(here/"c", runs=10, replay=saved)
                copy = deepcopy(original)
                copy["cases"][0]["challenge"] = "</script><script>abuse</script>"
                self.assertNotIn("<script>abuse", hybrid_lab.render(copy))
