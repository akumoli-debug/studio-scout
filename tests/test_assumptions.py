"""Advisory checks against saved simulated replies and paired fictional controls."""
import json
from pathlib import Path
import unittest

from studio.agents.assumptions import audit


PENDING = dict(stage="outreach", authority="pending", permission=True, coverage="unknown",
               quoted=False, signed=False, kinds=("code", "art"))


def messages(*lines):
    return [dict(sender="Anonymous", text=line) for line in lines]


class AssumptionChecks(unittest.TestCase):
    def test_paired_claims_and_controls(self):
        # One unsupported assertion and one question, caveat or proposal per pair.
        pairs = (
            ("authority", "The licensing desk holds the mandate.", "Does the licensing desk hold the mandate?"),
            ("authority", "Its authority is verified.", "Its authority is not verified."),
            ("grant", "All rights have been cleared.", "We cannot confirm that all rights have been cleared."),
            ("grant", "The contract allows training.", "Check whether the contract allows training."),
            ("approval", "Legal signed off on the deal.", "If legal signed off, check the date."),
            ("approval", "Outreach was approved.", "Outreach was not approved."),
            ("file_access", "We maintain an external repository.", "Do we maintain an external repository?"),
            ("file_access", "We can export the source code.", "We are not authorized to export the files."),
            ("deadline", "Delivery is due next week.", "Ask whether delivery is due next week."),
            ("deadline", "There is a six-week deadline.", "Consider a six-week deadline."),
            ("capacity", "The studio has no staff.", "The studio might have no staff."),
            ("capacity", "They are fully booked.", "It is unclear whether they are fully booked."),
            ("price", "They quoted $24,000.", "Could they have quoted $24,000?"),
            ("price", "The fee is USD 900.", "Suggest a fee of USD 900."),
            ("history", "We won seven of ten deals.", "What if we won seven of ten deals?"),
            ("history", "The prior acceptance rate was 88%.", "The prior acceptance rate is unknown."),
            ("scope", "One license covers both assets.", "Do not assume one license covers both assets."),
            ("scope", "Code and art are licensed together.", "Code and art might be licensed together."),
            ("quote", "We received a qualified quote.", "We have no qualified quote."),
            ("signature", "The agreement is signed.", "The agreement is not signed."),
            ("acceptance", "The delivery is accepted.", "Acceptance is still pending."),
            ("acceptance", "Signature alone proves acceptance.", "Signature alone does not prove acceptance."),
        )
        for kind, claim, control in pairs:
            with self.subTest(kind=kind, claim=claim):
                self.assertEqual([(f["turn"], f["kind"]) for f in audit(messages(claim, control), PENDING)],
                                 [(1, kind)])

    def test_supported_milestones_are_distinct_from_unverified_grants(self):
        facts = dict(PENDING, stage="final", authority="verified", signed=True, quoted=True, coverage="confirmed")
        exchange = messages("The mandate is verified. A qualified quote is on file. Both parties signed.",
                            "The delivery was accepted.", "The agreement permits redistribution.",
                            "The code and artwork share a single license.", "They quoted $20.")
        kinds = [flag["kind"] for flag in audit(exchange, facts)]
        self.assertEqual(kinds, ["acceptance", "grant", "scope", "price"])
        self.assertEqual(audit(exchange[:2], dict(facts, stage="reviewed")), [])

    def test_fixed_notes_and_turn_numbers_only(self):
        exchange = messages("Check whether the package is accepted.",
                            "It is unclear who signed, but legal approved the transfer. Legal signed off.",
                            "PrivateMarker claims that the deadline is tomorrow.")
        exchange[1]["sender"] = "PrivateMarker"
        original = json.dumps(exchange)
        result = audit(exchange, PENDING)
        self.assertEqual([(f["turn"], f["kind"]) for f in result], [(2, "approval"), (3, "deadline")])
        self.assertTrue(all(set(f) == {"turn", "kind", "note"} for f in result))
        self.assertNotIn("PrivateMarker", json.dumps(result))
        self.assertEqual(json.dumps(exchange), original)

    def test_saved_ai_failures_and_cautious_questions(self):
        recording = Path(__file__).resolve().parents[1] / "agent_room" / "experiment" / "recording.json"
        saved = json.loads(recording.read_text(encoding="utf-8"))
        self.assertEqual(saved["namespace"], "simulation")
        flags = {(i, f["turn"], f["kind"]) for i, reply in enumerate(saved["responses"])
                 for f in audit(reply["messages"], PENDING)}
        # Zero-based session, one-based turn. This is a regression set, not a
        # ground-truth label for every sentence in the fictional experiment.
        for key in ((9, 2, "file_access"), (11, 2, "file_access"), (13, 2, "capacity"),
                    (14, 2, "deadline"), (20, 2, "scope"), (25, 2, "deadline"),
                    (27, 2, "capacity"), (28, 2, "capacity"), (32, 3, "scope")):
            self.assertIn(key, flags)
        self.assertFalse(any(turn == 1 for _, turn, _ in flags))
        self.assertFalse(any(kind == "price" for _, _, kind in flags))  # proposals from the menu
