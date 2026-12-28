"""Offline regression, attribution, policy and simulated-generation tests."""
import copy
from datetime import timedelta
import io
import json
import os
import unittest
from unittest.mock import patch

from studio import clock
from studio import learning, outreach, sim


def cases():
    # Labels, grading rationales and case IDs are never sent for inference.
    for row in sim.load("challenges.json"):
        case_id = row.pop("id")
        expected = row.pop("expected")
        row.pop("reason")
        yield case_id, expected, row


def reviewed_partner():
    sample = next(row for key, _, row in cases() if key == "pair-replay")
    return dict(sample, sources_permitted=True, contact_reviewed=True,
                reviewed_on=clock.today().isoformat(), partner_opt_in=True)


def reviewed_business():
    row = reviewed_partner()
    for field in ("commits", "github_login", "repo", "partner_opt_in"):
        row.pop(field)
    row["announcements"] = [{
        "id": "announcement-1",
        "url": "https://" + row["domain"] + "/updates/racing",
        "author": row["studio"],
        "text": "Replay tests now track a single boat crossing",
    }]
    return row


class Outbound(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {
            "OPENAI_API_KEY": "offline-placeholder", "OPENAI_MODEL": "mock-model"
        }, clear=True)
        env.start()
        self.addCleanup(env.stop)
        stub = patch.object(outreach, "build_opener")
        self.request = stub.start().return_value.open
        self.addCleanup(stub.stop)
        self.request.side_effect = AssertionError("Unexpected external call")
        self.model = learning.policy()

    def assert_hold(self, result):
        self.assertEqual(result["status"], "hold")
        self.assertTrue(result["reason"])
        self.assertFalse(result["subject"])
        self.assertFalse(result["body"])
        self.assertFalse(result["evidence"])

    def test_regression_set_and_source_attribution(self):
        drafts = {}
        held = []
        for key, expected, row in cases():
            with self.subTest(case=key):
                result = outreach.render(row, self.model)
                self.assertEqual(result["status"], expected)
                if expected == "hold":
                    self.assert_hold(result)
                    held.append(key)
                    continue
                drafts[key] = result
                commit, podcast = result["evidence"]
                self.assertEqual(commit["author"], row["github_login"])
                self.assertEqual(podcast["author"], row["person"])
                self.assertIn(commit["url"], [p["url"] for p in row["commits"]])
                self.assertIn(podcast["url"], [p["url"] for p in row["transcript"]])
                self.assertIn(row["topic"], result["subject"].lower())
                self.assertIn("no training or onward sharing", result["body"])
        self.assertEqual(len(held), 9)
        self.assertEqual(set(drafts), {"pair-replay", "pair-rotation", "pair-jump"})
        rotation = drafts["pair-rotation"]
        self.assertEqual(rotation["evidence"][1]["id"], "pod-2")
        self.assertNotIn("hidden rooms", rotation["body"].lower())
        jump = drafts["pair-jump"]
        self.assertIn("landing", jump["evidence"][0]["text"].lower())
        self.assertNotIn("inventory", jump["body"].lower())
        self.request.assert_not_called()

    def test_two_public_business_sources(self):
        row = reviewed_business()
        result = outreach.render(row, self.model, mode="business")
        self.assertEqual(result["status"], "draft")
        self.assertEqual(result["evidence"], row["announcements"] + row["transcript"])
        self.assertNotIn("commit", result["body"].lower())
        self.assertIn("studio update", result["body"].lower())
        self.assertEqual(result["mode"], "business")
        self.request.assert_not_called()

    def test_partner_opt_in_and_cold_exclusion(self):
        allowed = reviewed_partner()
        self.assertEqual(outreach.render(allowed, self.model, "partner")["status"], "draft")
        for permission in (False, None):
            row = dict(allowed, partner_opt_in=permission)
            if permission is None:
                row.pop("partner_opt_in")
            self.assert_hold(outreach.render(row, self.model, "partner"))
        # Test each field separately on an otherwise valid business record.
        for field in ("repo", "github_login", "commits"):
            with self.subTest(field=field):
                cold = reviewed_business()
                cold[field] = allowed[field]
                self.assert_hold(outreach.render(cold, self.model, "business"))
        self.request.assert_not_called()

    def test_unauthorized_sources_and_dates(self):
        row = reviewed_business()
        today = clock.today()
        for changes in ({"sources_permitted": False}, {"contact_reviewed": False},
                        {"reviewed_on": (today - timedelta(days=91)).isoformat()},
                        {"reviewed_on": (today + timedelta(days=1)).isoformat()},
                        {"reviewed_on": "invalid"}, {"do_not_contact": True}):
            with self.subTest(changes=changes):
                self.assert_hold(outreach.render(dict(row, **changes), self.model, "business"))
        for key, url in (("announcements", "https://unrelated.example/post"),
                         ("announcements", "https://github.com/example/repository"),
                         ("transcript", "https://mismatch.example/show")):
            altered = copy.deepcopy(row)
            altered[key][0]["url"] = url
            self.assert_hold(outreach.render(altered, self.model, "business"))
        self.assert_hold(outreach.render(row, self.model, mode="business", engine="openai"))
        self.request.assert_not_called()

    def test_malformed_evidence_fails_closed(self):
        row = dict(reviewed_business(), external_processing_allowed=True)
        segment = row["transcript"][0]
        for malformed in (None, [None], [dict(segment, author=None)],
                          [dict(segment, text=3)], [dict(segment, id=["bad"])]):
            with self.subTest(malformed=malformed):
                test_row = dict(row, transcript=malformed)
                self.assert_hold(outreach.render(test_row, self.model, "business", "openai"))
        self.request.assert_not_called()

    def mock_response(self, opener, status="completed"):
        payload = {"status": status, "output": [{
            "type": "message", "content": [{
                "type": "output_text", "text": json.dumps({"opening": opener}),
            }],
        }]}
        self.request.side_effect = [io.BytesIO(json.dumps(payload).encode())]

    def test_openai_structured_success(self):
        row = dict(reviewed_business(), external_processing_allowed=True)
        left = row["announcements"][0]["text"]
        right = row["transcript"][0]["text"].rstrip(".")
        opener = f"How does “{left}” relate to “{right}”?"
        self.mock_response(opener)
        result = outreach.render(row, self.model, "business", "openai")
        self.assertEqual(result["status"], "draft")
        self.assertIn(opener, result["body"])
        self.request.assert_called_once()
        request = self.request.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.openai.com/v1/responses")
        body = json.loads(request.data)
        self.assertFalse(body["store"])
        fmt = body["text"]["format"]
        self.assertEqual(fmt["type"], "json_schema")
        self.assertTrue(fmt["strict"])
        self.assertFalse(fmt["schema"]["additionalProperties"])
        self.assertEqual(json.loads(body["input"]), {
            "studio update": left, "podcast": right, "topic": row["topic"],
        })
        self.assertNotIn(row["person"], body["input"])
        self.assertNotIn("offline-placeholder", body["input"])

    def test_openai_invalid_quotes_and_incomplete_replies(self):
        row = dict(reviewed_business(), external_processing_allowed=True)
        left = row["announcements"][0]["text"]
        right = row["transcript"][0]["text"].rstrip(".")
        for text, status in (
            (f"How does “{left}” relate to “unverified claim”?", "completed"),
            (f"How did “{left}” change?", "completed"),
            (f"How does “{left}” relate to “{right}” and “{left}”?", "completed"),
            (f"How does “{right}” relate to “{left}”?", "completed"),
            (None, "completed"),
            (False, "completed"),
            (f"How does “{left}” relate to “{right}”?", "incomplete"),
            (f"All rights are cleared. “{left}” and “{right}”", "completed"),
        ):
            with self.subTest(text=text, status=status):
                self.mock_response(text, status)
                self.assert_hold(outreach.render(row, self.model, "business", "openai"))


class Learning(unittest.TestCase):
    def test_candidates_do_not_modify_incumbent(self):
        model = learning.policy()
        snapshot = copy.deepcopy(model)
        data = sim.batch(sim.cohort(10, "train", 30))
        fitted = learning.fit(model, *data, seed=19)
        self.assertEqual(snapshot, model)
        for key in ("pair", "style", "lead"):
            self.assertTrue(fitted[key])
        self.assertEqual(learning.fit(model, *data, seed=19), fitted)

    def test_gates_and_minimum_gain(self):
        self.assertTrue(sim.gates(learning.policy()))
        self.assertEqual(sim.compare({"pair": 40, "style": 30, "lead": 55},
                                     {"pair": 41, "style": 30.99, "lead": 50}), ["pair"])

    def test_test_set_size_does_not_influence_training(self):
        first = sim.experiment(seed=23, rounds=2, size=12, test_size=40)
        second = sim.experiment(seed=23, rounds=2, size=12, test_size=72)
        self.assertEqual(first["policy"], second["policy"])
        self.assertEqual(first["history"], second["history"])
        self.assertEqual(first["curve"][0], first["before"])
        self.assertEqual(first["curve"][-1], first["after"])
        self.assertEqual(len(first["curve"]), 3)


if __name__ == "__main__":
    unittest.main()
