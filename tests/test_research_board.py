"""Offline acceptance tests for title-specific research and the public board."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from studio import cases, channels, checkpoints, offers, pipeline, suppression
from studio.agents import paths
from studio.licensing import board

PROFILE = offers.STUDIO_SCOPE


class ResearchBoard(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for guard in (patch.object(checkpoints, "ROOT", Path(temp.name)/"cases"),
                      patch("socket.socket.connect", side_effect=AssertionError("Offline only"))):
            guard.start()
            self.addCleanup(guard.stop)
        self.studied = cases.candidates(cases.read(Path("licensing/run/study.json")))
        self.rows = {r["id"]: r for r in self.studied}

    def test_scout_recomputes_evidence_and_ignores_imported_outcomes(self):
        row = self.rows[1]
        suspect = dict(row, score=0, rank=99, old_rank=-1, priority_score=1000,
                       validation={"found": False}, secondary={"found": False},
                       question="Unreviewed imported text")
        revised = pipeline.scout([suspect], profile=PROFILE)[0]
        self.assertEqual(revised["priority_score"], 90)
        self.assertEqual(revised["question"], row["question"])
        self.assertEqual(sum(revised["research_factors"].values()), 90)
        thinner = dict(suspect, flags=[x for x in row["flags"] if x != "workflow"])
        self.assertEqual(paths.assess(thinner)["score"], 75)
        self.assertRaises(ValueError, paths.assess, dict(row, flags=["release"]*2))

    def test_stale_identity_and_lost_evidence_pause_instead_of_falling_back(self):
        row = self.rows[1]
        for changed in [dict(row, domain="example.test"), dict(row, id=7),
                        dict(row, title="Mismatch"), dict(row, sources=row["sources"][1:]),
                        dict(row, merged_rows=2)]:
            with self.subTest(changed=changed["id"]):
                result = channels.plan([changed], PROFILE)["rows"][0]
                self.assertTrue(result["hold"])
                self.assertFalse(result["channels"])
                self.assertRaises(ValueError, channels.brief, changed, "direct")

    def test_cannot_drop_the_title_transfer_hold_or_annotations(self):
        row = dict(self.rows[10], hold="", team="band")
        for key in [None, "flags", "team"]:
            changed = {k:v for k,v in row.items() if k != key}
            self.assertTrue(paths.assess(changed)["hold"])
            self.assertFalse(channels.plan([changed], PROFILE)["rows"][0]["channels"])

    def test_unseen_reviewed_title_has_no_canned_intro_or_copied_text(self):
        row = dict(self.rows[1], studio="Example Studio", title="Example", game="Example",
                   domain="example.test", sources=[{"url":"https://example.test/one"}],
                   question="Unreviewed imported text", flags=["release"])
        routes = channels.plan([row], PROFILE)["rows"][0]["channels"]
        direct = routes["direct"]["approach"]
        self.assertTrue(direct["question"])
        self.assertNotIn("Unreviewed", direct["question"])
        self.assertIsNone(direct["opening"])
        self.assertIsNone(routes["qa"]["targeting"]["priority"])

    def test_rerun_keeps_unsupported_checks_out_of_the_priority_list(self):
        queue = pipeline.scout(self.studied, profile=PROFILE)
        plan = channels.plan(queue, PROFILE)
        questions, openings, unsupported = set(), set(), 0
        self.assertEqual((len(queue), plan["eligible"]), (30, 25))
        for row, result in zip(queue, plan["rows"], strict=True):
            self.assertFalse(result["approved_for_contact"] or row["rights_verified"])
            if result["hold"]:
                self.assertFalse(result["channels"])
                continue
            self.assertEqual(len(result["channels"]), 15)
            for name, route in result["channels"].items():
                ask, proof = route["approach"], route["evidence"]
                self.assertFalse(route["sending_enabled"] or proof["access_verified"])
                if proof["grade"] == "unsupported":
                    self.assertIsNone(route["targeting"]["priority"])
                    self.assertFalse(ask["opening"] or ask["question"])
                    unsupported += 1
                    continue
                self.assertTrue(ask["access_check"])
                self.assertIn(ask["question"], ask["opening"])
                if name != "direct":
                    self.assertIn(proof["source"], row["urls"])
                    self.assertTrue(ask["action"] and ask["stop"] and proof["signal"])
                    self.assertEqual(route["targeting"]["priority"],
                                     row["priority_score"] * paths.SUPPORT[proof["grade"]])
                questions.add(ask["question"])
                openings.add(ask["opening"])
        self.assertEqual((unsupported, len(questions), len(openings)), (325, 50, 50))

    def test_separate_route_questions_test_different_decisions(self):
        scs = channels.plan([self.rows[1]], PROFILE)["rows"][0]["channels"]
        self.assertIn("count", scs["direct"]["approach"]["question"])
        self.assertIn("unbranded junction", scs["qa"]["approach"]["question"])
        archive = channels.brief(self.rows[6], "archive")["approach"]
        self.assertIn("saved renders", archive["opening"])
        self.assertIn("executable", archive["stop"])
        referral = channels.brief(self.rows[9], "freelancer")["approach"]
        self.assertIn("both opt-ins", referral["stop"])

    def test_all_25_supported_pairs_close_when_the_source_identity_or_consent_fails(self):
        for row in self.studied:
            if row["hold"]:
                continue
            path = paths.assess(row)["path"]
            reduced = [s for s in row["sources"] if s["url"] != path["source"]]
            for change in (dict(sources=reduced), dict(domain="other.test"), dict(opt_out=True)):
                with self.subTest(studio=row["studio"], field=next(iter(change))):
                    outcome = channels.plan([dict(row, **change)], PROFILE)["rows"][0]
                    self.assertTrue(outcome["hold"])
                    self.assertFalse(outcome["channels"] or outcome["approved_for_contact"])

    def test_public_build_aborts_on_suppression(self):
        suppression.register(self.rows[1])
        self.assertFalse(channels.plan([self.rows[1]], PROFILE)["eligible"])
        self.assertRaises(ValueError, board.build)

    def test_published_board_and_audit_reproduce_including_negative_findings(self):
        data = board.build()
        self.assertEqual(board.script(data), Path("docs/research.js").read_text(encoding="utf-8"))
        result = json.loads(Path("licensing/route_comparison.json").read_text())
        self.assertEqual(result, data["summary"])
        self.assertEqual(result["approved_for_contact"], 0)
        old, new = result["before"], result["after"]
        self.assertEqual((old["distinct_scores"], new["distinct_scores"]), (1, 10))
        self.assertEqual((old["public_fixes"]["top10"], new["public_fixes"]["top10"]), (10, 9))
        self.assertEqual((old["structured_reports"]["top10"], new["structured_reports"]["top10"]), (6, 6))
        self.assertEqual(set(new["channels"]), {"qa","archive","inbound","tools","publisher","port","freelancer"})
        for r in data["rows"]:
            self.assertFalse({"contact","email","recipient","transcript","validation","secondary"} & r.keys())
            if r["hold"]:
                self.assertFalse({"score","direct","alternative"} & r.keys())
            else:
                self.assertIn(r["timing_source"], r["urls"])
