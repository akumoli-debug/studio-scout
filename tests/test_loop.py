"""Exercise feedback state and outbound boundaries offline. State lives in temp dirs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from studio import clock
from studio import pipeline, review, learning, sim
from run import operator_policy


class Sandbox(unittest.TestCase):
    def setUp(self):
        storage = TemporaryDirectory()
        self.addCleanup(storage.cleanup)
        self.root = Path(storage.name)
        self.inbox, self.state = self.root / "inbox", self.root / "state"
        self.inbox.mkdir()
        block = patch("socket.socket.connect", side_effect=AssertionError("unexpected network"))
        block.start()
        self.addCleanup(block.stop)


class TestFeedbackLoop(Sandbox):
    def add(self, n, y=None, group=None, name=None):
        outcome = n % 2 if y is None else y
        row = dict(agent="style", event_id="ev-" + str(n), group=group or f"studio-{n}",
                   x={"persona": "technical", "style": "scope" if n % 2 else "budget"}, y=outcome)
        review.write(self.inbox / ((name or str(n)) + ".json"), row)
        return row

    def test_promote_rollback_freeze_resume(self):
        original = review.get(self.state)["policy"]
        for n in range(120):
            self.add(n)
        result = review.tick(self.inbox, self.state)
        self.assertEqual(result["results"]["style"]["decision"], "promote")
        self.assertEqual(result["results"]["pair"]["decision"], "wait")
        self.assertEqual(result["results"]["lead"]["decision"], "wait")
        active = review.get(self.state)
        self.assertNotEqual(active["policy"]["style"], original["style"])
        self.assertEqual(active["policy"]["pair"], original["pair"])
        self.assertEqual(active["prior"], original)
        self.assertTrue(review.control(self.state, "rollback")["frozen"])
        self.assertEqual(review.get(self.state)["policy"], learning.policy())
        self.add(120)
        self.assertEqual(review.tick(self.inbox, self.state)["decision"], "frozen")
        self.assertEqual(review.get(self.state)["round"], 1)
        self.assertFalse(review.control(self.state, "resume")["frozen"])
        self.assertEqual(review.tick(self.inbox, self.state)["new"], 1)
        self.assertEqual(review.get(self.state)["round"], 2)

    def test_duplicate_and_conflict_are_atomic(self):
        self.add(1)
        self.add(1, name="copy")
        self.assertEqual(review.tick(self.inbox, self.state)["new"], 1)
        first = review.get(self.state)
        self.assertEqual(review.tick(self.inbox, self.state)["decision"], "idle")
        self.assertEqual(review.get(self.state), first)
        self.add(2)
        self.add(1, y=0, name="z_conflict")
        with self.assertRaises(ValueError):
            review.tick(self.inbox, self.state)
        self.assertEqual(review.get(self.state), first)
        self.assertFalse((self.state / ".writer").exists())

    def test_same_studio_cannot_pad_validation_or_training(self):
        for n in range(80):
            self.add(n, group="single-studio")
        result = review.tick(self.inbox, self.state)["results"]["style"]
        self.assertEqual(sorted([result["train"], result["validation"]]), [0, 80])
        self.assertEqual(result["decision"], "wait")
        self.assertEqual(review.get(self.state)["policy"], learning.policy())

    def test_gate_failure_keeps_previous_policy(self):
        for n in range(120):
            self.add(n)
        with patch.object(review, "gates", return_value=False):
            result = review.tick(self.inbox, self.state)
        self.assertEqual(result["results"]["style"]["decision"], "blocked")
        self.assertEqual(review.get(self.state)["policy"], learning.policy())
        with self.assertRaises(ValueError):
            review.control(self.state, "rollback")

    def test_lower_error_cannot_replace_a_better_lead_ranking(self):
        # Catalog breaks the tie in validation, but has no signal in training.
        counts = {"train": 0, "validation": 0}
        for i in range(500):
            group = f"fiction-{i}"
            fold = review.split(group)
            n = counts[fold]
            if n >= {"train": 80, "validation": 20}[fold]:
                continue
            counts[fold] += 1
            label = n % 2
            x = dict.fromkeys(review.WEIGHTS, 0)
            x["code"] = label
            if fold == "validation":
                x["catalog"] = label
                if n == 0:
                    x["code"] = 1
            review.write(self.inbox / f"{i}.json", dict(agent="lead", event_id=f"demo-{i}",
                         group=group, x=x, y=label))
        result = review.tick(self.inbox, self.state, simulated=True)["results"]["lead"]
        self.assertGreater(result["old_loss"] - result["new_loss"], .005)
        self.assertEqual(result["old_top_quarter"], 1)
        self.assertAlmostEqual(result["new_top_quarter"], 10/11, places=5)
        self.assertEqual(result["decision"], "keep")
        self.assertEqual(review.get(self.state)["policy"]["lead"], {})

    def test_unrelated_feedback_does_not_undo_rollback(self):
        review.demo_events(self.inbox, 300)
        review.tick(self.inbox, self.state, simulated=True)
        self.assertTrue(review.get(self.state)["policy"]["pair"])
        review.control(self.state, "rollback")
        review.control(self.state, "resume")
        row = dict(agent="style", event_id="demo-extra", group="fiction-extra",
                   x={"persona": "technical", "style": "scope"}, y=1)
        review.write(self.inbox / "extra.json", row)
        review.tick(self.inbox, self.state, simulated=True)
        self.assertEqual(review.get(self.state)["policy"]["pair"], {})

    def test_freeze_blocks_file_processing(self):
        self.add(1)
        review.control(self.state, "freeze")
        self.assertEqual(review.tick(self.inbox, self.state)["decision"], "frozen")
        self.assertFalse(review.get(self.state)["seen"])
        review.control(self.state, "resume")
        review.tick(self.inbox, self.state)
        with review.lock(self.state):
            with self.assertRaises(ValueError):
                review.tick(self.inbox, self.state)

    def test_unreviewed_labels_are_rejected_before_commit(self):
        self.add(0)
        invalid = self.add(1)
        for value in (None, True, -1, "1"):
            with self.subTest(value=value):
                review.write(self.inbox / "1.json", dict(invalid, y=value))
                with self.assertRaises(ValueError):
                    review.tick(self.inbox, self.state)
                self.assertFalse(review.get(self.state)["seen"])

    def test_reserved_ids_and_placeholders_block_the_whole_batch(self):
        self.add(0)
        obj = self.add(1)
        for patch_fields in ({"event_id": "REPLACE"}, {"group": "REPLACE"},
                             {"event_id": "demo-style-1"}, {"group": "fiction-1"}):
            with self.subTest(patch_fields=patch_fields):
                review.write(self.inbox / "1.json", dict(obj, **patch_fields))
                with self.assertRaises(ValueError):
                    review.tick(self.inbox, self.state)
                self.assertFalse(review.get(self.state)["seen"])

    def test_mixed_batches_and_cross_namespace_replays_fail_closed(self):
        self.add(0)
        review.tick(self.inbox, self.state)
        real = review.get(self.state)
        self.assertEqual(real["namespace"], "operator")
        review.demo_events(self.inbox, 2)
        with self.assertRaises(ValueError):
            review.tick(self.inbox, self.state)
        self.assertEqual(review.get(self.state), real)
        fake_state = self.root / "fake-state"
        with self.assertRaises(ValueError):
            review.tick(self.inbox, fake_state, simulated=True)
        self.assertFalse(review.get(fake_state)["seen"])
        (self.inbox / "0.json").unlink()
        with self.assertRaises(ValueError):
            review.tick(self.inbox, self.state, simulated=True)
        result = review.tick(self.inbox, fake_state, simulated=True)
        self.assertEqual(result["new"], 6)
        self.assertEqual(review.get(fake_state)["namespace"], "simulation")
        with self.assertRaises(ValueError):
            review.tick(self.root / "empty", fake_state)
        self.assertEqual(review.tick(self.inbox, fake_state, simulated=True)["decision"], "idle")

    def test_separate_inboxes_and_states(self):
        self.add(0)
        review.tick(self.inbox, self.state)
        old = review.get(self.state)
        other = self.root / "other-labels"
        review.demo_events(other, 2)
        self.assertEqual(review.tick(self.inbox, self.state)["decision"], "idle")
        self.assertEqual(review.get(self.state), old)

    def test_operator_scoring_checks_legacy_labels_before_use(self):
        review.demo_events(self.inbox, 2)
        review.tick(self.inbox, self.state, simulated=True)
        legacy = review.get(self.state)
        del legacy["namespace"]
        review.write(self.state / "active.json", legacy)
        with self.assertRaises(ValueError):
            operator_policy(self.state)


class TestReviewPipeline(Sandbox):
    def setUp(self):
        super().setUp()
        for fn in ["apollo_match", "github_commits", "clay_push"]:
            stub = patch.object(pipeline.connectors, fn)
            setattr(self, fn, stub.start())
            self.addCleanup(stub.stop)

    def prospect(self):
        # Fictitious row with a reserved IANA example domain. All providers are mocks.
        row = sim.load("business.json")
        row.update(domain="example.org", reviewed_on=clock.today().isoformat(),
                   external_processing_allowed=True, clay_review_allowed=True)
        for field in ("announcements", "transcript"):
            row[field][0]["url"] = "https://example.org/" + field
        self.apollo_match.return_value = dict(name=row["person"], domain=row["domain"], title=row["job_title"])
        return row

    def test_no_live_requests_for_fixture_or_opt_out(self):
        example = sim.load("business.json")
        with self.assertRaises(ValueError):
            pipeline.research(example, live=True, mode="business", apollo=True)
        with self.assertRaises(ValueError):
            pipeline.research(self.prospect(), github=True, live=True, mode="business")
        with self.assertRaises(ValueError):
            pipeline.research(example, live=True, mode="synthetic", apollo=True)
        with self.assertRaises(ValueError):
            pipeline.research(self.prospect(), mode="business", apollo=True)
        row = self.prospect()
        row["do_not_contact"] = True
        res = pipeline.research(row, live=True, mode="business", apollo=True)
        self.assertEqual(res["status"], "hold")
        self.apollo_match.assert_not_called()
        self.github_commits.assert_not_called()
        self.clay_push.assert_not_called()

    def test_recheck_suppression_and_single_review_handoff(self):
        row = self.prospect()
        draft = pipeline.research(row, mode="business", live=True, apollo=True)
        self.assertEqual(draft["status"], "draft")
        self.assertTrue(draft["feedback"])
        self.assertTrue(all(item["y"] is None for item in draft["feedback"]))
        self.clay_push.assert_not_called()
        paths = self.root / "draft.json", self.root / "row.json"
        kwargs = dict(live=True, confirm=row["id"], ledger=self.root / "ledger")
        review.write(paths[0], draft)
        review.write(paths[1], dict(row, do_not_contact=True))
        with self.assertRaises(ValueError):
            pipeline.publish_review(*paths, **kwargs)
        self.clay_push.assert_not_called()
        review.write(paths[1], row)
        self.clay_push.return_value = {"status": "review_only"}
        pipeline.publish_review(*paths, **kwargs)
        with self.assertRaises(ValueError):
            pipeline.publish_review(*paths, **kwargs)
        self.clay_push.assert_called_once()
        payload = self.clay_push.call_args.args[0]
        self.assertEqual(payload["status"], "review_only")
        self.assertNotIn("email", payload)
        self.assertEqual(len(payload["source_urls"]), 2)

    def test_feedback_follows_the_actual_question_in_each_variant(self):
        row = self.prospect()
        d = pipeline.research(row, mode="business")
        self.assertEqual(d["feedback"], d["variant_feedback"][0])
        self.assertEqual(len(d["variant_feedback"]), 2)
        for version, labels in zip(d["variants"], d["variant_feedback"]):
            self.assertEqual(labels[1]["x"]["style"], version["style"])
            self.assertTrue(all(item["y"] is None for item in labels))
        # A question in the opener replaced the selected question.
        version = dict(d["variants"][0], body="How do the two excerpts relate?")
        self.assertEqual([r["agent"] for r in pipeline.feedback_stubs(row, d, version)], ["pair"])

    def test_stale_evidence_and_changed_scope_stop_review(self):
        row = self.prospect()
        draft = pipeline.research(row, mode="business", live=True, apollo=True)
        paths = self.root / "draft.json", self.root / "row.json"
        review.write(paths[0], draft)
        for change in ({"game": "Different title"}, {"ask": "Another package"},
                       {"transcript": []}, {"announcements": []}, {"interview_permitted": False}):
            review.write(paths[1], dict(row, **change))
            with self.subTest(change), self.assertRaises(ValueError):
                pipeline.publish_review(*paths, live=True, confirm=row["id"], ledger=self.root / "markers")
        self.clay_push.assert_not_called()
        self.assertFalse((self.root / "markers").exists())

    def test_ambiguous_handoff_requires_manual_resolution(self):
        row = self.prospect()
        draft = pipeline.research(row, mode="business", live=True, apollo=True)
        file, prospect = self.root / "draft.json", self.root / "prospect.json"
        review.write(file, draft)
        review.write(prospect, row)
        kwargs = dict(live=True, confirm=row["id"], ledger=self.root / "ledger")
        self.clay_push.side_effect = TimeoutError("simulated timeout")
        with self.assertRaises(TimeoutError):
            pipeline.publish_review(file, prospect, **kwargs)
        with self.assertRaises(ValueError):
            pipeline.publish_review(file, prospect, **kwargs)
        self.clay_push.assert_called_once()

    def test_default_rights_stay_on_hold_under_new_rankings(self):
        rows = sim.load("studios.json")
        leads = pipeline.scout(rows, {"catalog": -20, "bias": 6, "code": 3})
        self.assertTrue(leads)
        # No file-level rights assessment is possible at discovery.
        self.assertTrue(all("licensing" not in r and r["rights_verified"] is False and
                            r["approved_for_contact"] is False and r["sending_enabled"] is False and
                            r["next_action"] and 1 <= len(r["missing"]) <= 5 for r in leads))
        self.clay_push.assert_not_called()


if __name__ == "__main__":
    unittest.main()
