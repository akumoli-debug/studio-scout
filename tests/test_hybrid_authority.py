"""Hybrid advice must respect evidence dates, reviewer independence and quote boundaries."""
import unittest
from unittest.mock import patch

from studio import cases, clock
from studio.agents import peer_ai
from studio.agents.case_context import case_context

if __package__:
    from . import test_authority as auth, test_peer_ai as ai
else:
    import test_authority as auth, test_peer_ai as ai


class HybridAuthority(unittest.TestCase):
    def setUp(self):
        self.sample = auth.AuthorityReview()
        self.sample.setUp()
        self.addCleanup(self.sample.doCleanups)
        model = patch.object(peer_ai, "generate", side_effect=ai.replies)
        self.generate = model.start()
        self.addCleanup(model.stop)

    def start_case(self, reviewer="reviewer-8"):
        with clock.at(auth.fixture.day(0)):
            record = self.sample.begin()
            cases.attach("org-3", authority=auth.proof(record, reviewer=reviewer))
            self.sample.approve("outreach", 1)

    def review(self):
        return peer_ai.discuss("org-3", challenge_offer=True)["hybrid"]

    def test_authority_expires_before_terms_exist(self):
        self.start_case()
        with clock.at(auth.fixture.day(90)):
            self.assertEqual(self.review()["evidence_status"], "Supported")
        with clock.at(auth.fixture.day(91)):
            self.assertEqual(case_context("org-3")["authority"], "pending")
            self.assertEqual(self.review()["evidence_status"], "Unverified")
            self.assertIn("Licensing authority: pending", self.generate.call_args.args[0][0]["context"])

    def test_outreach_reviewer_cannot_verify_authority(self):
        self.start_case(reviewer="reviewer-1")
        with clock.at(auth.fixture.day(1)):
            self.assertEqual(case_context("org-3")["authority"], "pending")
            self.assertEqual(self.review()["evidence_status"], "Unverified")

    def test_reply_without_quote_still_allows_challenge_and_quote_closes_it(self):
        self.start_case()
        with clock.at(auth.fixture.day(8)):
            self.sample.terms(quoted=False)
            self.assertEqual(case_context("org-3")["stage"], "terms")
            challenge = self.review()
            self.assertEqual(challenge["evidence_status"], "Supported")
            self.assertFalse(challenge["applied"])
            self.sample.terms(quoted=True)
            self.assertEqual(self.review()["status"], "closed to new offers")
            self.sample.approve("terms", 2)
        with clock.at(auth.fixture.day(123)):
            historical = case_context("org-3")
            self.assertEqual(historical["stage"], "awaiting_outcome")
            self.assertEqual(historical["authority"], "verified")
