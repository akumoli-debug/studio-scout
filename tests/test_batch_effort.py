"""Invented aggregate field reports only. No files, contacts or case writes."""
from collections import Counter
import json
import unittest

from studio import buyer_clusters, clock


class BatchEffort(unittest.TestCase):
    def setUp(self):
        self.plans={}
        self.rows={}
        self.studies={}
        self.arms={}

    def batch(self,minutes,wins=0,*,study="",scope="scope",arm="all",held=5):
        name=f"batch-{len(self.plans)+1}"
        start=len(self.rows)+1
        keys=[f"org-{i}" for i in range(start,start+30-held)]
        self.plans[name]=dict(scope=scope,at="2025-01-01T00:00:00+00:00",
                              held=held,assignments={k:{} for k in keys})
        self.arms[name]=arm
        for i,k in enumerate(keys):
            self.rows[k]=Counter(accepted=int(i<wins),unresolved=0,logged_minutes=minutes,
                                 preparation_minutes=3,missing_minutes=0)
            self.studies[k]=study
        return keys

    def report(self,day="2026-01-01"):
        with clock.at(day):
            return buyer_clusters.summarize(self.plans,self.rows,lambda name,design:self.arms[name],
                                            self.studies)

    def withheld(self,reason):
        r=self.report()[0]
        self.assertFalse(r["effort_complete"])
        self.assertIn(reason,r["effort_withheld"])
        for key in ("logged_hours_per_batch","logged_hours_per_acceptance","logged_minutes"):
            self.assertIsNone(r[key])
        return r

    def test_pools_all_case_logs_including_losses_and_counts_each_delivery_once(self):
        self.batch(12,wins=3)
        self.batch(15,held=10)
        r=self.report()[0]
        self.assertEqual(r["counts"]["screened"],60)
        self.assertEqual(r["counts"]["held"],15)
        self.assertEqual(r["empty_rate"],.5)
        self.assertTrue(r["effort_complete"])
        self.assertEqual(r["effort_withheld"],[])
        self.assertEqual(r["accepted_deliveries"],3)
        self.assertEqual(r["logged_minutes"],600)
        self.assertEqual(r["logged_hours_per_batch"],5)
        self.assertAlmostEqual(r["logged_hours_per_acceptance"],10/3)
        self.assertIn("held profiles",r["effort_scope"])
        self.assertIn("overhead",r["effort_scope"])
        self.assertNotIn("org-",json.dumps(r))

    def test_empty_batches_still_measure_time(self):
        self.batch(12)
        r=self.report()[0]
        self.assertEqual(r["logged_hours_per_batch"],5)
        self.assertEqual(r["accepted_deliveries"],0)
        self.assertIsNone(r["logged_hours_per_acceptance"])

    def test_missing_time_withholds_the_entire_group_without_changing_empty_share(self):
        self.batch(12,1)
        key=self.batch(12)[0]
        for bad in (None,0,-1,True,12.5):
            self.rows[key]["logged_minutes"]=bad
            self.assertEqual(self.withheld("missing_minutes")["empty_rate"],.5)
        self.rows[key]["logged_minutes"]=12
        self.rows[key]["missing_minutes"]=1
        self.assertEqual(self.withheld("missing_minutes")["accepted_deliveries"],1)
        self.rows[key].pop("missing_minutes")
        self.withheld("missing_minutes")
        self.rows[key].pop("logged_minutes")
        self.withheld("missing_minutes")

    def test_unresolved_member_of_productive_batch_prevents_cost_estimate(self):
        keys=self.batch(12,1)
        self.rows[keys[-1]]["unresolved"]=1
        r=self.withheld("unresolved")
        self.assertIsNone(r["accepted_deliveries"])
        self.assertEqual(r["empty_rate"],0)
        self.assertTrue(r["complete"])

    def test_maturity_missing_members_and_mixed_protocols_block_labor_reporting(self):
        keys=self.batch(12,1,study="study-1")
        immature=self.report("2025-12-31")[0]
        self.assertIn("immature",immature["effort_withheld"])
        self.assertIsNone(immature["logged_hours_per_batch"])
        self.studies[keys[-1]]="verified-v1/study-1"
        self.assertEqual(self.withheld("withheld")["reuse_study"],"mixed")
        self.rows.pop(keys[-1])
        self.assertEqual(self.withheld("withheld")["reuse_study"],"study-1")

    def test_scope_arm_and_study_are_distinct_denominators(self):
        self.batch(12,1)
        self.batch(24,2,study="study-1")
        self.batch(36,1,study="verified-v1/study-1")
        self.batch(48,1,scope="other")
        self.batch(60,1,arm="control")
        rows={(r["scope"],r["arm"],r["reuse_study"]):r["logged_hours_per_batch"] for r in self.report()}
        self.assertEqual(rows,{("scope","all",None):5,("scope","all","study-1"):10,
                               ("scope","all","verified-v1/study-1"):15,
                               ("other","all",None):20,("scope","control",None):25})
