"""No external connections. Exercise live adapter contracts against fixed responses."""
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from studio import connectors as c


class AdapterTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {
            "GITHUB_TOKEN":"test-github", "APOLLO_API_KEY":"test-apollo",
            "CLAY_WEBHOOK_URL":"https://api.clay.com/v3/sources/webhook/sample-local",
            "CLAY_WEBHOOK_TOKEN":"test-clay"}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        mock = patch.object(c,"build_opener")
        self.request = mock.start().return_value.open
        self.addCleanup(mock.stop)
        self.request.side_effect = AssertionError("No unmocked calls permitted")
        self.payload = dict(studio="Cloud", person="Alex Song", title="Producer", subject="A puzzle pilot",
                            body="Can we discuss a licensing pilot?", source_urls=["https://example.org/episode"],
                            draft_id="demo-001", status="review_only")

    def respond(self,*objects):
        responses=[io.BytesIO(json.dumps(obj).encode()) for obj in objects]
        for response in responses: response.status=200
        self.request.side_effect=responses

    def test_public_commits(self):
        sha="a"*40
        good={"author":{"login":"alex"},"sha":sha,"commit":{"message":"Add replay export\n\nprivate notes", "author":{"email":"hidden@example.org"}}}
        self.respond({"private":False,"full_name":"Cloud/Games"},
                     [good,dict(good,author=None),dict(good,sha="b"*40,author={"login":"other"}),dict(good,sha="c"*40,commit={"message":"ping personal@example.org"})])
        self.assertEqual(c.github_commits("Cloud/Games","alex",authorized=True), [
            {"id":"gh-"+sha, "author":"alex","text":"Add replay export","url":"https://github.com/Cloud/Games/commit/"+sha}])
        request=self.request.call_args.args[0]
        self.assertEqual(parse_qs(urlsplit(request.full_url).query),{"author":["alex"],"per_page":["10"]})
        self.assertEqual(request.get_header("Authorization"),"Bearer test-github")

    def test_private_or_unauthorized_blocks(self):
        with self.assertRaises(ValueError): c.github_commits("Cloud/Games","alex")
        with self.assertRaises(ValueError): c.github_commits("Cloud/..","alex",authorized=True)
        self.request.assert_not_called()
        self.respond({"private":True,"full_name":"Cloud/Games"})
        with self.assertRaises(ValueError): c.github_commits("Cloud/Games","alex",authorized=True)
        self.assertEqual(self.request.call_count,1)

    def test_transcript_formats(self):
        source="https://studio.example/episode"
        for ext,body in [("vtt","WEBVTT\n\n1\n00:00:04.500 --> 00:00:06.300\n<v Alex Song>Replay</v><v Host>Thanks</v>"),
                         ("txt","Host: Hi\nAlex Song Jr: hi\n[01:06] Alex Song: Replay\nUnknown text"),
                         ("srt","1\n00:00:04,500 --> 00:00:06,300\nAlex Song: Replay\nHost: More?"),
                         ("json",json.dumps({"segments":[{"speaker":"Alex Song","body":"Replay"},{"speaker":"Host","body":"Hi"}]}))]:
            with self.subTest(ext=ext), tempfile.TemporaryDirectory() as root:
                f=Path(root)/("episode."+ext)
                f.write_text(body,encoding="utf-8")
                rows=c.read_transcript(str(f),"Alex Song",source)
                self.assertEqual([(r["author"],r["text"],r["url"]) for r in rows],[("Alex Song","Replay",source)])
                self.assertEqual(c.read_transcript(str(f),"Alex",source),[])
                with self.assertRaises(ValueError): c.read_transcript(str(f),"Alex Song","http://example.org/")
        self.request.assert_not_called()

    def test_apollo_enrichment(self):
        person={"name":"Alex Song","title":"Founder","organization":{"primary_domain":"studio.example"},"email":"hidden@example.org"}
        self.respond({"person":dict(person,match_confidence="high")},{"person":dict(person,match_confidence="low")},{"person":person,"match_confidence":"high"},{"person":person,"match_confidence":"high"})
        self.assertEqual(c.apollo_match("Alex Song","studio.example"),dict(name="Alex Song",title="Founder",domain="studio.example"))
        request=self.request.call_args.args[0]
        self.assertEqual(request.get_method(),"POST")
        self.assertEqual(request.get_header("X-api-key"),"test-apollo")
        self.assertNotIn("test-apollo",request.full_url)
        self.assertEqual(parse_qs(urlsplit(request.full_url).query)["reveal_phone_number"],["false"])
        for name,domain in [("Alex Song","studio.example"),("Alex Song","other.example"),("Alex Kim","studio.example")]:
            with self.assertRaises(ValueError): c.apollo_match(name,domain)

    def test_clay_immutable_id_and_header(self):
        self.respond({"success":True},{"success":False})
        self.assertEqual(c.clay_push(self.payload)["status"],"webhook_acknowledged")
        req=self.request.call_args.args[0]
        self.assertEqual(json.loads(req.data),self.payload)
        self.assertEqual(req.get_header("X-clay-webhook-auth"),"test-clay")
        self.assertEqual(req.get_header("X-clay-webhook-idempotency-key"),"demo-001")
        with self.assertRaises(ValueError): c.clay_push(self.payload)

    def test_fail_closed(self):
        for updates in [dict(status="send"),dict(email="no@example.org"),dict(source_urls=[]),
                        dict(source_urls=["https://example.org/?key=x"]),dict(draft_id="x\nheader")]:
            with self.assertRaises(ValueError): c.clay_push(dict(self.payload,**updates))
        with patch.dict(os.environ,{"CLAY_WEBHOOK_URL":"https://api.clay.com.example.org/v3/sources/webhook/abcde"}):
            with self.assertRaises(ValueError): c.clay_push(self.payload)
        self.request.assert_not_called()
        self.request.side_effect=OSError("sensitive response")
        with self.assertRaises(ValueError) as err: c.clay_push(self.payload)
        self.assertNotIn("sensitive response",str(err.exception))
        self.assertIsNone(c._Direct().redirect_request(None,None,None))

if __name__=="__main__":
    unittest.main()
