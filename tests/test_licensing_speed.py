"""Offline calendar, learning, approval and commercial sensitivity tests."""
import json
from pathlib import Path
from random import Random
import tempfile
import unittest
from unittest.mock import patch

from studio.licensing import growth_calls as play, growth_market as market
from studio.licensing import speed, speed_agents as agents, speed_learning as learn
from studio.licensing.__main__ import desk


def fixture(**overrides):
    draws = [.25]*26
    draws[3] = .05
    for key, value in overrides.items():
        draws[int(key[1:])] = value
    return market.Situation(play.Profile("qa",True,True),7,"proof","isolation",tuple(draws))


class SpeedTests(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket.connect","socket.getaddrinfo","studio.connectors._http",
                     "studio.connectors.clay_push","studio.coach.local_model","subprocess.run"):
            mock = patch(name,side_effect=AssertionError("Offline only"))
            mock.start()
            self.addCleanup(mock.stop)

    def test_eligible_plans_are_hypotheses_with_no_outreach_permission(self):
        rows = desk()[1]
        cards = [agents.plan(row) for row in rows]
        self.assertEqual(len({c["package"] for c in cards if not c["hold"]}),25)
        self.assertEqual(sum(bool(c["hold"]) for c in cards),5)
        for card in cards:
            self.assertTrue(card["synthetic"])
            for field in ("buyer_confirmed","budget_approved","rights_verified","sending_enabled","approved_for_contact"):
                self.assertIs(card[field],False)
            for field in ("package","exclude","check"):
                self.assertEqual(bool(card[field]),not card["hold"])
        for flag in ("suppressed","do_not_contact","opt_out","consent_withdrawn"):
            self.assertTrue(agents.plan(dict(rows[0],**{flag:True}))["hold"])
        with self.assertRaises(ValueError):
            agents.plan(dict(rows[0],namespace="operator"))

    def test_calendar_does_not_modify_gates_or_remove_mandatory_delays(self):
        rng = Random(9)
        policy = speed.prior_policy()
        for i in range(600):
            s = market.situation(rng,play.Profile("qa",True,True),7*(i%5))
            old = market.simulate(s,market.adapt(policy,s),"slow")
            self.assertEqual(agents.reschedule(s,old,agents.Work()),old)
            path = agents.reschedule(s,old,agents.PARALLEL)
            self.assertEqual((path.reason,len(path.days)),(old.reason,len(old.days)))
            self.assertEqual(old.days[:2],path.days[:2])
            self.assertLessEqual(old.end-path.end,14)
            self.assertTrue(all(a<b for a,b in zip(path.days,path.days[1:])))
            if len(path.days)>2:
                self.assertGreaterEqual(path.days[2]-path.days[1],2)
            if len(path.days)>3:
                extra = 30+int(s.draws[15]*61) if s.draws[14]<.23 else 0
                self.assertGreaterEqual(path.days[3]-path.days[2],14+60+int(s.draws[16]*61)+extra)
                self.assertEqual(old.end-old.days[3],path.end-path.days[3])
                if len(old.days)>4:
                    self.assertEqual(path.days[4]-path.days[3],old.days[4]-old.days[3])

    def test_quote_and_contract_overlap_respect_revised_boundaries(self):
        s=fixture(u7=0,u9=.37,u13=.6)
        path=market.simulate(s,play.CONTROL)
        self.assertEqual(path.days[2]-path.days[0],8)
        early=agents.reschedule(s,path,agents.PARALLEL)
        self.assertEqual(early.days[2]-early.days[0],5)
        self.assertEqual(path.end-early.end,8)
        scope=agents.reschedule(s,path,agents.Work(0,10,after_scope=True))
        self.assertEqual(path.end-scope.end,5)
        extra=agents.reschedule(s,path,agents.Work(4,10,14))
        self.assertEqual(extra.end-early.end,14)
        for args in ((-1,0),(0,True),(1,10,0,True)):
            with self.assertRaises(ValueError):
                agents.Work(*args)

    def test_no_bid_overcomes_an_independent_hold(self):
        for draw,reason in [(0,"manual_outreach_hold"),(5,"fit_unverified"),(11,"manual_terms_hold"),
                            (17,"rights_or_recipient_hold"),(18,"rights_or_recipient_hold"),
                            (22,"delivery_failed"),(24,"failed_reproduction"),(25,"manual_final_hold")]:
            s=fixture(**{"u"+str(draw):0 if draw==0 else .999})
            for fit in speed.ASSUMPTIONS.values():
                path=speed.at_reach(s,speed.bid_if_reached(s,fit),1)
                self.assertEqual(path.reason,reason)
                self.assertFalse(path.accepted(365))
        s=fixture()
        self.assertEqual(speed.at_reach(s,speed.bid_if_reached(s,1),0).reason,"no_response")

    def test_calls_and_quotes_earn_no_acceptance_credit(self):
        clock=speed.Clock()
        for path in (market.Path((10,20,30),44,"commercial_decline"),
                     market.Path((10,20,30,80,90,100),100,"accepted"),
                     market.Path((10,20,30,95,180,190),190,"accepted")):
            clock.log(path)
            clock.end_cohort()
        summary=clock.measures()
        self.assertEqual(summary["wait180"],460/3)
        self.assertEqual(summary["first_day"],100)
        self.assertEqual((summary["accepted180"],summary["accepted365"]),(1/3,2/3))
        self.assertEqual(summary["empty"],2/3)
        self.assertAlmostEqual(summary["pending180"],1/3,places=6)
        self.assertEqual(speed.break_even([.21,.22,.85],1),.22)
        self.assertIsNone(speed.break_even([.15],2))
        self.assertIsNone(speed.break_even([],0))

    def test_selection_uses_arrival_order_and_matures_before_confirmation(self):
        self.assertEqual(learn.assign([(30,2),(20,4),(20,3),(12,5)],2),{3,5})
        self.assertEqual(learn.assign([(10,1)],0),set())
        old=dict(wait180=155,accepted180=.6,accepted365=1)
        best=dict(old,wait180=149)
        train={learn.BASE:old,"fast":best}
        self.assertEqual(learn.choose(train,train),"fast")
        for bad in (dict(best,accepted365=.9),dict(best,accepted180=.4),dict(best,wait180=154.5)):
            self.assertEqual(learn.choose(train,{learn.BASE:old,"fast":bad}),learn.BASE)
        s=fixture()
        success=market.simulate(s,play.CONTROL)
        fail=market.Path((1,),8,"fit_unverified")
        cases=[(s,success),(s,fail)]
        self.assertEqual(learn.observe(cases,agents.PARALLEL,1)["wait180"],success.end)
        self.assertLess(learn.observe(cases,learn.ACTIONS["Wait for scope"],1)["wait180"],success.end)

    def test_paired_replay_of_saved_policy_and_new_bid_thresholds(self):
        report=speed.experiment()
        self.assertEqual(report["completed"],1093)
        self.assertEqual(report["losses"],dict(called=8.237,no_response=12.971,fit_unverified=3.639))
        methods={m["id"]:m for m in report["methods"]}
        old=methods["prior"]
        self.assertEqual((old["first_day"],old["accepted180"],old["empty"]),(126,.915,.385))
        self.assertAlmostEqual(sum(s["mean"] for s in report["stages"]),old["mean_days"])
        self.assertEqual(max(report["stages"],key=lambda s:s["mean"])["label"],"Quote to signature")
        for m in methods.values():
            self.assertEqual(m["n"],old["n"])
            self.assertEqual(m["paired"]["annual_delta"],0)
            self.assertEqual(sum(m["paired"][k] for k in ("earlier","equal","later")),1000)
        self.assertLess(methods["rework"]["saved_days"],0)
        self.assertLess(methods["scoped"]["early_cases"],methods["parallel"]["early_cases"])
        self.assertEqual([t["reach365"] for t in report["thresholds"]],[.93,.56,.36])
        self.assertEqual([t["parallel180"] for t in report["thresholds"]],[.88,.53,.34])
        self.assertEqual([r["selected"] for r in report["learning"]],
                         ["Wait for scope",learn.BASE,"Start at conversation",learn.BASE])
        for state in report["learning"]:
            self.assertEqual(state["maturity_days"],365)
            self.assertEqual(state["test"][learn.BASE]["wait180"],old["wait180"])
            self.assertLessEqual(state["test"][state["selected"]]["started"],state["slots"])

    def test_reproducibility_and_isolation(self):
        first=speed.experiment(seed=91,runs=4,wave=2)
        second=speed.experiment(seed=91,runs=9,wave=2)
        for a,b in zip(first["learning"],second["learning"],strict=True):
            for field in ("selected","exploration","confirmation"):
                self.assertEqual(a[field],b[field])
        for runs in (True,0,1,5001):
            with self.assertRaises(ValueError):
                speed.experiment(runs=runs)
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"report"
            r=speed.build(dest,seed=51,runs=4)
            self.assertTrue(r["synthetic"])
            self.assertFalse(r["automatic_activation"] or r["purchasing_enabled"] or r["sending_enabled"])
            html=(dest/"Speed.html").read_text()
            self.assertEqual(json.loads(html.split('id="study">')[1].split('</script>')[0]),
                             json.loads((dest/"results.json").read_text()))
            for token in ("mailto:","fetch(","http://","https://","XMLHttpRequest","localStorage"):
                self.assertNotIn(token,html)
            for bad in (dest,speed.PROJECT/"demo"/"speed",speed.PROJECT/"growth_lab"/"speed"):
                with self.assertRaises(ValueError):
                    speed.build(bad)
