"""Deterministic cross-checks for the fixed overlap and targeted mechanisms."""
from itertools import product
from math import asin, pi, sqrt
import unittest
from unittest.mock import patch

from studio.licensing import holder_trial, reuse_expectation as study, reuse_model as model


class ReuseExpectation(unittest.TestCase):
    def test_joint_probability_independent_and_conditional_normal(self):
        for cutoff in (0,.2,.5,.9,1):
            self.assertAlmostEqual(study._joint(cutoff,.84,0,64),cutoff*.84)
        rho=study.PARTIAL.correlation
        self.assertAlmostEqual(study._joint(.5,.5,rho,64),.25+asin(rho)/(2*pi),places=8)
        # Alternate integration along the rank's normal score, rather than
        # integrating the bivariate normal correlation derivative.
        normal=study.NORMAL
        def integrand(x):
            return normal.pdf(x)*normal.cdf((normal.inv_cdf(.77)-rho*x)/sqrt(1-rho*rho))
        for rank in (.686,.795):
            other=study._integrate(integrand,-10,normal.inv_cdf(rank),512)
            self.assertAlmostEqual(study._joint(rank,.77,rho,64),other,places=8)
        with self.assertRaises(ValueError):
            study._integrate(lambda x:x,0,1,5)

    def test_reuse_selection_probability_by_enumeration(self):
        # Under the main model, two independent alternative flags. Sum the
        # decision tree including false flags, misses and precedence of slot 1.
        for setting in (model.BASE,*(s for _,_,s in model.STRESS.values())):
            base=1-study.OVERLAP.overlap
            chance=base*(1-setting.false_match)
            for primary,first,second,flag1,flag2 in product((False,True),repeat=5):
                fresh=base*(1-setting.shared)+primary*setting.shared
                probability=base*setting.false_match if primary else study.OVERLAP.overlap*setting.coverage
                for new,flag in ((first,flag1),(second,flag2)):
                    signal=setting.gap_signal if new else setting.redundant_signal
                    probability*= (fresh if new else 1-fresh)*(signal if flag else 1-signal)
                selected=model.select("scope","budget",model.FileView(True,(flag1,flag2)),True)
                if selected and (first,second)[selected-1]:
                    chance+=probability*setting.useful
            self.assertAlmostEqual(study._new_information(setting),chance)
        self.assertAlmostEqual(study._new_information(None),.5)
        self.assertAlmostEqual(study._new_information(model.BASE),.724)

    def test_annual_gate_bounds_and_convergence_without_random_draws(self):
        with patch("socket.socket.connect",side_effect=AssertionError("Offline only")), \
             patch("random.Random.random",side_effect=AssertionError("No simulated draws")):
            pool=holder_trial.frame()[2]
            result=study.check(pool)
            self.assertLessEqual(result["latest_day_bound"],365)
            self.assertEqual(result["intervals"],[32,64])
            self.assertLess(result["max_change"],1e-7)
            self.assertAlmostEqual(result["control"],.50387032,places=7)
            self.assertAlmostEqual(result["targeted"],.49237541,places=7)
            self.assertAlmostEqual(study._empty(pool,model.STRESS["same"][2],64),result["control"])
            with self.assertRaises(ValueError):
                study.check(pool[1:])
