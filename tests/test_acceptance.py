from unittest import TestCase
from datetime import date
from copy import deepcopy
from studio import sim, deals, acceptance

class FileTests(TestCase):
    def setUp(self):
        self.row=sim.load("scope.json")
        self.m=sim.load("manifest.json")
    def test_each_asset(self):
        self.assertEqual({f['kind'] for f in self.m['files']},{'code','art','layout','trace'})
        for i in range(4):
            for key,bad in [('expires','2026-01-01'),('evidence_ref',' '),('uses',['training']),('revision',None)]:
                m=deepcopy(self.m)
                m['files'][i][key]=bad
                self.assertEqual(deals.rights(self.row,m,as_of=date(2026,12,25))['status'],'hold')
    def test_approvals(self):
        for key in ('contractor','publisher'):
            m=deepcopy(self.m);m['approvals'][key]['status']='pending'
            self.assertEqual(deals.rights(self.row,m)['status'],'hold')
        m=deepcopy(self.m);m['dependencies'][0]['status']='cleared'
        self.assertEqual(deals.rights(self.row,m)['status'],'hold')
        self.assertEqual(deals.rights(dict(self.row,legal_entity="Unrelated"),self.m)['status'],'hold')
    def test_challenges(self):
        demo=acceptance.scenarios()
        self.assertEqual([k for k,v in demo["cases"].items() if v['status']=='review'],['Private evaluation'])
        self.assertEqual(demo['trace']['status'],'reproduced')
        self.assertEqual(demo['failed_trace']['status'],'mismatch')
        self.assertEqual(acceptance.check(self.row,dict(self.m,authority=False),sim.load("trace.json"))["status"],"skipped")
        self.assertEqual(acceptance.check(self.row,self.m,dict(sim.load("trace.json"),revision="other"))["status"],"mismatch")
