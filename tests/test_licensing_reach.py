"""Regression checks for blind scheduling, exposure, delayed outcomes and isolation."""
import json
import unittest
from unittest.mock import patch

from studio.licensing import growth_calls as play, growth_market as market
from studio.licensing import reach, reach_learning as learn, reach_market as sim


def case(**overrides):
    u = [.25]*26
    u[3]=.01
    for key,v in overrides.items():
        u[int(key[1:])] = v
    return market.Situation(play.Profile("qa",True,True),7,"proof","isolation",tuple(u))


DRAWS = sim.Conditions(((.01,.01,20),(.01,.01,8),(.01,.01,90),(.01,.99,1)),.1,.1,.1,.9)
BASE = sim.WORLDS["base"]
WHEN = sim.Window("handoff",12)


class ReachTests(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket.connect","socket.getaddrinfo","studio.connectors._http",
                     "studio.connectors.clay_push","studio.coach.local_model","subprocess.run"):
            guard = patch(name,side_effect=AssertionError("Offline only"))
            guard.start()
            self.addCleanup(guard.stop)

    def test_verified_events_in_order_and_no_waiting_for_better_event(self):
        p=case().profile
        events=sim.calendar(p,DRAWS,BASE)
        self.assertEqual([w.day for w in events],[8,20,90])
        self.assertEqual(sim.first(events,8),sim.Window("migration",8))
        self.assertEqual(sim.first(events,7),sim.Window("now",7))
        self.assertEqual(sim.first(events,90,"catalog"),sim.Window("now",90))
        self.assertEqual(sim.first(events,90,"now"),sim.Window("now",0))
        self.assertEqual(reach.extension(events,p,DRAWS,.6,BASE),events)
        self.assertEqual(reach.extension([],p,DRAWS,.1,sim.WORLDS["quiet"]),[])
        later=reach.extension([],p,DRAWS,.6,BASE)
        self.assertEqual([w.day for w in later],[98,110,180])
        self.assertEqual(sim.first(later,90),sim.Window("now",90))
        self.assertEqual(sim.first(later,180),sim.Window("migration",98))

    def test_route_choice_only_once_and_missing_authority_stays_missing(self):
        unavailable=DRAWS._replace(access=.99,alternate=.01,fallback=.99)
        strategy=("partner","license")
        stopped=sim.attempt(case(),unavailable,WHEN,strategy,BASE)
        self.assertEqual(stopped.path.reason,"no_permitted_introduction")
        alternate=sim.attempt(case(),unavailable,WHEN,strategy,BASE,True)
        self.assertEqual(alternate.route,"desk")
        self.assertEqual(len(alternate.path.days),6)
        linked=sim.attempt(case(),unavailable,WHEN,strategy,sim.WORLDS["linked"],True)
        self.assertEqual(linked,sim.Attempt(market.Path((),34,"no_permitted_introduction"),"handoff",""))
        silent=sim.attempt(case(u3=.99),DRAWS,WHEN,strategy,BASE,True)
        self.assertEqual((silent.path.reason,silent.route),("no_response","partner"))
        self.assertFalse(silent.path.days)
        with self.assertRaises(ValueError):
            sim.attempt(case(),DRAWS,WHEN,("send","license"),BASE)

    def test_human_and_technical_holds_cannot_be_optimized(self):
        for draw,reason in [(0,"manual_outreach_hold"),(5,"fit_unverified"),(11,"manual_terms_hold"),
                            (17,"rights_or_recipient_hold"),(18,"rights_or_recipient_hold"),
                            (22,"delivery_failed"),(24,"failed_reproduction"),(25,"manual_final_hold")]:
            s=case(**{"u"+str(draw):0 if draw==0 else .999})
            for action in sim.ACTIONS:
                path=sim.attempt(s,DRAWS,WHEN,action,BASE,True).path
                self.assertEqual(path.reason,reason)
                self.assertFalse(path.accepted(365))

    def test_exactly_56_is_not_above_and_no_response_stays_in_denominator(self):
        self.assertFalse(learn.Outcomes(cleared=25,calls=14).beats_target())
        self.assertTrue(learn.Outcomes(cleared=23,calls=13).beats_target())
        totals=reach.Totals()
        for count in (14,15):
            for i in range(25):
                s=case(u3=.01 if i<count else .99)
                totals.log(sim.attempt(s,DRAWS,WHEN,("owner","license"),BASE))
            totals.log(sim.attempt(case(u0=0),DRAWS,WHEN,("owner","license"),BASE))
            totals.finish(25)
        report=totals.report(50,25,30,totals)
        self.assertEqual((report["reach"],report["over"]),(.58,.5))
        self.assertEqual(report["all_rate"],29/60)
        self.assertEqual(report["outcomes"]["no_response"],10.5)

    def test_month_boundaries_and_censoring_count_unique_acceptances(self):
        totals=reach.Totals()
        for last in (31,32,365,366):
            path=market.Path((1,2,4,10,25,last),last,"accepted")
            totals.log(sim.Attempt(path,"patch","owner"))
        totals.log(sim.Attempt(market.Path((2,4,6,9),18,"delivery_failed"),"now","owner"))
        totals.finish(5)
        totals.finish(0)
        r=totals.report(5,25,30,totals)
        self.assertEqual(r["curve"],[.5,.5]+[0]*9+[.5])
        self.assertEqual(r["monthly"],3/24)
        self.assertEqual((r["signed"],r["accepted"],r["outcomes"]["pending"]),(2.5,1.5,.5))
        self.assertEqual(r["zero"],.5)

    def test_no_match_world_and_baseline_are_controlled(self):
        for signal in sim.SIGNALS:
            for route,offer in sim.ACTIONS:
                self.assertEqual(sim.response(signal,route,offer,sim.WORLDS["neutral"]),.21)
        self.assertAlmostEqual(sim.response("patch","owner","test",BASE)-
                               sim.response("patch","owner","test",sim.WORLDS["unmatched"]),.06)
        for val in (.01,.8,.99):
            s=case(u3=val)
            baseline=reach.at_reach(s,reach.bid_if_reached(s,.5),.21)
            self.assertEqual(sim.attempt(s,DRAWS,sim.Window("now",0),("owner","license"),BASE).path,baseline)

    def test_frozen_selection_and_full_calendar(self):
        r=reach.experiment(seed=27,runs=6,wave=3)
        again=reach.experiment(seed=27,runs=2,wave=3)
        self.assertEqual(r["training"],again["training"])
        self.assertEqual(r["training"]["maturity_days"],365)
        self.assertEqual(len(r["matrix"]),60)
        for w in r["worlds"]:
            for row in w["rows"]:
                self.assertAlmostEqual(sum(row["curve"]),row["accepted"])
                self.assertAlmostEqual(row["monthly"]*12,row["accepted"])
                self.assertAlmostEqual(row["reach"]*r["cleared"],row["calls"])
                self.assertAlmostEqual(sum(row["outcomes"].values()),r["cleared"])
                self.assertGreaterEqual(row["signed"],row["accepted"])
                self.assertGreaterEqual(row["quotes"],row["signed"])
                if row["triggers"]:
                    self.assertAlmostEqual(row["monthly"],sum(t["monthly"] for t in row["triggers"].values()))
        for key in ("automatic_activation","sending_enabled","purchasing_enabled","clearance_granted"):
            self.assertFalse(r[key])
        self.assertTrue(r["synthetic"])
        self.assertNotIn("Rust",json.dumps(r["training"]))

    def test_saved_result_anchors_and_isolation(self):
        path=reach.PROJECT/"reach_lab/run"
        data=json.loads((path/"results.json").read_text())
        self.assertEqual((data["eligible"],data["total"],data["runs"],data["cleared"]),(25,30,1000,23.054))
        base={row["id"]:row for row in data["worlds"][0]["rows"]}
        self.assertEqual((base["prior"]["calls"],base["prior"]["accepted"]),(8.237,1.093))
        self.assertEqual((base["bid"]["calls"],base["bid"]["accepted"]),(12.89,1.1))
        self.assertEqual(base["patient"]["accepted180"],.668)
        self.assertLess(base["patient"]["all_rate"],.56)
        self.assertLess(data["replication"]["quiet"]["reach"],.56)
        self.assertLess(data["replication"]["refresh"]["reach"],.56)
        page=(path/"Reach.html").read_text()
        self.assertEqual(data,json.loads(page.split('id="study">')[1].split('</script>')[0]))
        for token in ("mailto:","fetch(","XMLHttpRequest","localStorage","innerHTML","<script src="):
            self.assertNotIn(token,page)
        for bad in (path,reach.PROJECT/"demo"/"new",reach.PROJECT/"speed_lab"/"new"):
            with self.assertRaises(ValueError):
                reach.build(bad)
        for bad in (1,True,5001):
            with self.assertRaises(ValueError):
                reach.experiment(runs=bad)
