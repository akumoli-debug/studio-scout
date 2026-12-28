"""Buyer work stays outside authority, outreach, price limits and acceptance."""
from dataclasses import replace
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from studio import checkpoints
from studio.buyer_tasks import ARMS,FULL
from studio.licensing import buyer_model as model, buyer_trial as lab, commercial_market as old
from studio.licensing.buyer_view import render


class BuyerModel(unittest.TestCase):
    def setUp(self):
        folder=TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        for guard in (patch.object(checkpoints,"ROOT",self.root/"private"),
                      patch("socket.socket.connect",side_effect=AssertionError("Offline only")),
                      patch("studio.connectors._http",side_effect=AssertionError("Offline only"))):
            guard.start()
            self.addCleanup(guard.stop)
        _,_,self.pool,self.methods=lab.holder_trial.frame()
        c=old.prepare(self.pool,self.methods,41,0).calls[0]
        self.call=replace(c,day=15,verified=True,indication="high",econ=replace(c.econ,tight_cap=60),
                          situation=replace(c.situation,draws=(.15,)*26))

    def case(self,index=None,value=.999999):
        c=self.call
        if index is not None:
            draws=list(c.situation.draws)
            draws[index]=value
            c=replace(c,situation=replace(c.situation,draws=tuple(draws)))
        return model.encounter(c,Random(42))

    def test_original_wave_exact_and_fresh_draws_disjoint(self):
        original=json.loads(Path("commercial_lab/run/results.json").read_text())
        seeds=lab.REFERENCE+lab.VALIDATION+lab.REPLICATION
        self.assertEqual(len(seeds),len(set(seeds)))
        self.assertEqual(len(lab.VALIDATION),len(lab.REPLICATION))
        self.assertEqual(lab.REFERENCE,tuple(original["followup"]["seeds"]+original["replication"]["seeds"]))
        diag=lab.Diagnosis()
        for previous in ("followup","replication"):
            record=original[previous]
            totals=lab.Totals()
            for seed in record["seeds"]:
                for rep in range(1000):
                    batch,entries=model.batch(self.pool,self.methods,seed,rep)
                    totals.add(batch,entries,"control")
                    for e in entries:
                        diag.add(e)
            result=totals.row("control",totals)
            ref=record["scenarios"][1]["rows"]["both"]
            for key in (*lab.STAGES,"minutes","contacted","accepted180","failed_units","empty"):
                self.assertEqual(result[key],ref[key])
            self.assertEqual(result["accrued_units"],ref["units"])
            self.assertEqual(result["stops"],ref["reasons"])
        data=diag.output(totals)
        self.assertEqual((data["decisions"],data["declines"],data["extra"],data["prevented"]),(9056,1811,127,319))

    def test_all_arms_respect_original_vetoes(self):
        holds={0:"manual_outreach_hold",5:"fit_unverified",6:"fit_unverified",8:"no_scope",10:"no_qualified_quote",
               11:"manual_terms_hold",12:"commercial_decline",17:"rights_or_recipient_hold",18:"rights_or_recipient_hold",
               22:"delivery_failed",24:"failed_reproduction",25:"manual_final_hold"}
        for arm in ARMS:
            for index,expected in holds.items():
                with self.subTest(arm=arm,gate=index):
                    e=self.case(index,0 if index==0 else .999999)
                    path=model.decide(e,arm).path
                    self.assertEqual(path.reason,expected)
                    self.assertFalse(path.accepted(365))
            missing=model.encounter(replace(self.call,verified=False),Random(40))
            self.assertEqual(model.decide(missing,arm).path.reason,"missing_authority")
            good=model.decide(self.case(),arm)
            self.assertTrue(good.path.accepted(365))
            self.assertEqual(good.units,100)

    def test_budget_is_not_a_voluntary_decline_and_never_charges_buyer_work(self):
        e=self.case()
        world=model.STRESS["tight"]
        for arm in ARMS:
            r=model.decide(e,arm,world)
            self.assertEqual(r.path.reason,"budget_hold")
            self.assertEqual(r.units,0)
        self.assertEqual(model.decide(e,"buyer",world),model.decide(e,"control",world))
        self.assertEqual(model.decide(self.case(11),FULL,world).path.reason,"manual_terms_hold")
        totals=lab.Totals()
        totals.add(old.Batch((e.call,),1,0),[e],FULL,world)
        result=totals.row(FULL,totals)
        self.assertEqual((result["decisions"],result["declines"]),(0,0))
        self.assertIsNone(result["hours"])
        self.assertIsNone(result["decline_rate"])

    def test_each_task_only_changes_its_stage_and_charges_only_when_reached(self):
        e=self.case()
        original=e.prior
        for arm,pos in (("scope",1),("quote",2),("buyer",3)):
            r=model.decide(e,arm)
            minutes,days=model.WORK[arm]
            self.assertEqual(r.path.days[:pos],original.path.days[:pos])
            self.assertEqual(r.path.days[pos:],tuple(d+days for d in original.path.days[pos:]))
            self.assertEqual(r.minutes,original.minutes+minutes)
        for pos,name in ((8,"quote"),(10,"buyer"),(11,"buyer")):
            c=self.case(pos)
            self.assertEqual(model.decide(c,name),c.prior)
        lost=self.case(12)
        self.assertEqual(model.decide(lost,"buyer").minutes,lost.prior.minutes+model.WORK["buyer"][0])

    def test_fixed_response_hypothesis_does_not_compound_or_override_caps(self):
        e=replace(self.case(),relevance_draws=(.1,)*3,duplicate_draws=(.3,)*3)
        for i in range(3):
            self.assertAlmostEqual(model.adjusted(.8,i,e,model.MODERATE),.86)
            self.assertEqual(model.adjusted(.8,i,e,model.STRESS["overlap"]),.8)
            self.assertEqual(model.adjusted(0,i,e,model.MODERATE),0)
            self.assertEqual(model.adjusted(1,i,e,model.MODERATE),1)
        same=lab.UNIFORM[e.call.need]
        other=lab.UNIFORM[e.alternate_need]
        self.assertAlmostEqual(model.adjusted(.8,2,e,same),.86)
        self.assertAlmostEqual(model.adjusted(.8,2,e,other),.784)
        self.assertAlmostEqual(model.adjusted(.8,2,replace(e,relevance_draws=(.9,)*3),other),.86)

    def test_changing_fee_rechecks_the_seller_too(self):
        e=self.case()
        cap=model.terms_for(e,model.STRESS["cap"])
        self.assertGreater(cap.buyer,e.terms.buyer)
        self.assertLess(cap.quote,e.terms.quote)
        borderline=self.case(10,(e.terms.quote+cap.quote)/2)
        self.assertEqual(borderline.prior.path.reason,"accepted")
        self.assertEqual(model.decide(borderline,"control",model.STRESS["cap"]).path.reason,"no_qualified_quote")

    def test_neutral_cost_only_and_matched_comparisons(self):
        report=lab.experiment(5)
        self.assertEqual((report["total"],report["eligible"],report["holds"]),(30,25,5))
        flat=next(r for r in report["sensitivity"] if r["key"]=="flat")
        self.assertEqual(flat["combined"]["stops"],flat["control"]["stops"])
        self.assertGreater(flat["combined"]["minutes"],flat["control"]["minutes"])
        for p in report["panels"].values():
            ref=p["rows"]["control"]
            self.assertEqual(set(p["rows"]),set(ARMS))
            for r in p["rows"].values():
                self.assertEqual(r["contacted"],ref["contacted"])
                self.assertEqual(r["called"],ref["called"])
                self.assertEqual(r["improved"]-r["worsened"],ref["empty"]-r["empty"])
                self.assertLessEqual(r["accepted"],r["signed"])
                self.assertLessEqual(r["signed"],r["quoted"])
                self.assertEqual(r["decisions"]+r["stops"].get("manual_terms_hold",0),r["quoted"])
            self.assertAlmostEqual(p["interaction"],sum(p["rows"][k]["delta"] for k in model.TASKS)
                                   -p["rows"][FULL]["delta"])

    def test_report_repeats_without_network_outreach_or_real_feedback(self):
        a,b=self.root/"one",self.root/"two"
        report=lab.save(a,1)
        lab.save(b,1)
        self.assertFalse(checkpoints.ROOT.exists())
        self.assertTrue(report["synthetic"])
        self.assertFalse(any(report[k] for k in ("approved_for_contact","purchase_enabled","sending_enabled","automatic_activation")))
        for path in a.iterdir():
            self.assertEqual(path.read_bytes(),(b/path.name).read_bytes())
        self.assertRaises(ValueError,lab.save,a,1)
        self.assertRaises(ValueError,lab.experiment,True)
        self.assertNotIn("</script><script>bad",render(dict(report,extra="</script><script>bad")))
        self.assertNotIn("fetch(",render(report))
        self.assertNotIn("innerHTML",render(report))
