"""Rehearse freelance routes without identities, external calls or operator writes."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from studio import clock
from studio.licensing import __main__ as cli
from studio.licensing import freelancer_trial as trial
from studio.licensing import freelancers
from studio.licensing.growth_calls import Profile
from studio.licensing.growth_market import Situation


def attempt(method="intro", world="same", *, gap=True, tip=True, covered=True, draws=None):
    u = [.25]*26
    u[3] = .01
    for i, v in (draws or {}).items():
        u[i] = v
    case = Situation(Profile("qa", True, True), 0, "proof", "timing", tuple(u))
    access = (.95 if gap else .01, .01 if covered else .99, .10, .01 if tip else .99)
    return trial.simulate(case, access, trial.METHODS[method], trial.SCENARIOS[world])


class FreelancerTrialTests(unittest.TestCase):
    def test_fill_only_a_gap_and_do_not_retry_a_direct_refusal(self):
        self.assertEqual(attempt("direct").outcome.reason, "no_route")
        self.assertEqual(attempt("intro").source, "introduced")
        self.assertEqual(attempt("intro", covered=False).source, "")
        self.assertEqual(attempt("intro", gap=False), attempt("direct", gap=False))
        self.assertEqual(attempt("intro").outcome.days[0], attempt("direct",gap=False).outcome.days[0]+7)
        for method in trial.METHODS:
            a = attempt(method, gap=False, draws={3:.95})
            self.assertEqual(a.source, "direct")
            self.assertEqual(a.outcome.reason, "no_response")
            self.assertFalse(a.helper)

    def test_inbound_must_arrive_and_unusable_tips_still_consume_time(self):
        self.assertEqual(attempt("inbound",tip=False).source,"")
        self.assertEqual(attempt("inbound").source,"introduced")
        for overrides in (dict(gap=False),dict(covered=False),dict(draws={0:0})):
            seen = attempt("inbound",**overrides)
            skipped = attempt("inbound",tip=False,**overrides)
            self.assertEqual(seen.source,skipped.source)
            self.assertNotEqual(seen.source,"introduced")
            self.assertEqual(seen.outcome,skipped.outcome)
            self.assertEqual(seen.operator-skipped.operator,12)

    def test_approvals_stay_outside_strategy_and_quotes_are_not_license_credit(self):
        for method in trial.METHODS:
            gap = trial.METHODS[method].introductions
            for i, reason, stages in ((0,"manual_hold",0), (11,"manual_terms_hold",3),
                                     (17,"rights_or_recipient_hold",3), (18,"rights_or_recipient_hold",3),
                                     (22,"delivery_failed",4), (24,"failed_reproduction",5),
                                     (25,"manual_final_hold",5)):
                a = attempt(method, gap=gap, draws={i:0 if i==0 else .99})
                self.assertEqual(a.outcome.reason,reason)
                self.assertEqual(len(a.outcome.days),stages)
                tally = Counter()
                trial.count(tally,a)
                self.assertEqual(tally["contacted"],int(i!=0))
                self.assertEqual(tally["quotes"],int(stages>=3))
                self.assertEqual(tally["signed"],int(stages>=4))
                self.assertEqual(tally["delivered"],int(stages>=5))
                self.assertEqual(tally["accepted"],0)

    def test_helper_only_after_scope_and_never_changes_outcome(self):
        for i in (5,6,8):
            self.assertFalse(attempt("both",draws={i:.99}).helper_checked)
        assisted = attempt("both")
        alone = attempt("intro")
        self.assertTrue(assisted.helper)
        self.assertEqual(assisted.outcome,alone.outcome)
        self.assertEqual(assisted.operator-alone.operator,5+8-30)
        self.assertEqual(assisted.partner-alone.partner,45)
        tally = Counter()
        trial.count(tally,assisted)
        self.assertEqual(tally["from_introductions"],1)
        self.assertEqual(tally["assisted_deliveries"],1)
        self.assertEqual(tally["accepted"],1)
        self.assertEqual(tally["contacted"],1)

    def test_time_costs_include_failures_and_unresolved_cases_do_not_earn_credit(self):
        base = 8+10+30+45
        for i,minutes in ((10,35),(12,35+55),(17,35+55),(22,35+55+75),(25,35+55+75)):
            self.assertEqual(attempt("direct",gap=False,draws={i:.99}).operator,base+minutes)
        a = attempt("intro","slow",draws={13:.99,14:.1,15:.99,16:.99,19:.99,20:.1,21:.99})
        tally = Counter()
        trial.count(tally,a)
        self.assertEqual(tally["accepted180"],0)
        self.assertEqual(tally["open180"],1)
        self.assertEqual(tally["open365"],1)
        self.assertEqual(tally["accepted"],0)

    def test_ratios_and_break_even_use_pooled_time_and_count_failures(self):
        base, test = Counter(), Counter()
        trial.count(base,attempt("direct",gap=False))
        trial.count(test,attempt("intro"))
        trial.count(test,attempt("intro",covered=False))
        trial.count(test,attempt("intro",draws={3:.98}))
        stats = trial.report(test,base,1,12)
        self.assertEqual(stats["hours_per_delivery"],test["operator_minutes"]/60)
        self.assertEqual(stats["per100_contacted"],50)
        self.assertEqual(stats["per100_assigned"],100/3)
        self.assertAlmostEqual(stats["check_limit_minutes"]*3+test["operator_minutes"]-36,base["operator_minutes"])
        self.assertGreater(stats["needed"],stats["additional"])
        self.assertAlmostEqual(stats["accepted_per_100_operator_hours"],100/stats["hours_per_delivery"])
        zero = Counter()
        trial.count(zero,attempt("direct"))
        undefined = trial.report(zero,zero,1,12)
        for k in ("hours_per_delivery","partner_hours_per_delivery","per100_contacted","needed","check_limit_minutes"):
            self.assertIsNone(undefined[k])

    def test_paired_study_with_holds_no_route_advantage_and_no_external_io(self):
        with patch("socket.socket.connect", side_effect=AssertionError), \
                patch("studio.connectors._http", side_effect=AssertionError), \
                patch("studio.review.write", side_effect=AssertionError), \
                patch("subprocess.run", side_effect=AssertionError):
            study = trial.experiment(41,12)
            self.assertEqual(study,trial.experiment(41,12))
        self.assertEqual((study["eligible"],study["total"]),(25,30))
        self.assertTrue(study["synthetic"])
        self.assertFalse(any(study[k] for k in ("automatic_activation","sending_enabled","purchasing_enabled","clearance_granted")))
        self.assertEqual(len(study["examples"]),8)
        self.assertTrue(all(e["synthetic"] and e["namespace"]=="simulation" for e in study["examples"]))
        self.assertEqual(len(study["worlds"]),6)
        for world in study["worlds"]:
            rows = {r["id"]:r for r in world["rows"]}
            self.assertSetEqual(set(rows),set(trial.METHODS))
            for r in rows.values():
                self.assertEqual(r["assigned"],25)
                self.assertAlmostEqual(r["contacted"],r["introduced"]+r["direct"])
                self.assertAlmostEqual(r["contacted"]+r["manual_hold"]+r["no_route"],25)
                self.assertEqual(r["direct"],rows["direct"]["direct"])
                self.assertAlmostEqual(r["accepted"],rows["direct"]["accepted"]+r["from_introductions"])
                for seq in (("contacted","conversations","scopes","quotes","signed","delivered","accepted"),
                            ("accepted","accepted180","accepted60")):
                    for prev,nxt in zip(seq,seq[1:]):
                        self.assertGreaterEqual(r[prev], r[nxt])
                if world["id"]=="none":
                    self.assertEqual(r["accepted"],rows["direct"]["accepted"])
                    self.assertGreaterEqual(r["operator_minutes"],rows["direct"]["operator_minutes"])
        for n in (True,1,5001):
            with self.assertRaises(ValueError):
                trial.experiment(41,n)

    def test_cli_writes_only_fresh_simulation_and_round_trips_local_dashboard(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)/"run"
            with patch.object(sys,"argv",["scout","--freelancer-trial",str(root),"--runs","3"]), redirect_stdout(StringIO()):
                cli.main()
            self.assertEqual({p.name for p in root.iterdir()},{"Freelancers.html","results.json"})
            html = (root/"Freelancers.html").read_text(encoding="utf-8")
            embedded = html.split('id="study">',1)[1].split("</script>",1)[0]
            result = json.loads((root/"results.json").read_text(encoding="utf-8"))
            self.assertEqual(json.loads(embedded),result)
            self.assertEqual(result["namespace"],"simulation")
            self.assertIn("default-src 'none'",html)
            self.assertNotIn("__FREELANCER_DATA__",html)
            with self.assertRaises(ValueError):
                freelancers.review(result)
            for bad in (root,cli.PROJECT/"demo"/"unrequested-test"):
                with self.assertRaises(ValueError):
                    trial.build(bad,41,2)

    def test_cli_register_is_read_only_and_rejects_overwritten_suppression(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"register.json"
            data = json.dumps(dict(namespace="operator",campaign=freelancers.CAMPAIGN,
                                   as_of=clock.today().isoformat(),register_reviewed=True,
                                   prior=[],suppressed=[],records=[]))
            path.write_text(data,encoding="utf-8")
            with patch.object(sys,"argv",["scout","--freelancers",str(path)]),redirect_stdout(StringIO()) as stdout:
                cli.main()
                self.assertEqual(path.read_text(encoding="utf-8"),data)
                self.assertFalse(json.loads(stdout.getvalue())["approved_for_contact"])
                path.write_text('{"suppressed":["org-1"],'+data[1:],encoding="utf-8")
                with self.assertRaises(ValueError):
                    cli.main()
            self.assertEqual(list(Path(folder).iterdir()),[path])


if __name__=="__main__":
    unittest.main()
