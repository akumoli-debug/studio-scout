"""Matched channel, reviewer workload, hold and privacy regressions."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from studio import channels
from studio.licensing import channel_trial as sim
from studio.licensing.growth_calls import Profile
from studio.licensing.growth_market import Situation


def case(**draws):
    u=[.25]*26
    u[3]=.01
    for field,value in draws.items():
        u[int(field[1:])]=value
    return Situation(Profile("qa",True,True),0,"proof","timing",tuple(u))


def planning(**changes):
    return dict(namespace="planning",reviewed=True,as_of="2025-01-01",**changes)


def profiles():
    return planning(records=[dict(group=f"org-{i}",segment="qa",team_clue=True,sales_clue=False,
                                  held=i==1,suppressed=i==2) for i in range(1,8)])


GAP=sim.Access(direct=.90,freelancer=.01,inbound=.01,nominated="qa",candidate=.01,permission=.01)


class ChannelTrial(unittest.TestCase):
    def setUp(self):
        for key in ("socket.socket.connect","socket.getaddrinfo","studio.connectors._http",
                    "studio.connectors.clay_push","studio.coach.local_model","subprocess.run"):
            guard=patch(key,side_effect=AssertionError("Offline only"))
            guard.start()
            self.addCleanup(guard.stop)

    def test_all_routes_match_direct_conditionally_and_overlap_counts_once(self):
        for channel in sim.OTHER:
            r=sim.market([(case(),replace(GAP,nominated=channel))],sim.DEFAULTS)
            self.assertEqual(r["direct"]["contacted"],0)
            self.assertSetEqual(set(r),set(channels.CHANNELS)|{"pool","all"})
            for key,t in r.items():
                active=key in (channel,"pool","all","freelancer")
                self.assertEqual(t["contacted"],int(active))
                self.assertEqual(t[365,"accepted"],int(active))
                self.assertEqual(t["partners"],int(key=="freelancer" or (active and channel in channels.PARTNERS)))
            self.assertEqual(r["pool"]["checks"],1)
            self.assertEqual(r["all"]["checks"],2)
            self.assertEqual(r["all"]["contacted"],1)

    def test_manual_veto_direct_first_invalid_permissions_and_no_retry(self):
        for key,row in sim.market([(case(u0=.01),GAP)],sim.DEFAULTS).items():
            self.assertEqual(row["contacted"],0)
            self.assertEqual(row["held"],1)
        silent=sim.market([(case(u3=.99),replace(GAP,direct=.1))],sim.DEFAULTS)
        for row in silent.values():
            self.assertEqual(row["contacted"],1)
            self.assertEqual(row["introduced"],0)
            self.assertEqual(row[365,"called"],0)
        neither=sim.market([(case(),replace(GAP,permission=.95,freelancer=.99))],sim.DEFAULTS)
        self.assertEqual(neither["all"]["contacted"],0)
        self.assertEqual(neither["all"]["checks"],2)

    def test_all_approval_and_technical_failures_block_credit_but_use_time(self):
        for gate in (5,6,8,10,11,12,17,18,22,24,25):
            result=sim.market([(case(**{"u"+str(gate):.99}),GAP)],sim.DEFAULTS)
            a=result["all"]
            self.assertEqual(a[365,"accepted"],0)
            self.assertEqual(a[365,"quoted"],int(gate>=11))
            self.assertEqual(a[365,"signed"],int(gate>=22))
            self.assertEqual(a[365,"delivered"],int(gate>=24))
            self.assertEqual(a[365,"quote"],int(gate>=10))
            self.assertEqual(a[365,"signature"],int(gate>=11))
            self.assertEqual(a[365,"delivery"],int(gate>=22))

    def test_censoring_and_undefined_unit_labor_when_there_are_no_wins(self):
        p=case(u13=.99,u14=.1,u15=.99,u16=.99,u19=.99,u20=.1,u21=.99)
        g=sim.market([(replace(p,launch=28),GAP)],sim.DEFAULTS,"slow")
        self.assertEqual(g["all"][365,"accepted"],0)
        self.assertEqual(g["all"][365,"open"],1)
        s=sim.summarize([g,g],sim.DEFAULTS,1,"slow")
        self.assertIsNone(s["rows"][0]["per100_contacted"])
        for r in s["rows"]:
            self.assertIsNone(r["hours_per_delivery"])
            self.assertIsNone(r["saved_fraction"])
            self.assertIsNone(r["saved_hours_mc95"])

    def test_exact_replay_of_direct_and_inbound_manual_controls_and_shared_routes(self):
        baseline=json.loads((sim.PROJECT/"freelancer_channel/run/results.json").read_text())
        old={r["id"]:r for r in baseline["worlds"][0]["rows"]}
        with patch("studio.review.write",side_effect=AssertionError("Simulation must stay in memory")):
            study=sim.experiment()
        self.assertEqual((study["total"],study["eligible"],study["internal_plans_checked"]),(30,25,375))
        self.assertTrue(study["synthetic"] and study["human_review_only"])
        for k in ("automatic_activation","approved_for_contact","sending_enabled","purchasing_enabled",
                  "clearance_granted","learning_enabled"):
            self.assertFalse(study[k])
        self.assertSetEqual({c["id"] for c in study["channels"]},set(channels.CHANNELS))
        methods={w["id"]:{r["id"]:r for r in w["rows"]} for w in study["worlds"]}
        base=methods["base"]
        for oldkey,newkey in (("direct","direct"),("inbound","freelancer")):
            a,b=old[oldkey],base[newkey]
            for key in ("contacted","accepted","signed","delivered","per100_contacted","per100_assigned"):
                self.assertEqual(a[key],b[key])
            self.assertAlmostEqual(a["hours_per_delivery"],b["manual_hours_per_delivery"])
        for key,row in base.items():
            self.assertEqual(row["assigned"],25)
            self.assertAlmostEqual(row["held"]+row["contacted"]+row["no_route"],25)
            self.assertLessEqual(row["contacted"],base["all"]["contacted"])
            self.assertAlmostEqual(sum(item["assisted"] for item in row["stages"]),row["operator_hours"]*60)
            self.assertAlmostEqual(sum(item["manual"] for item in row["stages"]),row["manual_hours"]*60)
            for scenario in ("half","none","rework"):
                self.assertEqual(row["accepted"],methods[scenario][key]["accepted"])
                self.assertEqual(row["manual_hours"],methods[scenario][key]["manual_hours"])
            self.assertLess(row["hours_per_delivery"],methods["half"][key]["hours_per_delivery"])
            self.assertGreater(methods["none"][key]["operator_hours"],row["manual_hours"])
            self.assertGreater(methods["rework"][key]["operator_hours"],methods["none"][key]["operator_hours"])
            self.assertLessEqual(methods["scarce"][key]["contacted"],row["contacted"])
            self.assertLessEqual(methods["slow"][key]["snapshots"][1]["accepted"],row["snapshots"][1]["accepted"])

    def test_custom_population_and_calibration_remove_identifiers_and_do_not_learn(self):
        inputs=profiles()
        settings=planning(assumptions={"response":dict(n=400,value=0)})
        before=deepcopy(inputs)
        study=sim.experiment(runs=4,profiles=inputs,calibration=settings)
        self.assertEqual(inputs,before)
        self.assertEqual((study["eligible"],study["total"]),(5,7))
        self.assertIsNone(study["internal_plans_checked"])
        self.assertNotIn("org-",str(study))
        self.assertNotIn("response",study["calibration"]["priors"])
        self.assertIn("gap_nomination",study["calibration"]["priors"])
        self.assertEqual(study["calibration"]["reviewed_counts"],{"response":400})
        self.assertEqual(study["worlds"][0]["rows"][-1]["called"],0)
        inputs["records"].reverse()
        self.assertEqual(study,sim.experiment(runs=4,profiles=inputs,calibration=settings))

    def test_reject_unreviewed_duplicates_private_fields_invalid_costs_and_gate_overrides(self):
        good=profiles()
        for bad in (dict(good,reviewed=1),dict(good,namespace="operator"),
                    dict(good,records=good["records"]*2),dict(good,records=good["records"][:2]),
                    dict(good,records=[dict(good["records"][3],email="private")])):
            with self.assertRaises(ValueError):
                sim.experiment(runs=2,profiles=bad)
        for key,value,n in (("response",1.2,10),("manual_hold",.5,1),("response",True,1),
                            ("direct_access",.5,0),("quote_saved_minutes",35,3),("screen_minutes",0,3)):
            with self.assertRaises(ValueError):
                sim.experiment(runs=2,calibration=planning(assumptions={key:dict(value=value,n=n)}))
        for runs in (True,0,1,5001):
            with self.assertRaises(ValueError):
                sim.experiment(runs=runs)

    def test_offline_html_and_json_replay_to_fresh_destinations_only(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"study"
            source=Path(folder)/"profiles.json"
            source.write_text(json.dumps(profiles()),encoding="utf-8")
            result=sim.build(p,runs=4,profiles=source)
            html=(p/"Channels.html").read_text(encoding="utf-8")
            self.assertEqual(result,json.loads((p/"results.json").read_text(encoding="utf-8")))
            self.assertEqual(result,json.loads(html.split('id="study">')[1].split("</script>")[0]))
            self.assertIn("default-src 'none'",html)
            for value in ("mailto:","fetch(","http://","https://","XMLHttpRequest","localStorage","innerHTML"):
                self.assertNotIn(value,html)
            for bad in (p,sim.PROJECT/"demo"/"forbidden"):
                with self.assertRaises(ValueError):
                    sim.build(bad,runs=2)
            source.write_text('{"reviewed":false,'+json.dumps(profiles())[1:],encoding="utf-8")
            with self.assertRaises(ValueError):
                sim.experiment(runs=2,profiles=source)

    def test_anonymous_inputs_and_response_sensitivity_apply_to_all_three_replays(self):
        from studio.licensing import growth, speed, reach, planning as inputs
        options = dict(runs=3,wave=2,profiles=profiles(),
                       calibration=planning(assumptions={"response":{"value":0,"n":60}}))
        a,_ = growth.experiment(blocks=1,**options)
        b = speed.experiment(**options)
        c = reach.experiment(**options)
        for report in (a,b,c):
            self.assertEqual((report["total"],report["eligible"]),(7,5))
            self.assertEqual(report["calibration"]["reviewed_counts"],{"response":60})
            self.assertFalse(report.get("cards") or report.get("plans"))
            self.assertNotIn("org-",str(report))
            self.assertFalse(report["automatic_activation"] or report["sending_enabled"])
        self.assertEqual(a["worlds"][0]["policies"]["control"]["mean"],0)
        self.assertEqual(b["methods"][0]["calls"],0)
        self.assertEqual(c["worlds"][0]["rows"][0]["calls"],0)
        self.assertEqual(inputs.response(.21),.21)
        with self.assertRaises(ValueError):
            reach.experiment(**dict(options,runs=0))
        self.assertEqual(inputs.response(.21),.21)
