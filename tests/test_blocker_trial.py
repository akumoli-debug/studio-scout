"""Synthetic checks of issue separation, eligibility and cost accounting."""
from dataclasses import replace
import json
from pathlib import Path
from random import Random
import tempfile
import unittest
from unittest.mock import patch

from studio import checkpoints
from studio.licensing import blocker_trial as trial, blocker_model as model


class BlockerTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name)
        for guard in (patch.object(checkpoints, "ROOT",self.folder/"private"),
                      patch("socket.socket.connect",side_effect=AssertionError("No network"))):
            guard.start()
            self.addCleanup(guard.stop)
        _,_,self.pool,self.labels=model.holder.frame()
        self.poolcase=next(model.holder.cases(self.pool,self.labels,41,0))
        self.s=replace(self.poolcase.situation,draws=(.1,)*26)
        a=replace(self.poolcase.access,direct=.99,freelancer=.99,inbound=.99,candidate=.99,permission=.99)
        self.gap=replace(self.poolcase,situation=self.s,access=a,draws=(.9,.9,.9))
        self.call=model._additional_call(self.s,15,Random(41))

    def test_denial_unknown_and_existing_route_never_create_an_extra_chance(self):
        gap=self.gap
        self.assertTrue(model.screen(gap)[1])
        for a in (dict(candidate=.3),dict(direct=.1),dict(inbound=.1,freelancer=.1),dict(inbound=.01)):
            self.assertFalse(model.screen(replace(gap,access=replace(gap.access,**a)))[1])
        for z in ((.1,.9,.2),(.1,.1,.2)):
            self.assertFalse(model.screen(replace(gap,draws=z))[1])
        veto=replace(self.s,draws=(.01,*self.s.draws[1:]))
        self.assertFalse(model.screen(replace(gap,situation=veto))[1])

    def test_control_matches_prior_without_shift_to_existing_opportunities(self):
        b, initial=model.reuse_trial.sample(self.pool,self.labels,301,0)
        data=model.sample(self.pool,self.labels,301,0)
        self.assertEqual(b,data.base)
        self.assertEqual(initial,tuple(c[:3] for c in data.calls))
        for name in ("wrong","partial","same"):
            setting=model.reuse.STRESS[name][2]
            rows=trial.compare(data,setting)
            old=model.reuse_trial.Totals()
            old.add(b,initial,"targeted",setting)
            for key in ("minutes","accepted","contacted","signed"):
                self.assertEqual(old.counts[key],rows["prior"][key])
            self.assertEqual(rows["timing"]["accepted"],rows["prior"]["accepted"])
            self.assertEqual(rows["full"]["accepted"]-rows["readback"]["accepted"],rows["full"]["added_wins"])

    def test_verifier_can_reject_or_retain_wrong_claim_without_seeing_outcome(self):
        gaps=model.reuse.Draws(.01,((.5,.6,.99,.2),)*2)
        setting=model.SCENARIOS["wrong"][1]
        check=lambda v:model._decision("scope","proof",.75,gaps,(v,.5,.5),setting,False)
        self.assertEqual(check(.75),(.75,16,True,False,0,2))
        self.assertEqual(check(.15),(0.,0,True,True,0,2))
        missed=model._decision("scope","proof",.2,gaps,(.95,.5,.5),setting,False)
        self.assertEqual(missed,(.2,16,False,False,0,2))

    def test_shared_id_is_skipped_before_one_distinct_item(self):
        gaps=model.reuse.Draws(.01,((.1,.2,.01,.2),(.7,.2,.02,.2)))
        selected=model._decision("quote","budget",.1,gaps,(.5,.5,.5),model.reuse.BASE,False)
        self.assertEqual(selected,(.7,6,False,False,1,2))
        shared=model._decision("quote","budget",.1,gaps,(.5,.5,.5),model.SCENARIOS["same"][1],False)
        self.assertEqual(shared,(0.,0,False,False,2,2))

    def test_two_sources_change_question_without_repricing_or_changing_offer(self):
        e=self.call.encounter
        other=next(k for k in model.TOPICS if k!=e.call.obstacle)
        c=self.call._replace(evidence=model.Signals(self.call.evidence.checks,other,other))
        with patch.object(model.buyer,"decide",wraps=model.buyer.decide) as run:
            chosen=model.checked(c,model.reuse.BASE)
            self.assertEqual(chosen.question_changes,1)
            revised=run.call_args.args[0]
            self.assertEqual(e.terms,revised.terms)
            self.assertEqual(e.call,revised.call)
            self.assertEqual(e.relevance_draws,revised.relevance_draws)
            self.assertEqual(chosen.outcome.units,model.previous(c,model.reuse.BASE).outcome.units)
        self.assertEqual(model.checked(c,model.reuse.BASE,copied=True).question_changes,0)

    def test_secondary_opt_in_alone_cannot_clear_receipt_check(self):
        # A pre-existing missing record and no route, with an adverse authority draw.
        with patch.object(model.holder,"cases", return_value=(self.gap,)), \
             patch.object(model.reuse_trial, "sample",return_value=(model.market.Batch((),0,0),())):
            for rep in range(100):
                sample=model.sample(self.pool,self.labels,301,rep)
                if sample.ordinary.calls:
                    break
        self.assertEqual(sample.ordinary.contacts,1)
        cautious=sample.ordinary.calls[0]
        original=sample.all_sources.calls[0]
        self.assertEqual(cautious.encounter.call.situation,original.encounter.call.situation)
        self.assertFalse(cautious.encounter.call.verified)
        result=model.checked(cautious,model.reuse.BASE)
        self.assertEqual(result.outcome.path.reason,"missing_authority")
        self.assertFalse(result.outcome.path.accepted(365))

    def test_no_bypass_of_independent_holds(self):
        for i,reason in {0:"manual_outreach_hold",5:"fit_unverified",11:"manual_terms_hold",
                        17:"rights_or_recipient_hold",18:"rights_or_recipient_hold",22:"delivery_failed",
                        24:"failed_reproduction",25:"manual_final_hold"}.items():
            draws=list(self.s.draws)
            draws[i]=0 if not i else .999999
            call=model._additional_call(replace(self.s,draws=tuple(draws)),15,Random(41))
            for _,setting in model.SCENARIOS.values():
                result=model.checked(call,setting)
                self.assertEqual(result.outcome.path.reason,reason)
                self.assertFalse(result.outcome.path.accepted(365))

    def test_deferral_does_not_remove_mandatory_review_work(self):
        c=self.call
        result=model.previous(c,model.reuse.BASE)
        self.assertEqual(model.deferred(c,result),0)
        for reason in ("manual_terms_hold","commercial_decline","rights_or_recipient_hold"):
            held=result.outcome.path._replace(reason=reason)
            changed=result._replace(outcome=replace(result.outcome,path=held))
            self.assertEqual(model.deferred(c,changed),0 if reason=="rights_or_recipient_hold" else 25)

    def test_reproducible_waves_and_fresh_destination(self):
        report=trial.experiment(1)
        self.assertEqual((report["total"],report["eligible"],report["holds"]),(30,25,5))
        self.assertFalse(set(trial.WAVES["validation"]) & set(trial.WAVES["replication"]))
        self.assertEqual(report,trial.experiment(1))
        for scenario in report["panels"]["pooled"]["scenarios"].values():
            rows=scenario["rows"]
            for arm,r in rows.items():
                self.assertLessEqual(r["contacted"],25*r["runs"])
                self.assertEqual(rows["prior"]["empty"]-r["empty"],r["improved"]-r["worsened"])
                self.assertLessEqual(r["retained_false"],r["claimed_false"])
                self.assertLessEqual(r["accepted"],r["signed"])
                self.assertLessEqual(r["signed"],r["quoted"])
                self.assertEqual(r["contacted"],rows["prior"]["contacted"]+r["added_contacts"])
        full=report["panels"]["pooled"]["scenarios"]["worst"]["rows"]["full"]
        stress={s["key"]:s["row"] for s in report["stress"]}
        for k in ("slow","early"):
            self.assertEqual(stress[k]["stops"],full["stops"])
            self.assertGreater(stress[k]["minutes"],full["minutes"])
        self.assertEqual(stress["early"]["minutes"]-full["minutes"],full["deferred"])
        self.assertEqual(stress["locked"]["added_contacts"],0)
        folder=self.folder/"fresh"
        trial.save(report,folder)
        self.assertRaises(ValueError,trial.save,report,folder)
        self.assertFalse(checkpoints.ROOT.exists())
        self.assertEqual(json.loads((folder/"results.json").read_text())["namespace"],"simulation")
        self.assertFalse(report["sending_enabled"] or report["purchase_enabled"] or report["automatic_activation"])
        self.assertNotIn("https://",(folder/"Blockers.html").read_text())
