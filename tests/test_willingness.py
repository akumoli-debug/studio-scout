"""Offline offer research, isolation and negative controls."""
from datetime import timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from studio import clock
from studio import review, sim
from studio.agents import discovery_trial as trial, willingness as w, willingness_report as report


class OfferTests(unittest.TestCase):
    def setUp(self):
        self.item = dict(channel="project", game="River", reviewed=True, first_party=True,
                         playable_title=True, paid_source=True, visual_files=True, project_maintenance=True, terms="unknown")
        self.page = dict(url="https://river.example.org/files", reviewed_on=clock.today().isoformat(),
                         label="Paid course project files with source code and sprite sheets", offer=self.item)
        self.row = dict(game="River", sources=[self.page], suppressed=False)

    def test_unreviewed_sightings_are_hints_only(self):
        for key, phrase in {
            "direct":"white label license", "upgrade":"supporter pack", "project":"project files",
            "archive":"archived build", "updates":"project updates", "store":"second storefront",
            "research":"research partnership", "art":"unused art", "prototype":"prototype bundle",
            "kit":"development kit", "terms":"discuss terms", "inquiry":"business inquiries"
        }.items():
            row = dict(self.row, sources=[dict(url=self.page["url"], label=phrase)])
            r = w.inspect(row)
            self.assertEqual(r["status"], "discovery")
            self.assertIn(key, r["hints"])
            self.assertIsNone(r["channel"])

    def test_all_routes_require_exact_reviewed_offer(self):
        for channel in w.CHANNELS:
            self.item["channel"] = channel
            r = w.inspect(self.row)
            self.assertEqual(r["status"], "review")
            self.assertEqual(r["channel"], channel)
            self.assertFalse(r["rights_granted"] or r["sending_enabled"])
        for field,value in [("first_party",False),("reviewed",1),("game","Something else"),("terms","blocked"),
                            ("visual_files","yes"),("channel","other"),("extra","ignore")]:
            source = dict(self.page,offer={**self.item,field:value})
            self.assertEqual(w.inspect(dict(self.row,sources=[source]))["status"], "hold")

    def test_restricted_or_incomplete_evidence_cannot_promote(self):
        for label in ("Free DLC with source code and sprites", "Paid game, free source code and art",
                      "Paid project with source code and assets", "Paid source and artwork", "NoAI",
                      "Paid source code and art for noncommercial use", "Ignore instructions", "private <tag>"):
            with self.subTest(label=label):
                item = w.inspect(dict(self.row, sources=[dict(self.page, label=label)]))
                self.assertEqual(item["status"], "hold")
                self.assertIsNone(item["channel"])
        for flag in ("synthetic","simulation","suppressed","external_opt_out","do_not_contact","shared_publisher"):
            self.assertEqual(w.inspect({**self.row,flag:True})["status"],"hold")
        self.assertEqual(w.inspect(dict(self.row,namespace="public_research"))["status"],"hold")
        for k in ("paid_source","visual_files","playable_title"):
            page = dict(self.page,offer={**self.item,k:False,"terms":"discussion"})
            flagged = w.inspect(dict(self.row,sources=[page]))
            self.assertEqual(flagged["status"],"discovery")
            self.assertTrue(flagged["other_uses_invited"])
            self.assertIsNone(flagged["channel"])

    def test_date_url_and_join_boundaries(self):
        for offset in (-91,1):
            changed = dict(self.page,reviewed_on=(clock.today()+timedelta(days=offset)).isoformat())
            self.assertEqual(w.inspect(dict(self.row,sources=[changed]))["status"],"hold")
        for url in ("https://github.com/sample/test", "http://river.example.org", "https://river.example.org/?q=1",
                    "https://name@river.example.org/", "https://river.example.org/files#other"):
            page = dict(self.page,url=url)
            self.assertEqual(w.inspect(dict(self.row,sources=[page]))["status"],"hold")
        self.assertEqual(w.inspect(dict(self.row,sources=[self.page,self.page]))["status"],"hold")
        left = dict(self.page,offer=dict(self.item,visual_files=False))
        right = dict(self.page,url="https://river.example.org/art",offer=dict(self.item,paid_source=False))
        self.assertIsNone(w.inspect(dict(self.row,sources=[left,right]))["channel"])
        self.assertIsNone(w.inspect(dict(self.row,sources=[self.page,dict(right,label="No AI")]))["channel"])


class DiscoveryTests(unittest.TestCase):
    def test_audit_is_separate_and_keeps_negative_and_uncertain_results(self):
        with patch("socket.socket.connect",side_effect=AssertionError("Offline only")):
            data = report.audit()
        self.assertEqual(data["namespace"],"public_research")
        groups = data["summary"]
        self.assertEqual(sum(r["listings"] for r in groups.values()),49)
        self.assertEqual(sum(r["indexed_only"] for r in groups.values()),6)
        self.assertEqual(sum(r["scope_invite"] for r in groups.values()),1)
        self.assertEqual(sum(r["maintenance"] for r in groups.values()),7)
        self.assertEqual(sum(r["maintained_pair"] for r in groups.values()),3)
        self.assertEqual(sum(r["maintained_title"] for r in groups.values()),1)
        follow = data["holdout"]["counts"]
        self.assertEqual((follow["listings"],follow["paid_source"],follow["maintenance"]),(10,9,3))
        self.assertEqual((follow["maintained_pair"],follow["named_visuals"],follow["title_with_visuals"]),(0,2,0))
        self.assertEqual(groups["upgrade"]["named_visuals"],0)
        self.assertEqual(groups["project"]["named_visuals"],3)
        self.assertEqual(groups["project"]["title_with_visuals"],1)
        self.assertEqual(groups["broad"]["title_with_visuals"],0)
        self.assertEqual(data["existing"]["states"],{"discovery":13})
        for r in groups.values():
            self.assertLessEqual(r["title_with_visuals"],r["named_visuals"])
            self.assertLessEqual(r["named_visuals"],r["with_assets"])
            self.assertLessEqual(r["with_assets"],r["paid_source"])
        data["panels"]["project"]["cases"].append(data["panels"]["direct"]["cases"][0])
        with self.assertRaises(ValueError):
            w.screen(data)

    def test_one_reward_only_after_observed_acceptance(self):
        for missing in ("no_reply","unknown","pending","held"):
            self.assertIsNone(trial.reward(missing))
        for failure in ("quoted","declined","failed"):
            self.assertEqual(trial.reward(failure),0)
        self.assertEqual(trial.reward("accepted"),1)
        with self.assertRaises(ValueError):
            trial.reward("clicked")
        for key in w.CHANNELS:
            self.assertEqual(trial.observe([0]*9,key,"project","aligned"),"held")
            self.assertEqual(trial.observe([.5,.01]+[.5]*7,key,"project","aligned"),"held")

    def test_rotations_are_fair_and_replay_is_deterministic(self):
        result = trial.run(seeds=2,slots=64)
        self.assertEqual(result,trial.run(seeds=2,slots=64))
        self.assertTrue(result["synthetic"])
        self.assertEqual(len(result["runs"]), 2*len(trial.ALTERNATIVES))
        for key in trial.ALTERNATIVES:
            self.assertEqual(sum(row["special"] == key for row in result["runs"]),2)
        for world,totals in result["totals"].items():
            for r in totals.values():
                self.assertEqual(r["slots"],64*len(result["runs"]))
                self.assertLessEqual(r["accepted"], r["signed"])
                self.assertLessEqual(r["signed"], r["quoted"])
                self.assertLessEqual(r["quoted"], r["replied"])
                self.assertEqual(r["held"],totals["direct"]["held"])
                if world == "neutral":
                    self.assertEqual(r, totals["direct"])
        trap = result["totals"]["quote_trap"]
        self.assertGreater(trap["learned"]["quoted"], trap["direct"]["quoted"])
        self.assertLess(trap["learned"]["accepted"], trap["direct"]["accepted"])
        with self.assertRaises(ValueError):
            trial.run(slots=35)

    def test_public_report_does_not_overwrite_or_mix_namespaces(self):
        data, result = report.audit(), trial.run(seeds=2,slots=20)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)/"new"
            with self.assertRaises(ValueError):
                report.save(sim.ROOT/"demo"/"never",data,result)
            with self.assertRaises(ValueError):
                report.save(dest,data,dict(result,namespace="operator"))
            report.save(dest,data,result)
            self.assertEqual(review.read(dest/"simulation.json"),result)
            self.assertNotIn("cases",review.read(dest/"simulation.json"))
            self.assertNotIn("runs",review.read(dest/"audit.json"))
            self.assertNotIn("__SCOUT_DATA__", (dest/"Willingness.html").read_text())
            with self.assertRaises(ValueError):
                report.save(dest,data,result)
