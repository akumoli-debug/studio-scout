"""Check the public five-studio exercise separately from all operator outcomes."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from studio import cases, checkpoints, offers, review, suppression
from studio.agents import paths
from studio.licensing import network, partner_board


class PartnerBoard(unittest.TestCase):
    def setUp(self):
        root=TemporaryDirectory()
        self.addCleanup(root.cleanup)
        for guard in (patch.object(checkpoints,"ROOT",Path(root.name)/"cases"),
                      patch("socket.socket.connect",side_effect=AssertionError("Offline only"))):
            guard.start()
            self.addCleanup(guard.stop)
        self.records=review.read("licensing/study/new_studios.json")

    def test_new_identities_without_any_catalog_lookup(self):
        frame=review.read("licensing/study/frame.json")
        for key in ("studio","domain","title"):
            self.assertFalse({r[key] for r in frame} & {r[key] for r in self.records})
        with patch.object(paths,"notes",side_effect=AssertionError("Cannot read prepared approaches")):
            trial=partner_board.public_trial()
        self.assertEqual(trial,review.read("licensing/network/current.json"))
        self.assertEqual(partner_board.script(trial),Path("docs/connections.js").read_text(encoding="utf-8"))
        first=review.read("licensing/network/first_run.json")
        self.assertEqual(first["summary"],trial["summary"])
        self.assertEqual(first["decline_scenarios"],trial["decline_scenarios"])
        self.assertEqual(trial["summary"]["relationships"],6)
        self.assertEqual(trial["without_credits"]["with_partner"],0)
        self.assertEqual(trial["without_credits"]["direct"],4)
        self.assertEqual([len(p["additional"]) for p in trial["partners"]],[2,1,0,0])

    def test_hold_avoids_double_count_and_removes_two_intermediaries(self):
        data=partner_board.public_trial()
        self.assertEqual(sum(len(r["links"]) for r in self.records),8)
        held=[s for s in data["studios"] if s["hold"]]
        self.assertEqual(len(held),1)
        self.assertFalse(held[0]["routes"])
        self.assertNotIn("direct",held[0])
        self.assertFalse(any(held[0]["studio"] in p["studios"] for p in data["partners"]))
        self.assertTrue(all(not r["approved_for_contact"] for r in data["studios"]))

    def test_two_lost_partners_leave_backups_and_excluded_companies_stay_out(self):
        data=network.experiment(self.records,dict(declined_partners=["Hooded Horse","QLOC"],
                                existing=["Sandfall Interactive"]))
        self.assertEqual(data["summary"]["with_partner"],1)
        self.assertEqual(data["partners"][0]["studios"],["Unfrozen"])
        self.assertEqual(data["decline_scenarios"][0]["remaining"],0)

    def test_public_build_stops_if_a_partner_withdraws(self):
        suppression.register({"studio":"QLOC"})
        self.assertRaises(ValueError,partner_board.public_trial)

    def test_queue_can_start_review_but_no_public_evidence_confers_permission(self):
        queue=network.research_queue(self.records)
        row=next(i for i,s in enumerate(queue,1) if s["studio"]=="Sandfall Interactive")
        cases.new("org-300",queue,row,channel="qa",method="partner",approach="narrow",profile=offers.PILOT)
        record=review.read(checkpoints.ROOT/"org-300"/"opportunity.json")
        self.assertIsNone(record["route"]["partner_opt_in"])
        self.assertIsNone(record["route"]["mandate_ref"])
        self.assertIsNone(record["route"]["permission_ref"])
        self.assertIsNone(record["prospect"]["profile_fit_ref"])
        self.assertNotIn("evidence_pack",record["prospect"])
        self.assertIsNone(record["terms"]["pilot_fixes"])
        held=next(i for i,r in enumerate(queue,1) if r["hold"])
        self.assertRaises(ValueError,cases.new,"org-301",queue,held,channel="port")
