import csv
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from studio import supply


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name)
        self.rows=supply.intake(supply.ROOT/'data/example_intake.csv')

    def test_seed_offline_and_exports(self):
        with patch('socket.socket.connect',side_effect=AssertionError('offline')):
            ranked=supply.export(supply.seed(),self.folder)
        self.assertEqual(len(ranked),13)
        self.assertEqual(sum(r['Batch']=='Priority' for r in ranked),10)
        self.assertTrue(all(r['Signatory']=='Unverified' for r in ranked))
        self.assertTrue(all(not r['Evidence date'] and 'Prior' in r['Provenance'] for r in ranked))
        self.assertTrue(all('github.com' not in str(r) for r in ranked))
        self.assertTrue(all(r['Trace']=='unknown' for r in ranked))
        for name,size in [('ranked',13),('top_ten',10),('reserves',3),('merge_audit',13),('parent_review',1)]:
            with (self.folder/(name+'.csv')).open(encoding='utf-8-sig') as f:
                self.assertEqual(len(list(csv.DictReader(f))),size)

    def test_merge_two_labels_and_preserve_co_publishing(self):
        rows=list(self.rows)
        ranked,audit=supply.rank(rows[:2])
        self.assertEqual(len(ranked),1)
        self.assertIn('Dune Rider',ranked[0]['All titles'])
        self.assertIn('Garden Crossing',ranked[0]['All titles'])
        self.assertEqual(ranked[0]['Publisher labels'],'Fir Path Tools | Juniper Press | Sunline')
        self.assertEqual([i['Action'] for i in audit].count('Merged'),1)
        self.assertEqual(audit[0]['Group'],audit[1]['Group'])

    def test_same_publisher_distinct_studios(self):
        rows=list(self.rows)
        ranked,_=supply.rank([rows[0],rows[2]])
        self.assertEqual(len(ranked),2)
        self.assertTrue(all('Shared publisher Juniper Press' in r['Related company review'] for r in ranked))

    def test_contractor_only_art_permission(self):
        case=list(self.rows)[3]
        row=supply.export([case],self.folder)[0]
        self.assertEqual(row['Batch'],'Hold')
        self.assertIn('separate rights holder for art',row['Next action'])
        self.assertIn('Hold',row['Rights'])
        with (self.folder/'top_ten.csv').open(encoding='utf-8-sig') as f:
            self.assertEqual(len(list(csv.DictReader(f))),0)

    def test_trace_points_and_unknown_route(self):
        row=list(self.rows)[0]
        self.assertEqual(supply.score(dict(row,trace='offered'))[1]-supply.score(row)[1],25)
        ranked,_=supply.rank([dict(row,contact='',source_contact='')])
        self.assertFalse(ranked[0]['Published route'])
        self.assertEqual(ranked[0]['Batch'],'Hold')

    def test_conflicting_legal_entities_not_merged(self):
        row=list(self.rows)[0]
        ranked,_=supply.rank([row,dict(row,legal_entity='Fir Path Inc')])
        self.assertEqual(len(ranked),2)
        self.assertTrue(all(r['Batch']=='Hold' for r in ranked))

    def test_input_validation_and_spreadsheet_safety(self):
        d=dict(channel='Steam',title='Game',developer='Test',domain='test.example',
               listing_url='https://store.steampowered.com/app/112/',contact_page='',
               terms_url='',publisher='',evidence_date='')
        for invalid in [dict(channel='Epic'),dict(terms_url='javascript:run()'),dict(evidence_date='bad'),
                        dict(contact='unverified@test.example'),dict(listing_url='https://gitHub.com/demo')]:
            with self.assertRaises(ValueError):
                supply.parse_row({**d,**invalid},2)
        path=self.folder/'values.csv'
        supply.emit(path,['cell'],[{'cell':' =2+2'}])
        with path.open(encoding='utf-8-sig') as f:
            self.assertTrue(next(csv.DictReader(f))['cell'].startswith("'"))
