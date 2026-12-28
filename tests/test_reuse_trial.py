"""Regression checks for the matched overlap experiment and the bounded planner."""
from dataclasses import replace
import json
from pathlib import Path
from random import Random
import tempfile
import unittest
from unittest.mock import patch

from studio import checkpoints, reuse_tasks as tasks
from studio.licensing import buyer_model as buyer, reuse_model as model, reuse_trial as trial
from studio.licensing.reuse_view import render


class PreparationExperiment(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for guard in (patch.object(checkpoints,"ROOT",self.root/"private"),
                      patch("socket.socket.connect",side_effect=AssertionError("Offline only")),
                      patch("studio.connectors._http",side_effect=AssertionError("Offline only"))):
            guard.start()
            self.addCleanup(guard.stop)
        _,_,self.pool,self.methods=trial.holder_trial.frame()
        c=buyer.market.prepare(self.pool,self.methods,41,0).calls[0]
        self.call=replace(c,day=15,verified=True,indication="fixed",
                          situation=replace(c.situation,draws=(.1,)*26))
        self.signals=(model.Draws(.1,((.7,.5,.2,.5),(.8,.6,.1,.3))),)*3

    def case(self,index=None,value=.99999,verified=True):
        c=replace(self.call,verified=verified)
        if index is not None:
            draws=list(c.situation.draws)
            draws[index]=value
            c=replace(c,situation=replace(c.situation,draws=tuple(draws)))
        return replace(buyer.encounter(c,Random(42)),duplicate_draws=(.1,)*3,relevance_draws=(.2,)*3)

    def test_planner_cannot_skip_an_unproven_primary_or_choose_two_gaps(self):
        for stage in tasks.STAGES:
            a,b,c=tasks.options(stage,"proof")
            self.assertEqual(tasks.choose(stage,[],[b,c],"proof"),a)
            self.assertEqual(tasks.choose(stage,[a],[c,b],"proof"),b)
            self.assertEqual(tasks.choose(stage,[a,b],[c],"proof"),c)
            self.assertIsNone(tasks.choose(stage,[a],[],"proof"))
            self.assertRaises(ValueError,tasks.choose,stage,[b],[b],"proof")
            self.assertRaises(ValueError,tasks.choose,stage,["outside"],[],"proof")
        self.assertRaises(ValueError,tasks.choose,"buyer",[],[],None)

    def test_selector_only_receives_visible_flags_and_never_uses_an_outcome(self):
        useful=model.Draws(.1,((.8,.2,.01,.5),(.8,.2,.01,.5)))
        duplicate=model.Draws(.1,((.1,.2,.01,.5),(.1,.2,.01,.5)))
        first,items=model.observe(.2,useful,model.BASE)
        second,other=model.observe(.2,duplicate,model.BASE)
        self.assertNotEqual(items,other)
        self.assertEqual(first,second)
        for stage in tasks.STAGES:
            self.assertEqual(model.select(stage,"budget",first,True),1)
            self.assertEqual(model.select(stage,"budget",second,True),1)
            self.assertIsNone(model.select(stage,"budget",first,False))
        self.assertEqual(model.select("scope","proof",model.FileView(False,(True,True)),True),0)

    def test_same_mandatory_stops_for_every_strategy(self):
        stops={0:"manual_outreach_hold",5:"fit_unverified",6:"fit_unverified",8:"no_scope",
               10:"no_qualified_quote",11:"manual_terms_hold",12:"commercial_decline",
               17:"rights_or_recipient_hold",18:"rights_or_recipient_hold",22:"delivery_failed",
               24:"failed_reproduction",25:"manual_final_hold"}
        for index,reason in stops.items():
            e=self.case(index,0 if index==0 else .999999)
            for plan in model.LABELS:
                r=model.simulate(e,self.signals,plan)
                self.assertEqual(r.outcome.path.reason,reason)
                self.assertFalse(r.outcome.path.accepted(365))
                self.assertEqual(r.deferred,8 if index in (5,6) and plan not in ("control","reuse") else 0)
                if index in (0,5,6):
                    self.assertFalse(r.steps)
                if index in (8,10,11):
                    self.assertEqual(len(r.steps),1 if index==8 else 2)
        for plan in model.LABELS:
            e=self.case(verified=False)
            r=model.simulate(e,self.signals,plan)
            self.assertEqual(r.outcome,e.prior)
            self.assertEqual(r.outcome.path.reason,"missing_authority")
            self.assertFalse(r.steps)

    def test_no_second_draw_and_all_accounting_stays_conditional(self):
        e=self.case()
        base=model.simulate(e,self.signals,"control")
        reuse=model.simulate(e,self.signals,"reuse")
        new=model.simulate(e,self.signals,"targeted")
        self.assertEqual(base.outcome,buyer.decide(e,buyer.FULL,buyer.STRESS["overlap"]))
        self.assertEqual(base.outcome.path,reuse.outcome.path)
        self.assertEqual(base.outcome.path,new.outcome.path)
        self.assertEqual(base.outcome.minutes-reuse.outcome.minutes,43-3*2)
        self.assertEqual(base.outcome.minutes-new.outcome.minutes,43-3*2-8-6-7)
        self.assertEqual(sum(t.redirected for t in new.steps),3)
        self.assertFalse(any(t.remaining for t in new.steps))
        self.assertEqual(e.duplicate_draws,(.1,)*3)
        # The same voluntary scope draw can pass only when the chosen task
        # covers new information. A repeated supplement has no benefit.
        borderline=self.case(8,e.scope+(1-e.scope)*.15)
        for arm in ("control","reuse","defer","quote","buyer"):
            self.assertEqual(model.simulate(borderline,self.signals,arm).outcome.path.reason,"no_scope")
        self.assertTrue(model.simulate(borderline,self.signals,"targeted").outcome.path.accepted(365))
        shared=model.STRESS["same"][2]
        self.assertEqual(model.simulate(borderline,self.signals,"targeted",shared).outcome.path.reason,"no_scope")

    def test_uncovered_work_keeps_cost_and_ignores_extraneous_questions(self):
        e=replace(self.case(),duplicate_draws=(.99,)*3)
        old=model.simulate(e,self.signals,"control")
        new=model.simulate(e,self.signals,"targeted")
        self.assertEqual(old.outcome.path,new.outcome.path)
        self.assertTrue(all(t.full and not t.redirected for t in new.steps))
        self.assertEqual(new.outcome.minutes,old.outcome.minutes+6)

    def test_mistaken_match_can_displace_useful_preparation(self):
        e=replace(self.case(),duplicate_draws=(.9,)*3)
        hidden=(model.Draws(.01,((.9,.5,.99,.5),)*2),)*3
        wrong=model.STRESS["wrong"][2]
        with patch.object(buyer,"adjusted",wraps=buyer.adjusted) as adjust:
            trial=model.simulate(e,hidden,"targeted",wrong)
        self.assertTrue(all(not s.full and not s.redirected for s in trial.steps))
        self.assertEqual(adjust.call_args.args[2].duplicate_draws,(0.,)*3)
        self.assertEqual(model.simulate(e,hidden,"targeted").outcome.path,
                         buyer.decide(e,buyer.FULL,model.OVERLAP).path)

    def test_adverse_extra_question_can_lose_a_previously_good_case(self):
        e=replace(self.case(8,self.case().scope*.93),relevance_draws=(.9,.1,.1))
        adverse=model.STRESS["friction"][2]
        self.assertTrue(model.simulate(e,self.signals,"control").outcome.path.accepted(365))
        self.assertTrue(model.simulate(e,self.signals,"buyer",adverse).outcome.path.accepted(365))
        self.assertEqual(model.simulate(e,self.signals,"scope",adverse).outcome.path.reason,"no_scope")

    def test_matched_replay_and_isolated_costs(self):
        report=trial.experiment(2)
        self.assertEqual((report["total"],report["eligible"],report["holds"]),(30,25,5))
        seeds=trial.REFERENCE+trial.VALIDATION+trial.REPLICATION
        self.assertEqual(len(seeds),len(set(seeds)))
        for panel in report["panels"].values():
            base=panel["rows"]["control"]
            for k,row in panel["rows"].items():
                self.assertEqual(row["called"],base["called"])
                self.assertEqual(row["contacted"],base["contacted"])
                self.assertEqual(base["empty"]-row["empty"],row["improved"]-row["worsened"])
                self.assertLessEqual(row["accepted"],row["signed"])
                self.assertLessEqual(row["signed"],row["quoted"])
                self.assertEqual(row["stages"]["scope"]["reached"],base["stages"]["scope"]["reached"])
                for s in row["stages"].values():
                    self.assertEqual(s["full"]+s["reused"],s["reached"])
                    self.assertLessEqual(s["redirected"],s["reused"])
                    self.assertLessEqual(s["remaining"],s["duplicate"])
                if k in ("reuse","defer"):
                    self.assertEqual(base["stops"],row["stops"])
            self.assertEqual(base["minutes"]-panel["rows"]["defer"]["minutes"],
                             panel["rows"]["defer"]["deferred_minutes"])
        pool=report["panels"]["pooled"]["rows"]
        stress={s["key"]:s["row"] for s in report["stress"]}
        for k in ("same","missing"):
            self.assertEqual(stress[k]["stops"],pool["control"]["stops"])
        self.assertEqual(stress["slow"]["stops"],pool["targeted"]["stops"])
        self.assertGreater(stress["slow"]["minutes"],pool["targeted"]["minutes"])

    def test_deterministic_read_only_report(self):
        a,b=self.root/"a",self.root/"b"
        report=trial.save(a,1)
        trial.save(b,1)
        for f in a.iterdir():
            self.assertEqual(f.read_bytes(),(b/f.name).read_bytes())
        self.assertFalse(checkpoints.ROOT.exists())
        self.assertRaises(ValueError,trial.save,a,1)
        self.assertRaises(ValueError,trial.experiment,True)
        self.assertTrue(report["synthetic"] and report["human_review_only"])
        self.assertFalse(report["sending_enabled"] or report["purchase_enabled"] or report["automatic_activation"])
        page=render(dict(report,example="</script><script>invalid"))
        self.assertNotIn("</script><script>invalid",page)
        self.assertNotIn("innerHTML",page)
        self.assertNotIn("fetch(",page)
        self.assertIn("default-src 'none'",page)
