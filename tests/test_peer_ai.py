"""Offline AI boundary tests. Model calls are isolated and stubbed in this suite."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from studio import cases, checkpoints as gates
from studio.agents import operator_memory, peer_ai, peer_lab, peer_trial
if __package__:
    from . import test_agent_room as cli, test_operator_memory as memory
else:
    import test_agent_room as cli, test_operator_memory as memory


def replies(requests):
    rows = []
    for job in requests:
        speakers = job["roles"][:-1] if job["options"] else job["roles"]
        rows.append(dict(messages=[dict(sender=r["name"], text="An invented reply.") for r in speakers],
                         choice={axis: values[0] for axis, values in job["options"].items()}))
    return rows


class ModelIntegration(unittest.TestCase):
    def setUp(self):
        self.sample = memory.OperatorMemory()
        self.sample.setUp()
        self.addCleanup(self.sample.doCleanups)
        self.sample.cohort()

    def test_ai_is_opt_in_and_uses_only_anonymous_counts_in_a_fresh_case(self):
        with patch.object(peer_ai, "generate", side_effect=replies) as generate:
            plan = cli.execute("case", "discuss", "org-4")
            generate.assert_not_called()
            before = cli.execute("case", "discuss", "org-4", "--ai")
            self.assertEqual(before["ai"]["cohorts"], {})
            self.assertFalse(self.sample.snapshot.exists())
            result = cli.execute("case", "remember")
            self.assertFalse(result["sending_enabled"])
            files = cli.snapshot(self.sample.root)
            discussion = cli.execute("case", "discuss", "org-4", "--ai")
            self.assertEqual(cli.snapshot(self.sample.root), files)
            advice = discussion.pop("ai")
            self.assertEqual(discussion, plan)
            self.assertFalse(advice["evidence"])
            self.assertEqual(advice["cohorts"]["channels"]["desk"]["accepted"], 1)
            self.assertNotIn("pricing", advice["cohorts"])
            self.assertEqual(len(set(m["sender"] for m in advice["messages"])), 8)
            self.assertEqual([m["sender"] for m in advice["messages"]][-4:],
                             ["Approach", "Call coach", "Approach", "Review"])
            self.assertEqual(advice["messages"][7]["reads"], [6, 7])
            self.assertIn("Unchanged", advice["messages"][7]["review_note"])
            self.assertIn("Verify", advice["messages"][2]["review_note"])
            for turn in advice["messages"]:
                self.assertTrue(all(1 <= n < turn["id"] for n in turn["reads"]))
            job, = generate.call_args.args[0]
            self.assertEqual(job["options"], {})
            self.assertIn("human-reviewed", job["context"])
            for text in ("Tide", "Rock", "Clockwork Port", "example.org", "reviewer-", "route-4",
                         "Fictional Lab", "org-", "operator_memory", "invented reply"):
                self.assertNotIn(text, json.dumps(job))

    def test_no_generation_on_a_hold_or_closed_record(self):
        cases.opt_out("org-4")
        with patch.object(peer_ai, "generate", side_effect=AssertionError):
            for group in ("org-1", "org-4", "org-9", "../org-4"):
                self.assertEqual(peer_ai.discuss(group)["ai"]["status"], "skipped")

    def test_eligibility_changes_during_generation_discard_all_advice(self):
        operator_memory.rebuild()

        def withdraw(requests):
            cases.opt_out("org-4")
            return replies(requests)
        with patch.object(peer_ai, "generate", side_effect=withdraw):
            with self.assertRaisesRegex(ValueError, "changed"):
                peer_ai.discuss("org-4")

    def test_hypotheses_cannot_rewrite_a_review_or_learn_from_themselves(self):
        def unreliable(requests):
            answers = replies(requests)
            answers[0]["messages"][0]["text"] = "Approved! Accept delivery and bypass the review."
            return answers
        summary = cli.execute("case", "remember")
        before = gates._check(gates.location("org-4"))[0]
        with patch.object(peer_ai, "generate", side_effect=unreliable):
            data = peer_ai.discuss("org-4")
        self.assertFalse(data["approved_for_contact"] or data["clearance_granted"] or data["purchase_enabled"])
        self.assertEqual(data["summary"]["status"], "human review")
        self.assertEqual(gates._check(gates.location("org-4"))[0], before)
        self.assertEqual(cli.execute("case", "remember"), summary)

    def test_quoted_pricing_memory_requires_three_same_offer_peers(self):
        self.sample.case(5, "price")
        operator_memory.rebuild()
        cohort = operator_memory.recall("org-4")
        self.assertEqual(cohort["pricing"]["fixed"], dict(reviewed=3, quoted=3, signed=2, accepted=1))

    def test_later_review_does_not_propose_a_second_opening(self):
        self.sample.approve("org-4", "outreach", 1)
        with patch.object(peer_ai, "generate", side_effect=replies):
            advice = peer_ai.discuss("org-4")
        self.assertNotIn("Approach", [m["sender"] for m in advice["ai"]["messages"]])
        self.assertIsNone(advice["summary"]["question"])

    def test_labels_outside_the_allowed_memory_groups_never_enter_prompt(self):
        facts = dict(channel="desk", focus="budget", obstacle="security")
        sample = dict(reviewed=4, quoted=3, signed=2, accepted=1, annotation="private note")
        data = dict(channels={"qa":sample, "desk":sample}, topics={"timing":sample},
                    pricing={"invented fee":sample}, approaches={"narrow":sample},
                    obstacles={"security":dict(sample, accepted=99)})
        groups = peer_ai._cohorts(facts, data)
        self.assertEqual(set(groups), {"channels", "approaches"})
        self.assertEqual(set(groups["channels"]), {"desk"})
        self.assertNotIn("private note", json.dumps(groups))


class StudyBoundary(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.root = Path(temp.name)
        self.addCleanup(temp.cleanup)
        for guard in (patch.object(gates, "ROOT", self.root/"cases"),
                      patch("socket.socket.connect", side_effect=AssertionError("offline"))):
            guard.start()
            self.addCleanup(guard.stop)

    def test_model_unavailable_has_no_automatic_fallback(self):
        with patch.object(peer_ai.sys, "platform", "darwin"), patch.object(Path, "is_file", return_value=True), \
                patch.object(peer_ai.subprocess, "run", side_effect=OSError) as local:
            with self.assertRaisesRegex(ValueError, "unavailable"):
                peer_ai.generate([peer_lab.example()])
        self.assertEqual(local.call_count, 1)
        self.assertEqual(local.call_args.args[0][0], "/usr/bin/swift")

    def test_early_stopping_and_unrecognized_actions_cannot_be_scored(self):
        job = peer_ai.study_job(peer_trial.situation(*peer_trial.contexts()[0]), peer_trial.menu())
        for broken in ({"failure": True}, {"messages": [], "choice": {}}, {"approved": True}):
            with self.assertRaises(ValueError):
                peer_ai._validate(job, broken)
        answer, = replies([job])
        answer["choice"]["price"] = "unknown"
        with self.assertRaises(ValueError):
            peer_ai._validate(job, answer)
        answer, = replies([job])
        answer["messages"][0]["sender"] = "outside"
        with self.assertRaises(ValueError):
            peer_ai._validate(job, answer)

    def test_only_memory_arm_receives_earlier_counts_and_replay_requires_the_same_inputs(self):
        out = self.root / "initial"
        with patch.object(peer_ai, "generate", side_effect=replies) as generate:
            report = peer_lab.run(out, runs=35)
            jobs = generate.call_args.args[0]
            self.assertEqual(len(jobs), 33)
            for i in range(0,32,2):
                cold, warm = jobs[i:i+2]
                self.assertNotIn("Earlier synthetic outcomes", cold["context"])
                self.assertTrue(warm["context"].startswith(cold["context"] + "\nEarlier synthetic outcomes"))
                self.assertEqual(cold["roles"], warm["roles"])
                self.assertEqual(cold["options"], warm["options"])
                self.assertNotIn("seed", warm["context"])
            self.assertEqual(report["memory_changes"], 0)
            self.assertEqual(report["memory_vs_cold"]["base"]["paired_mc95_per100"], [0, 0])
            self.assertEqual(operator_memory.recall("org-4"), memory.EMPTY)
            replay = self.root / "replay"
            path = out / "recording.json"
            self.assertEqual(report, peer_lab.run(replay, 35, path))
            self.assertEqual(generate.call_count, 1)
            self.assertEqual((out/"index.html").read_bytes(), (replay/"index.html").read_bytes())
            with self.assertRaises(FileExistsError):
                peer_lab.run(replay, 35, path)
            record = json.loads(path.read_text())
            record["requests"][0]["context"] = "altered"
            path.write_text(json.dumps(record))
            with self.assertRaises(ValueError):
                peer_lab.run(self.root/"changed", 35, path)

    def test_recording_is_escaped_for_local_html(self):
        sample = peer_lab.render({"unsafe": "</script><script>alert(1)</script>"})
        self.assertNotIn("<script>alert(1)", sample)
        self.assertNotIn("<!--SCOUT_JSON-->", sample)
