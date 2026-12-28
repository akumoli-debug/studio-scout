"""Offline rehearsals, timing, credit and data-isolation checks."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from studio import review
from studio.licensing import growth, growth_calls as play, growth_learning as learn, growth_market as market
from studio.licensing.__main__ import desk


def case(**changes):
    u = [.25]*26
    u[0], u[3] = .9, .01
    for key,value in changes.items():
        u[int(key[1:])] = value
    return market.Situation(play.Profile("qa",True,True),0,"proof","isolation",tuple(u))


class GrowthCalls(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket.connect", "socket.getaddrinfo", "studio.connectors._http",
                     "studio.connectors.clay_push", "subprocess.run", "studio.coach.local_model"):
            guard = patch(name, side_effect=AssertionError("Must remain offline"))
            guard.start()
            self.addCleanup(guard.stop)

    def test_control_plus_all_crossed_combinations(self):
        self.assertEqual(len(set(play.BUNDLES)),64)
        self.assertIn(play.CONTROL,play.BUNDLES)
        with self.assertRaises(ValueError):
            play.Bundle("send","trace","test")
        for buyer in play.BUYER:
            for blocker in play.STUDIO:
                ctx = play.dialogue(buyer,blocker)
                self.assertTrue(ctx.simulated)
                self.assertEqual((ctx.focus,ctx.obstacle),(buyer,blocker))
        with self.assertRaises(ValueError):
            play.recognize("No concern.","No concern.")

    def test_30_public_cards_5_holds_no_real_permissions(self):
        rows = desk()[1]
        cards = [play.rehearsal(c,learn.Policy()) for c in rows]
        self.assertEqual(len(cards),30)
        self.assertEqual(sum(bool(c["hold"]) for c in cards),5)
        for row,card in zip(rows,cards):
            self.assertFalse(card["sending_enabled"])
            self.assertTrue(card["synthetic"])
            if card["hold"]:
                self.assertFalse(card["turns"])
                self.assertIsNone(play.profile(row))
            else:
                text = str(card["turns"])
                self.assertIn(play.BRIEF,text)
                self.assertNotIn(row["studio"],text)
                self.assertNotIn("http",text)
        with self.assertRaises(ValueError):
            play.profile(dict(rows[0],namespace="operator"))
        for flag in ("do_not_contact","suppressed","opt_out","consent_withdrawn","external_opt_out"):
            self.assertIsNone(play.profile(dict(rows[0],**{flag:True})))

    def test_each_manual_gate_and_technical_failure_prevent_reward(self):
        self.assertTrue(market.simulate(case(),play.CONTROL).accepted())
        for key,reason in [
                ("u0","manual_outreach_hold"),("u5","fit_unverified"),("u11","manual_terms_hold"),
                ("u17","rights_or_recipient_hold"),("u18","rights_or_recipient_hold"),
                ("u22","delivery_failed"),("u24","failed_reproduction"),("u25","manual_final_hold")]:
            item = case(**{key:0 if key=="u0" else .999})
            for arm in play.BUNDLES:
                with self.subTest(gate=key,arm=arm):
                    path = market.simulate(item,arm)
                    self.assertFalse(path.accepted(365))
                    self.assertEqual(path.reason,reason)
        no_rights = market.simulate(case(u17=.99),play.CONTROL,"slow")
        self.assertFalse(no_rights.accepted(1000))

    def test_later_actions_cannot_influence_earlier_events(self):
        events = [market.simulate(case(),a) for a in play.BUNDLES if a.route=="demo"]
        self.assertEqual(len({e.days[:2] for e in events}),1)
        for p in events:
            self.assertTrue(all(a<b for a,b in zip(p.days,p.days[1:])))
            self.assertGreaterEqual(p.days[4]-p.days[3],14)
            self.assertLessEqual(p.days[4]-p.days[3],28)
        self.assertEqual(len({market.simulate(case(),a,"neutral") for a in play.BUNDLES}),1)
        self.assertEqual([market.legal_days(x) for x in (0,21/60,1)],[14,35,74])

    def test_route_only_before_call_and_silence_not_refusal(self):
        s = case(u3=.99)
        data = learn.Evidence()
        path = market.simulate(s,play.CONTROL)
        data.record(s,play.CONTROL,path)
        self.assertEqual(path.reason,"no_response")
        self.assertFalse(path.pending(30))
        self.assertEqual(data.unresolved[play.CONTROL],1)
        self.assertEqual(sum(data.exposed.values()),2)
        self.assertEqual(sum(data.accepted.values()),0)
        data.record(s,play.CONTROL,market.simulate(case(u0=.01),play.CONTROL))
        self.assertEqual(sum(data.exposed.values()),2)

    def test_open_and_lost_deals_distinct_signature_not_acceptance(self):
        summary = growth.Summary()
        for path in (market.Path((15,20,30,90,160,181),181,"accepted"),
                     market.Path((15,20,30,90,160),170,"failed_reproduction"),
                     market.Path((),28,"no_response")):
            summary.log(path)
        summary.end_cohort()
        report = summary.report()
        mid = next(x for x in report["curve"] if x["day"]==180)
        self.assertEqual((mid["quoted"],mid["signed"],mid["delivered"],mid["pending"],mid["accepted"]),
                         (2,2,2,1,0))
        self.assertEqual(report["curve"][-1]["accepted"],1)
        self.assertEqual(report["zero"],1)
        self.assertIsNone(report["accept_day"])
        self.assertIsNone(report["first_day"])
        self.assertEqual(report["day365_median"],181)

    def test_unknown_future_and_unseen_actions_cannot_influence_learning(self):
        _,_,_,log = learn.train(seed=42,blocks=1,wave=5)
        for r in log["history"][:6]:
            self.assertEqual(r["matured_batches"],0)
            self.assertEqual(r["fixed"],vars(play.CONTROL))
        self.assertEqual(log["history"][6]["matured_batches"],1)
        for end in (181,365):
            data = learn.Evidence()
            data.record(case(),play.CONTROL,market.Path((1,2,3,4,5,end),end,"accepted"))
            self.assertFalse(data.accepted)
            self.assertEqual(data.unresolved[play.CONTROL],1)
        self.assertEqual(learn.small_trial(41,25)["changes"],0)
        self.assertEqual(learn.small_trial(41,25)["arms_unassigned"],39)

    def test_support_and_confirmation_can_veto_a_proposal(self):
        first,second = learn.Evidence(),learn.Evidence()
        for phase in (first,second):
            for arm in play.BUNDLES:
                phase.exposed[arm] = learn.FLOOR
        choice = play.Bundle("demo","rights","prep")
        first.accepted[choice] = 4
        self.assertEqual(learn.select(first)[0],choice)
        self.assertEqual(learn.select(first,second)[0],play.CONTROL)
        second.accepted[choice] = 1
        self.assertEqual(learn.select(first,second)[0],choice)
        second.exposed[choice] -= 1
        self.assertEqual(learn.select(first,second)[0],play.CONTROL)

    def test_test_order_holdout_labels_and_names_do_not_reach_policy(self):
        _,rows = desk()
        a = growth.evaluate(rows,play.CONTROL,learn.Policy(),41,4)
        changed = [dict(c,studio="anon",title="sample",validation=True,secondary=False)
                   for c in reversed(rows)]
        b = growth.evaluate(changed,play.CONTROL,learn.Policy(),41,4)
        self.assertEqual(a,b)
        self.assertEqual(a[0],25)
        for world in a[3]:
            control = world["policies"]["control"]
            self.assertEqual(control,world["policies"]["learned"])
            self.assertEqual(sum(control["states"].values()),25)
            for checkpoint in control["curve"]:
                counts = [checkpoint[k] for k in market.STAGES]
                self.assertEqual(counts,sorted(counts,reverse=True))

    def test_identical_neutral_results_and_safe_dashboard_creation(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)/"out"
            result = growth.build(dest,seed=50,runs=5,blocks=1,wave=1)
            self.assertTrue(result["synthetic"])
            self.assertFalse(result["sending_enabled"] or result["automatic_activation"])
            self.assertEqual(len(result["matrix"]),64)
            neutral = next(w for w in result["worlds"] if w["id"]=="neutral")
            self.assertEqual(neutral["learned_vs_control"]["ties"],5)
            html = (dest/"Growth.html").read_text()
            raw = html.split('id="study">')[1].split('</script>')[0]
            self.assertEqual(json.loads(raw),review.read(dest/"results.json"))
            self.assertNotIn("fetch(",html)
            self.assertNotIn("mailto:",html)
            self.assertNotIn("Facepunch",(dest/"learning.json").read_text())
            with self.assertRaises(ValueError):
                growth.build(dest)
            with self.assertRaises(ValueError):
                growth.build(growth.PROJECT/"demo"/"growth")
