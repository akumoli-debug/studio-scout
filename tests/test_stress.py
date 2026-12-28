"""Local-only tests for the fictional delayed-feedback experiment."""
import unittest
from unittest.mock import patch
from studio import stress,learning


class Stress(unittest.TestCase):
    def setUp(self):
        networking = patch('socket.socket.connect',side_effect=AssertionError('offline only'))
        networking.start()
        self.addCleanup(networking.stop)

    def test_delivery_and_entity_partition(self):
        events,totals=stress.schedule(7111)
        observed={}
        original=[]
        duplicate_count=0
        for t in range(1,stress.ROUNDS+1):
            arrived=events[t]
            # Duplicate retries can arrive one round later than first delivery.
            self.assertTrue(all(0<=t-origin<=3 for origin,_ in arrived))
            unique=stress.dedup(arrived,observed)
            self.assertTrue(all(0<=t-origin<=2 for origin,_ in unique))
            duplicate_count+=len(arrived)-len(unique)
            original.extend(unique)
        self.assertEqual(len(original)+totals['missing']+totals['late'],totals['generated'])
        self.assertGreater(duplicate_count,0)
        self.assertTrue(all(totals[k]>0 for k in ('delayed','missing','late')))
        self.assertEqual(0,len(stress.dedup(original,observed)))
        all_train={row[0] for _,row in original}
        validation={r[0] for r in stress.cohort(7111,'validation',0,20,True)}
        final={r[0] for r in stress.cohort(7111,'test',0,20,True)}
        self.assertFalse(all_train & (validation | final))
        self.assertFalse(validation & final)
        with self.assertRaises(ValueError):
            stress.dedup([(0,original[0][1])],observed)

    def test_known_bad_policy_and_fixed_checks(self):
        result=stress.rejection_drill()
        self.assertTrue(result['decision'].startswith('reject'))
        self.assertLess(result['candidate'],result['before'])
        valid=stress.as_set(stress.cohort(7112,'validation',0,40,True))
        baseline=learning.policy()
        fraud=learning.policy()
        fraud['permission']=True
        with self.assertRaises(ValueError):
            stress.select(baseline,fraud,valid)
        del fraud['permission']
        fraud['lead']['permission']=1
        with self.assertRaises(ValueError):
            stress.select(baseline,fraud,valid)
        with patch('studio.stress.sim.gates',return_value=False):
            candidate=learning.policy()
            candidate['pair']={'ask_a':1,'ask_b':1}
            kept,actions=stress.select(baseline,candidate,valid)
            self.assertEqual(kept,baseline)
            self.assertTrue(all('fixed checks failed' in r['decision'] for r in actions.values()))

    def test_final_test_generated_last_and_only_once(self):
        with patch('studio.stress.cohort',wraps=stress.cohort) as collect:
            audit=stress.paired(7114)
        splits=[call.args[1] for call in collect.call_args_list]
        self.assertEqual('test',splits[-1])
        self.assertEqual(1,splits.count('test'))
        self.assertEqual(2,splits.count('validation'))
        self.assertEqual(0,audit['safety']['trained'][1])
        self.assertEqual(stress.ROUNDS,len(audit['rounds']))
        for entry in audit['rounds']:
            self.assertIn(entry['adaptive']['active'],audit['versions'])
            self.assertIn(entry['ordinary']['active'],audit['versions'])
        shift=audit['rounds'][stress.SWITCH-1]
        self.assertEqual(shift['unique_train']-shift['late_prior_era'],shift['adaptive']['lead_fit_n'])

    def test_restart(self):
        drill=stress.rollback_drill()
        self.assertEqual('simulation',drill['namespace'])
        self.assertEqual(['freeze','rollback','resume'],[r['action'] for r in drill['history'] if 'action' in r])
        self.assertEqual('idle',drill['operations'][-1]['decision'])
        self.assertTrue(drill['restored_previous_weights'])

    def test_bootstrap_is_paired(self):
        s=stress.summarize([0,4,6],[1,5,7],907)
        self.assertEqual([1,1],s['ci95'])
        self.assertEqual(3,s['better'])
        with self.assertRaises(ValueError):
            stress.run(count=4000)
