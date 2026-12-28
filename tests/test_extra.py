from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import rehearsal
from studio import podcast,review,sim,pipeline

class Drill(TestCase):
    def test_rehearsal(self):
        result=rehearsal.run()
        self.assertEqual(0,result['network_calls'])
        self.assertEqual('review_only',result['preview']['status'])
        self.assertIn('recording boat',result['preview']['body'])
        self.assertNotIn('settings menu',result['preview']['body'])
        self.assertNotIn('castle',result['preview']['body'])
    def test_transcript_retrieval(self):
        with patch('studio.podcast._download',return_value=b'Host: No.\nTavi Orel: We test replay drift on one crossing.') as get:
            tape=podcast.extract('https://example.org/partner.vtt','Tavi Orel','example.org')
            self.assertEqual(len(tape),1)
            self.assertIn('crossing',tape[0]['text'])
            for url in ['http://example.org/partner.vtt','https://other.org/t.txt','https://example.org/t.txt?x=1']:
                with self.assertRaises(ValueError):podcast.extract(url,'Tavi Orel','example.org')
            get.assert_called_once()
    def test_sample_and_domain_hold(self):
        fixture=sim.load('invited.json')
        fixture['domain']='VellumKite.Example'
        with self.assertRaises(ValueError):pipeline.research(fixture,mode='partner',live=True,github=True)
    def test_payload_edit(self):
        obj={'body':'initial','mode':'business'}
        before=pipeline.snapshot(obj)
        obj['body']='rewrite'
        self.assertNotEqual(before,pipeline.snapshot(obj))
