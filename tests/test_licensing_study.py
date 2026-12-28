"""Local evidence checks and entirely synthetic training. No providers or live cases."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from studio import review, supply
from studio.licensing import agents, arena
from studio.licensing.__main__ import STUDY, build, desk, growth_preview
from studio.coach import WAVES, STRATEGIES


def reviewed_calls():
    cells = {s:{w:dict(cleared=0,blocked=0,pending=0) for w in WAVES} for s in STRATEGIES}
    cells["ask"]["initial"]["blocked"] = 1
    def group(topic):
        return dict(companies=1,cards=[dict(topic=topic,companies=1,unreviewed=0,
                    outcomes=dict(cleared=0,blocked=1,pending=0),scores=cells)])
    return dict(namespace="operator",motions=dict(growth=group("proof"),publisher=group("security")))


class Study(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket.connect", "socket.getaddrinfo", "studio.connectors._http",
                     "studio.connectors.clay_push", "subprocess.run"):
            p = patch(name,side_effect=AssertionError("No network, providers or subprocesses"))
            p.start()
            self.addCleanup(p.stop)
        self.date, self.rows = desk()

    def test_same_30_old_scorer_reused_no_qualification(self):
        with patch("studio.supply.score",wraps=supply.score) as scorer:
            _, rows = desk()
        self.assertEqual(scorer.call_count,30)
        self.assertEqual(len({c["domain"] for c in rows}),30)
        self.assertEqual(sorted(c["old_rank"] for c in rows),list(range(1,31)))
        self.assertEqual(sum(c["rank"] is None for c in rows),5)
        for c in rows:
            self.assertFalse(c["verified_supplier"] or c["rights_verified"] or c["sending_enabled"])
            self.assertEqual(c["score"],arena.Profile.make(c["flags"],c["team"]=="band").points)
            self.assertEqual(c["old_score"],12*len(set(c["flags"]) & set(supply.SLOTS)))
        self.assertEqual(len(arena.profiles(rows)),25)

    def test_holdout_cannot_change_rank_or_training_inputs(self):
        before = arena.profiles(self.rows)
        key = [(r["id"],r["rank"]) for r in self.rows]
        for name,field in [("holdout","validation"),("secondary","secondary")]:
            observed = review.read(STUDY/(name+".json"))
            summary = agents.adjudicate(self.rows,observed,field)
            self.assertEqual(summary["overlap"],7)
            self.assertEqual(summary["removed"],1)
            self.assertEqual(summary["old_common"],summary["new"])
            for row in observed:
                row["found"] = False
            self.assertEqual(agents.adjudicate(self.rows,observed,field)["available"],0)
        self.assertEqual(key,[(r["id"],r["rank"]) for r in self.rows])
        self.assertEqual(before,arena.profiles(self.rows))
        self.assertFalse(hasattr(before[0],"studio"))

    def test_research_input_guards(self):
        seed = review.read(STUDY/"evidence.json")
        frame = review.read(STUDY/"frame.json")
        for prior in (frame[0]["studio"].lower(),frame[-1]["domain"]):
            with self.assertRaises(ValueError):
                agents.discover(frame,prior)
        for change in (dict(urls=["http://wrong.example"]),dict(urls=["https://github.com/example"]),
                       dict(raw_transcript="forbidden"),dict(flags=["magic"]),dict(id=2)):
            raw = deepcopy(seed)
            raw["entries"][0].update(change)
            with self.assertRaises(ValueError):
                agents.research(frame,raw)
        with self.assertRaises(ValueError):
            agents.research(frame,dict(seed,namespace="operator"))

    def test_hard_veto_precedes_any_optimization(self):
        for flag in ("suppressed","opt_out","do_not_contact","external_opt_out"):
            raw = review.read(STUDY/"evidence.json")
            raw["entries"][0][flag] = True
            raw["entries"][1]["exclusion"] = "template"
            for row in agents.research(review.read(STUDY/"frame.json"),raw,agents.Coach("proof")):
                if row["id"] in (1,2):
                    self.assertTrue(row["hold"])
                    self.assertIsNone(row["rank"])
                    self.assertIsNone(row["old_rank"])

    def test_only_reviewed_growth_context_can_change_a_shadow_preview(self):
        preview = growth_preview(reviewed_calls())
        self.assertEqual(preview["supplier_blocker"],"security")
        self.assertTrue(all(c["question"].startswith("Metadata only") for c in preview["proposed"]))
        self.assertFalse(preview["automatic_activation"] or preview["sending_enabled"])
        # The only cited replay already leads this panel. A proof request changes
        # the question without forcing a fake reordering.
        self.assertTrue(all(c["position"]==c["old_position"] for c in preview["proposed"]))
        change = reviewed_calls()
        change["motions"]["growth"]["cards"][0]["topic"] = "isolation"
        self.assertTrue(any(c["position"]!=c["old_position"] for c in growth_preview(change)["proposed"]))
        with self.assertRaises(ValueError):
            growth_preview(dict(reviewed_calls(),namespace="simulation"))
        self.assertEqual(desk()[1],self.rows)

    def test_learners_distinguish_unchanged_actions_and_wait_for_support(self):
        for agent in arena.ARMS:
            short = arena.learn(7,"Aligned",agent,2)
            self.assertFalse(short["changed"])
            self.assertEqual(short["history"][0]["cycle"],1+arena.DELAY)
            result = arena.learn(41,"Aligned",agent,16)
            for b in result["history"]:
                self.assertEqual(b["assigned"], b["observed"]+b["identical"]+b["unknown"])
                if b["active"]:
                    self.assertGreaterEqual(b["observed"],arena.SUPPORT)
                    self.assertGreater(b["wins"],b["losses"])
            if agent in ("Discovery","Targeting","Evidence"):
                self.assertGreater(result["history"][-1]["identical"],0)
            self.assertLessEqual(result["online"]["variant"], result["online"]["trials"]-2*arena.BATCH)
        for stage in ("unknown","blocked"):
            self.assertIsNone(arena.reward(stage))
        for stage in ("failed_scope","quoted","signed"):
            self.assertEqual(arena.reward(stage),0)
        self.assertEqual(arena.reward("accepted"),1)

    def test_frozen_and_retrained_are_paired_across_worlds(self):
        pool = arena.profiles(self.rows)
        with self.assertRaises(ValueError):
            arena.run(self.rows,seeds=2)
        result, logs = arena.run(pool,seeds=3,cycles=8)
        self.assertEqual((result,logs),arena.run(pool,seeds=3,cycles=8))
        self.assertFalse(result["automatic_activation"] or result["sending_enabled"])
        self.assertEqual(result["namespace"],"simulation")
        for w in result["worlds"]:
            self.assertEqual(w["wins"]+w["ties"]+w["losses"],3)
            self.assertEqual(len({s["slots"] for s in w["policies"].values()}),1)
            if w["name"]=="Neutral":
                self.assertTrue(all(p==w["policies"]["fixed"] for p in w["policies"].values()))
            for p in w["policies"].values():
                counts = [p[k] for k in ("slots","scoped","quoted","signed","accepted","repeat")]
                self.assertEqual(counts,sorted(counts,reverse=True))

    def test_dashboard_payload_inert_and_outdir_immutable(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)/"test"
            report = build(root,seeds=2,cycles=2)
            html = (root/"Study.html").read_text()
            stored = html.split('id="study">',1)[1].split("</script>",1)[0]
            self.assertEqual(report,json.loads(stored))
            self.assertEqual(report,review.read(root/"study.json"))
            self.assertNotIn("__STUDY_DATA__",html)
            self.assertNotIn("fetch(",html)
            self.assertTrue(review.read(root/"learning.json")["synthetic"])
            with self.assertRaises(ValueError):
                build(root,seeds=2,cycles=2)
            with self.assertRaises(ValueError):
                build(STUDY/"other")
