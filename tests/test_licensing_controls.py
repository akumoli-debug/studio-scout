"""Regression probes on temporary invented cases. No provider or operator access."""
from copy import deepcopy
from datetime import timedelta
import unittest
from unittest.mock import patch

from studio import call_input, clock, deals, eligibility, pipeline, review
from studio import checkpoints as gate
from studio.agents import willingness

if __package__:
    from . import test_rl
else:
    import test_rl


class ControlTests(unittest.TestCase):
    def setUp(self):
        self.c = test_rl.Checkpoints()
        self.addCleanup(self.c.doCleanups)
        self.c.setUp()

    def test_suppression_aliases_block_discovery_draft_and_reviewer(self):
        c = self.c
        url = "https://bay.example.org/business"
        row = dict(c.row, contact=url, source_contact=url, sources=[dict(url=url, label="studio")])
        for flag in eligibility.FLAGS:
            for value in (True, None, 0, "false"):
                with self.subTest(flag=flag, value=value):
                    blocked = dict(row, **{flag:value})
                    self.assertEqual(deals.route(blocked)["status"], "hold")
                    self.assertEqual(willingness.inspect(blocked)["status"], "hold")
                    self.assertEqual(pipeline.research(blocked, mode="business")["status"], "hold")
                    c.write("prospect", blocked)
                    with self.assertRaisesRegex(ValueError, "Opt-out"):
                        c.check()
        self.assertFalse(gate.lessons()["proposals"])
        self.assertEqual(pipeline.research(dict(row, consent=False), mode="business")["status"], "hold")
        for key in ("simulation", "synthetic"):
            self.assertEqual(pipeline.research(dict(row, **{key:True}), mode="business")["status"], "hold")
        self.assertEqual(pipeline.research(dict(row, namespace="public_research"),
                                           mode="business")["status"], "hold")

    def test_merged_alias_and_call_opt_out(self):
        c = self.c
        other = dict(c.row, studio="Alias", opt_out=True)
        merged, = deals.source([c.row, other])
        self.assertTrue(merged["suppressed"])
        item = dict(id="anon1", company="org-1", motion="growth", source="gong", redacted=True,
                    consent=True, suppressed=False, external_opt_out=True, file="does-not-exist.txt")
        c.write("calls", dict(namespace="operator", calls=[item]))
        self.assertEqual(call_input.load_snapshot(c.folder/"calls.json", simulated=False), ([], 1))

    def test_retroactive_opt_out_removes_credit_and_preview(self):
        c = self.c
        c.approve_all()
        c.write("prospect", dict(c.row, opt_out=True))
        with self.assertRaises(ValueError):
            c.check()
        self.assertNotIn("body", review.read(c.folder/"preview.json"))
        self.assertEqual(gate.lessons()["held"], [c.group])
        self.assertFalse(gate.lessons()["proposals"])
        receipt = review.read(c.folder/"reviews.json")[-1]
        c.check(stage="final", reviewer="reviewer-2", decision="revoke", confirm=receipt["fingerprint"])
        c.write("prospect", c.row)
        self.assertFalse(gate.lessons()["proposals"])

    def test_named_buyer_access_role_and_review_previews(self):
        c = self.c
        for change in (dict(recipient=""), dict(buyer_role="reseller"), dict(access="downstream"),
                       dict(duration_days=365), dict(use="training"), dict(request_ref="unknown")):
            c.write("prospect", dict(c.row, buyer_scope={**c.row["buyer_scope"], **change}))
            with self.assertRaises(ValueError):
                c.check()
        c.write("prospect", c.row)
        previews = []
        for stage in gate.STEPS:
            c.approve(stage)
            packet = review.read(c.folder/"preview.json")
            self.assertEqual(packet["stage"], stage)
            self.assertEqual(packet["fingerprint"], gate.digest(packet["audit"]))
            if previews:
                self.assertEqual(packet["previous_review"]["fingerprint"], previews[-1]["fingerprint"])
            previews.append(packet)
        self.assertNotIn("terms", previews[0])
        self.assertEqual(previews[1]["terms"], c.terms)
        self.assertNotIn("manifest", previews[1])
        self.assertEqual(previews[2]["technical"]["manifest_sha256"], gate.digest(c.manifest))
        c.write("outcome", dict(c.final, legal_ref="updated-legal"))
        self.assertEqual(c.check()["status"], "changed")
        self.assertEqual(review.read(c.folder/"preview.json")["changed_inputs"], ["outcome"])
        self.assertFalse(gate.lessons()["proposals"])

    def test_unrelated_recipient_or_scope_cannot_pass_final_review(self):
        c = self.c
        c.approve("outreach")
        c.approve("terms")
        for change in (dict(recipient="Unrelated Lab"),
                       dict(buyer_scope=dict(c.row["buyer_scope"], buyer_role="direct_licensee")),
                       dict(buyer_scope=None), dict(uses=["evaluation","training"])):
            m = dict(c.manifest, **change)
            self.assertEqual(deals.rights(c.row, m)["status"], "hold")
            c.write("manifest", m)
            with self.assertRaises(ValueError):
                c.check()
        self.assertFalse(gate.lessons()["proposals"])
        sample = deals.sample_manifest()
        sample["recipient"] = "Different Lab"
        self.assertEqual(deals.rights(sample, sample)["status"], "hold")

    def test_technical_evidence_covers_content_and_agreement(self):
        c = self.c
        c.approve("outreach")
        c.approve("terms")
        for new_hash in (None, "invalid", "9"*64):
            m = deepcopy(c.manifest)
            m["files"][0]["sha256"] = new_hash
            c.write("manifest", m)
            with self.assertRaises(ValueError):
                c.check()
        c.write("manifest", dict(c.manifest, agreement_id="amended"))
        with self.assertRaisesRegex(ValueError, "technical receipt"):
            c.check()
        c.write("manifest", c.manifest)
        c.approve("final")
        c.write("technical", dict(review.read(c.folder/"technical.json"), result="failed"))
        self.assertFalse(gate.lessons()["proposals"])

    def test_clock_affects_fresh_actions_but_retains_historical_approval(self):
        c = self.c
        c.approve_all()
        before = gate.lessons()

        with clock.at(clock.today()+timedelta(days=91)):
            with self.assertRaisesRegex(ValueError, "Renew"):
                c.check(stage="outreach")
            self.assertEqual(c.check()["status"],"reviewed")
            after = gate.lessons()
        self.assertEqual(after["proposals"], before["proposals"])
        self.assertEqual(after["comparisons"][0]["by_arm"], before["comparisons"][0]["by_arm"])
        self.assertEqual(after["stale"], [])
        self.assertEqual(after["held"], [])

    def test_expired_feedback_retention_overrides_history(self):
        c = self.c
        c.write("prospect", dict(c.row, feedback_until=(clock.today()-timedelta(days=1)).isoformat()))
        c.approve_all()
        self.assertEqual(gate.lessons()["held"], [c.group])

    def test_legacy_receipts_require_a_fresh_inspection(self):
        c = self.c
        c.approve_all()
        receipts = review.read(c.folder/"reviews.json")
        for row in receipts:
            del row["audit"]
            row["fingerprint"] = "0"*64
        c.write("reviews", receipts)
        self.assertFalse(gate.lessons()["proposals"])
        self.assertEqual(c.check()["status"], "changed")
        c.approve_all()
        self.assertTrue(gate.lessons()["proposals"])

    def test_identical_evidence_stays_in_assigned_group_without_action_credit(self):
        c = self.c
        c.write("case", dict(c.case, agent="evidence", candidate="strong"))
        c.write("terms", dict(c.terms, applied_action="strong"))
        c.approve_all()
        result = gate.lessons()
        self.assertFalse(result["proposals"])
        comparison, = result["comparisons"]
        self.assertEqual(comparison["exposure"]["guided"], {"distinct":0,"identical":1})
        self.assertEqual(comparison["by_arm"]["guided"]["accepted"], 1)
