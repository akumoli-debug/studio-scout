"""Paired replay tests with all external connections disabled."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from studio import checkpoints
from studio.licensing import holder_trial as lab
from studio.licensing.holder_report import render


class AccessSimulation(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        for guard in (patch.object(checkpoints,"ROOT",self.root/"cases"),
                      patch("socket.socket.connect",side_effect=AssertionError("Offline only"))):
            guard.start()
            self.addCleanup(guard.stop)
        self.day,self.cards,self.pool,self.labels=lab.frame()

    def test_same_708_empty_batches_and_exact_cost_reference(self):
        world=lab.WORLDS["pilot"]
        baseline=[[lab.simulate(c,"legacy",world) for c in lab.cases(self.pool,self.labels,41,i)]
                  for i in range(1000)]
        diagnostic=lab.diagnostic(baseline,self.pool)
        self.assertEqual(diagnostic["histogram"],{"0":708,"1":244,"2":45,"3":3})
        self.assertEqual(diagnostic["zero_farthest"],dict(contacted=11,called=227,scoped=103,
                                                          quoted=272,signed=17,delivered=78))
        self.assertEqual(sum(diagnostic["zero_reasons"].values()),708*25)
        self.assertEqual(sum(diagnostic["reasons"].values()),25000)
        self.assertEqual(diagnostic["zero_with_rights_hold"],95)
        self.assertAlmostEqual(diagnostic["probability_zero"],.71094834)
        reference=json.loads(Path("acquisition_flow/run/results.json").read_text())["worlds"][0]["rows"][-1]
        self.assertEqual(reference["id"],"all")
        for horizon in lab.HORIZONS:
            result=lab.summarize(baseline,horizon,False)[0]
            old=next(r for r in reference["snapshots"] if r["day"]==horizon)
            for key in (*lab.STAGES,"open"):
                self.assertAlmostEqual(result["counts"][key]/1000,old[key])
        self.assertIsNone(result["verified"])
        self.assertAlmostEqual(result["hours_per_accepted"],reference["hours_per_delivery"])
        self.assertAlmostEqual(result["hours_per_batch"],reference["operator_hours"])

    def test_missing_authority_stops_a_quote_and_vetoes_cannot_be_bypassed(self):
        sample=next(lab.cases(self.pool,self.labels,41,0))
        case=replace(sample,situation=replace(sample.situation,draws=(.5,)*26),
                     access=replace(sample.access,direct=.1),draws=(.9,.8,.98))
        # Pass every historical check except simulated access evidence.
        world=lab.WORLDS["pilot"]
        self.assertEqual(lab.simulate(case,"legacy",world).path.reason,"no_response")
        s=replace(case.situation,draws=tuple(.01 if i==3 else .5 for i in range(26)))
        case=replace(case,situation=s)
        self.assertEqual(lab.simulate(case,"legacy",world).path.reason,"accepted")
        self.assertEqual(lab.simulate(case,"tracked",world).path.reason,"missing_authority")
        case=replace(case,draws=(0,0,0))
        self.assertEqual(lab.simulate(case,"combined",world).path.reason,"accepted")
        for position,reason in ((0,"manual_hold"),(5,"fit_unverified"),(11,"manual_terms_hold"),
               (17,"rights_or_recipient_hold"),(18,"rights_or_recipient_hold"),(22,"delivery_failed"),
               (24,"failed_reproduction"),(25,"manual_final_hold")):
            changed=list(s.draws)
            changed[position]=0 if position==0 else .9999
            blocked=replace(case,situation=replace(s,draws=tuple(changed)))
            for strategy in (*lab.LABELS,lab.CEILING):
                self.assertEqual(lab.simulate(blocked,strategy,world).path.reason,reason)

    def test_gap_checks_and_narrow_terms_have_separate_effects(self):
        world=lab.WORLDS["pilot"]
        for c in lab.cases(self.pool,self.labels,42,1):
            tracked,gaps,terms,combined,limited=[lab.simulate(c,k,world)
                                               for k in ("tracked","gaps","terms","combined","gap_terms")]
            if tracked.contact:
                self.assertEqual(gaps,tracked)
                self.assertEqual(terms,limited)
            self.assertEqual(tracked.contact,terms.contact)
            self.assertEqual(gaps.contact,combined.contact)
            self.assertEqual(gaps.contact,limited.contact)
            self.assertEqual(lab.simulate(c,c.method,world),lab.simulate(c,"routed",world))
            for m in set(lab.METHODS)-{c.method}:
                self.assertEqual(lab.simulate(c,m,world),tracked)

    def test_zero_lift_world_keeps_costs_and_empty_results_are_undefined(self):
        result,cards=lab.experiment(77,10)
        self.assertEqual(len(cards),30)
        self.assertEqual(result["holds"],5)
        self.assertTrue(result["synthetic"])
        self.assertNotIn("archive",result["worlds"]["pilot"]["options"])
        self.assertFalse(result["learning_enabled"] or result["sending_enabled"])
        options=result["worlds"]["flat"]["options"]
        for key in ("routed","combined","gap_terms"):
            self.assertEqual(options[key]["365"]["counts"],options["tracked"]["365"]["counts"])
            self.assertGreater(options[key]["365"]["hours_per_batch"],options["tracked"]["365"]["hours_per_batch"])
        self.assertIsNone(lab.summarize([[],[]],365,True)[0]["hours_per_accepted"])
        self.assertNotIn(cards[0]["studio"],json.dumps(result))

    def test_report_is_inert_deterministic_and_refuses_overwrite(self):
        for sub in ("one","two"):
            lab.write_report(self.root/sub,41,4,repeat_seeds=2)
        for name in ("results.json","checklist.json","Rights.html","replications.csv"):
            self.assertEqual((self.root/"one"/name).read_bytes(),(self.root/"two"/name).read_bytes())
        self.assertEqual(len((self.root/"two"/"replications.csv").read_text().splitlines()),13)
        with self.assertRaises(ValueError):
            lab.write_report(self.root/"one",41,4)
        self.assertNotIn("</script><script>evil",render({},[dict(studio="</script><script>evil")]))
        self.assertFalse(checkpoints.ROOT.exists())
