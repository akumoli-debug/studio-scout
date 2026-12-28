"""Synthetic price mechanics. These tests have no service or operator inputs."""
from dataclasses import replace
from random import Random
import unittest

from studio.licensing import price_lab as lab


class PairedPrices(unittest.TestCase):
    def setUp(self):
        self.econ=lab.Economics(lots=4,preparation=8,tight_cap=75,signing_belief=.5,
                                acceptance_belief=.8,seller_scale=30,buyer_scale=40)

    def test_reference_is_exact_and_draw_is_reused_without_sampling_outcomes(self):
        rng=Random(41)
        econ=lab.draw(rng)
        state=rng.getstate()
        self.assertEqual(econ,lab.draw(Random(41)))
        prices={k:lab.evaluate(k,econ) for k in lab.PRICES}
        self.assertEqual(prices,{k:lab.evaluate(k,econ) for k in reversed(lab.PRICES)})
        self.assertEqual(rng.getstate(),state)
        for world in ("base","flat","cautious"):
            fixed=lab.evaluate("fixed",econ,quote=.58,buyer=.612,world=world)
            self.assertEqual((fixed.quote,fixed.buyer,fixed.days,fixed.minutes),(.58,.612,0,0))

    def test_price_has_opposing_effects_and_no_shape_bonus_in_flat_scenario(self):
        low,ref,high=(lab.evaluate(k,self.econ) for k in ("low","fixed","high"))
        self.assertTrue(low.quote<ref.quote<high.quote)
        self.assertTrue(low.buyer>ref.buyer>high.buyer)
        for key in lab.PRICES:
            neutral=lab.evaluate(key,self.econ,world="flat")
            self.assertEqual((neutral.quote,neutral.buyer),(.795,.725))
            locked=lab.evaluate(key,self.econ,quote=0,buyer=0)
            self.assertEqual((locked.quote,locked.buyer),(0,0))

    def test_sunk_costs_and_final_costs_for_each_schedule(self):
        expected={
            "low":(0,60,60), "fixed":(0,80,80), "high":(0,100,100),
            "credit":(8,80,80), "milestone":(0,25,80), "unit":(0,0,80),
            "floor":(0,60,80),
        }
        self.assertEqual(set(expected),set(lab.PRICES))
        self.assertEqual(set(expected),set(lab.DETAILS))
        for price,totals in expected.items():
            term=lab.evaluate(price,self.econ)
            self.assertEqual(term.cost(False,False,False,False),0)
            self.assertEqual(term.cost(True,False,False,False),0)
            self.assertEqual((term.cost(True,True,False,False),
                              term.cost(True,True,True,False),
                              term.cost(True,True,True,True)),totals)
            with self.assertRaises(ValueError):
                term.cost(True,True,False,True)
            with self.assertRaises(ValueError):
                term.cost(True,False,True,False)
            with self.assertRaises(ValueError):
                term.cost(False,True,True,True)

    def test_budget_applies_to_all_contingent_payments(self):
        for price in ("credit","floor","unit","high","fixed","milestone"):
            term=lab.evaluate(price,self.econ,world="tight")
            self.assertEqual(term.buyer,0)
            with self.assertRaisesRegex(ValueError,"budget"):
                term.cost(True,True,True,False)
        smaller=lab.evaluate("unit",replace(self.econ,lots=3),world="tight")
        self.assertGreater(smaller.buyer,0)
        self.assertEqual(smaller.cost(True,True,True,True),60)
        largest=lab.evaluate("unit",replace(self.econ,lots=5))
        self.assertEqual(largest.cost(True,True,True,True),lab.CAP)
        self.assertGreater(largest.buyer,0)

    def test_prior_beliefs_affect_staged_payments_without_changing_the_fee(self):
        before=lab.evaluate("milestone",self.econ)
        cautious=lab.evaluate("milestone",self.econ,world="cautious")
        self.assertLess(cautious.quote,before.quote)
        self.assertEqual(cautious.buyer,before.buyer)
        self.assertEqual(cautious.cost(True,True,True,True),80)
        uncertain=lab.evaluate("credit",replace(self.econ,signing_belief=.4))
        assured=lab.evaluate("credit",replace(self.econ,signing_belief=.7))
        self.assertGreater(uncertain.quote,assured.quote)
        self.assertLess(uncertain.buyer,assured.buyer)

    def test_invalid_draws_and_probabilities_fail_closed(self):
        for change in (dict(lots=6),dict(tight_cap=101),dict(preparation=-1),
                       dict(seller_scale=float("nan")),dict(signing_belief=0)):
            with self.assertRaises(ValueError):
                replace(self.econ,**change)
        for change in (dict(world="live"),dict(quote=True),dict(buyer=float("nan"))):
            with self.assertRaises(ValueError):
                lab.evaluate("fixed",self.econ,**change)
        with self.assertRaises(ValueError):
            lab.evaluate("unregistered",self.econ)
