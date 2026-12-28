"""Inert, paired simulations of scope, offer, pricing and optional seller choices."""
import csv
from dataclasses import replace
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from studio import checkpoints
from studio.licensing import commercial_calls as calls, commercial_choices as choices
from studio.licensing import commercial_market as market, commercial_trial as trial
from studio.licensing.commercial_report import render


class CommercialExperiment(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for guard in (patch.object(checkpoints,"ROOT",self.root/"private"),
                      patch("socket.socket.connect",side_effect=AssertionError("Offline")),
                      patch("studio.connectors._http",side_effect=AssertionError("Offline"))):
            guard.start()
            self.addCleanup(guard.stop)
        _,self.cards,self.pool,self.labels=trial.holder.frame()
        first=self.batch(0).calls[0]
        self.call=replace(first,verified=True,day=28,indication="high",
                          situation=replace(first.situation,draws=(.25,)*26))

    def batch(self,n):
        return market.prepare(self.pool,self.labels,41,n)

    def forced(self,index,value):
        u=list(self.call.situation.draws)
        u[index]=value
        return replace(self.call,situation=replace(self.call.situation,draws=tuple(u)))

    def test_exact_reference_and_one_stage_limits(self):
        batches=[self.batch(i) for i in range(1000)]
        stats,_=trial.evaluate(batches,market.WORLDS["base"],lambda *_:calls.CONTROL)
        old=json.loads(Path("rights_access/run/results.json").read_text())
        original=old["worlds"]["pilot"]["options"]["combined"]["365"]
        for key in (*trial.STAGES,"contacted"):
            self.assertEqual(stats[key],original["counts"][key])
        self.assertEqual(stats["verified"],original["verified"])
        self.assertEqual(stats["empty"],original["zero_batches"])
        self.assertEqual(stats["empty"],sum(stats["empty_farthest"].values()))
        self.assertEqual(stats["accepted"],479)
        self.assertEqual(stats["empty"],613)
        self.assertAlmostEqual(stats["operator_hours_per_acceptance"],original["hours_per_accepted"])
        self.assertEqual(market.sensitivity(batches),dict(scope=513,quote=542,buyer=507,all=300))

    def test_each_plan_keeps_independent_vetoes(self):
        expected={0:"manual_outreach_hold",5:"fit_unverified",6:"fit_unverified",8:"no_scope",
                  10:"no_qualified_quote",11:"manual_terms_hold",12:"commercial_decline",
                  17:"rights_or_recipient_hold",18:"rights_or_recipient_hold",22:"delivery_failed",
                  24:"failed_reproduction",25:"manual_final_hold"}
        for i,reason in expected.items():
            call=self.forced(i,0 if i==0 else .999999)
            for arm in calls.ARMS:
                r=market.decide(call,arm,market.WORLDS["cooperative"],alternatives=choices.CASES[-1],ask_fee=True)
                self.assertEqual(r.path.reason,reason)
                self.assertFalse(r.path.accepted(365))
                if i<10:
                    self.assertFalse(r.indicated)
            for arm in calls.ARMS:
                self.assertEqual(market.decide(call,arm,market.WORLDS["base"]).path.reason,reason)

    def test_scope_does_not_confer_authority_or_earn_a_quote_fee(self):
        for arm in calls.ARMS:
            result=market.decide(replace(self.call,verified=False),arm,market.WORLDS["base"],
                                 alternatives=choices.CASES[-1],ask_fee=True)
            self.assertEqual(result.path.reason,"missing_authority")
            self.assertEqual(len(result.path.days),2)
            self.assertFalse(result.indicated)
            self.assertEqual(result.units,0)

    def test_neutral_behavior_identical_year_end_outcomes_across_arms(self):
        batches=[self.batch(i) for i in range(14)]
        world=market.WORLDS["flat"]
        ref,series=trial.evaluate(batches,world,lambda *_:calls.CONTROL)
        for arm in calls.ARMS:
            result,hits=trial.evaluate(batches,world,lambda *_:arm,series)
            self.assertEqual(series,hits)
            self.assertEqual(result["reasons"],ref["reasons"])
            self.assertGreaterEqual(result["minutes"],ref["minutes"])
            self.assertEqual((result["improved"],result["worsened"]),(0,0))

    def test_empty_batch_and_pending_terms_are_not_success(self):
        pending=replace(self.call,day=360)
        batch=market.Batch((pending,),1,80)
        stats,series=trial.evaluate([batch]*2,market.WORLDS["base"],lambda *_:calls.CONTROL)
        self.assertEqual(series,[0,0])
        self.assertIsNone(stats["units_per_acceptance"])
        self.assertIsNone(stats["operator_hours_per_acceptance"])
        self.assertEqual(stats["open365"],2)
        self.assertEqual(stats["units"],0)
        self.assertEqual(stats["empty_with_reason"],{"open":2})
        self.assertIsNone(stats["paired_mc95"])

    def test_policy_receives_only_dialogue_topics(self):
        observed=[]
        def action(*args):
            observed.append(args)
            return calls.CONTROL
        changed=self.forced(25,.999)
        batch=market.Batch((self.call,changed),2,80)
        stats,_=trial.evaluate([batch]*2,market.WORLDS["base"],action)
        self.assertEqual(observed,[(self.call.obstacle,self.call.need)]*4)
        self.assertEqual(stats["accepted"],2)
        self.assertEqual(stats["signed"],4)

    def test_scope_choice_allows_one_example_only_and_shared_blocker_has_no_benefit(self):
        blocked=self.forced(8,.76)
        def simulate(scenario):
            return market.decide(blocked,calls.CONTROL,market.WORLDS["base"],alternatives=scenario)
        self.assertEqual(simulate(None).path.reason,"no_scope")
        self.assertEqual(simulate(choices.CASES[0]).path.reason,"no_scope")
        flexible=simulate(choices.CASES[1])
        self.assertTrue(flexible.path.accepted(365))
        self.assertEqual(flexible.units,80)
        self.assertEqual(len(flexible.path.days),len(trial.STAGES))
        self.assertGreater(flexible.minutes,simulate(None).minutes)

    def test_indication_cannot_see_a_future_quote_and_skipping_preserves_terms(self):
        model=replace(choices.CASES[1],disclosure=1)
        pair=[choices.simulate_indication(self.forced(10,x),Random(10),model) for x in (.001,.999)]
        self.assertEqual(pair[0].indication,pair[1].indication)
        self.assertNotEqual(pair[0].situation.draws,pair[1].situation.draws)
        for i in set(range(26))-{10}:
            self.assertEqual(pair[0].situation.draws[i],self.call.situation.draws[i])
        declined=choices.simulate_indication(self.call,Random(10),replace(model,disclosure=0))
        self.assertIsNone(declined.indication)
        ref=market.decide(declined,calls.CONTROL,market.WORLDS["base"])
        test=market.decide(declined,calls.CONTROL,market.WORLDS["base"],ask_fee=True)
        self.assertEqual(test,replace(ref,minutes=ref.minutes+5))
        self.assertEqual(market.decide(self.call,calls.CONTROL,market.WORLDS["base"],ask_fee=True).units,100)

    def test_holdout_separation_sparse_confirmation_and_paired_counts(self):
        seeds=[41,trial.DISCOVERY,trial.CONFIRMATION,*trial.HOLDOUT,*choices.SEEDS,*choices.REPLICATION]
        self.assertEqual(len(seeds),len(set(seeds)))
        report,grid,_=trial.experiment(5,4,4)
        self.assertEqual(report["policy"],calls.starting_policy())
        self.assertEqual(len(grid),175)
        self.assertEqual(len(report["individual"]),17)
        self.assertEqual((report["total"],report["eligible"],report["holds"]),(30,25,5))
        self.assertNotIn(self.cards[0]["studio"],json.dumps(report))
        for wave in ("followup","replication"):
            for case in report[wave]["scenarios"]:
                ref=case["rows"]["adaptive"]
                for row in case["rows"].values():
                    for key in ("called","contacted","verified"):
                        self.assertEqual(ref[key],row[key])
                    self.assertEqual(sum(row["empty_farthest"].values()),row["empty"])
                    self.assertEqual(ref["empty"]-row["empty"],row["improved"]-row["worsened"])
                    self.assertLessEqual(row["indicated"],row["scoped"])
                    self.assertLessEqual(row["accepted"],row["signed"])
                    self.assertLessEqual(row["signed"],row["quoted"])
                    self.assertLessEqual(row["quoted"],row["scoped"])

    def test_buyer_bound_counts_recoverable_batches_only_after_all_later_gates(self):
        rejected=self.forced(12,.999)
        failed=replace(rejected,situation=replace(rejected.situation,draws=(*rejected.situation.draws[:25],.999)))
        sample=[market.Batch(t,len(t),30) for t in ((rejected,rejected),(failed,),(self.call,rejected))]
        hist=trial.buyer_limit(sample,lambda *_:calls.CONTROL,choices.CASES[1])
        self.assertEqual(hist,{"2":1,"0":1})
        wave=dict(runs=3,scenarios=[dict(label="example",buyer_limit=hist,rows={"both":{"empty":2}})])
        bound=trial.pooled_limits(wave,wave)[0]
        self.assertEqual(bound["recoverable"],2)
        self.assertEqual(bound["additional_batches_required"],2)
        self.assertAlmostEqual(bound["buyer_break_even"],1-.5**.5)
        self.assertEqual(market.decide(rejected,calls.CONTROL,market.WORLDS["base"]).path.reason,"commercial_decline")

    def test_dashboard_is_local_deterministic_and_never_overwrites(self):
        a,b=self.root/"one",self.root/"two"
        report=trial.save(a,4,4,4)
        trial.save(b,4,4,4)
        self.assertTrue(report["synthetic"] and report["human_review_only"])
        for key in ("sending_enabled","purchase_enabled","approved_for_contact","clearance_granted","automatic_activation"):
            self.assertFalse(report[key])
        self.assertFalse(checkpoints.ROOT.exists())
        for f in a.iterdir():
            self.assertEqual(f.read_bytes(),(b/f.name).read_bytes())
        for name,count in (("choices",30),("holdout_options",17),("discovery",175)):
            with (a/(name+".csv")).open() as stream:
                rows=list(csv.DictReader(stream))
                self.assertEqual(len(rows),count)
                self.assertTrue(all(r["namespace"]=="simulation" for r in rows))
        self.assertRaises(ValueError,trial.save,a,4,4,4)
        self.assertRaises(ValueError,trial.experiment,1)
        unsafe="</script><script>example()</script>"
        page=render(report,[dict(self.cards[0],studio=unsafe)])
        self.assertNotIn(unsafe,page)
        self.assertNotIn("innerHTML",page)
        self.assertIn("default-src 'none'",page)
        self.assertNotIn("fetch(",page)
