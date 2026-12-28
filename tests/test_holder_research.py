"""Cited public evidence can select the next question, never grant access."""
from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from studio import checkpoints, suppression
from studio.licensing import holder_research as research


class HolderScreen(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for stub in (patch.object(checkpoints, "ROOT", Path(temp.name)/"cases"),
                     patch("socket.socket.connect", side_effect=AssertionError("Offline only"))):
            stub.start()
            self.addCleanup(stub.stop)

    def test_public_cards_are_cited_inert_and_cover_the_original_frame(self):
        day, records = research.desk()
        originals = {r["id"]: r for r in records}
        cards = json.loads(json.dumps(research.screen(), allow_nan=False))
        self.assertEqual([c["id"] for c in cards], list(range(1, 31)))
        self.assertEqual(Counter(c["method"] for c in cards),
                         {None: 5, "direct": 13, "publisher": 5, "inbound": 3, "partner": 2, "desk": 2})
        for card in cards:
            original = originals[card["id"]]
            for k in ("studio", "title", "hold"):
                self.assertEqual(card[k], original[k])
            self.assertEqual(card["as_of"], day)
            self.assertEqual(card["namespace"], "public_research")
            self.assertEqual(bool(card["hold"]), card["method"] is None)
            self.assertTrue(card["why"] and card["next_step"] and card["urls"])
            self.assertTrue(set(card["urls"]) <= set(original["urls"]))
            self.assertTrue(card["human_review_only"])
            self.assertFalse(any(card[k] for k in ("access_verified", "rights_verified", "approved_for_contact",
                                                   "sending_enabled", "purchase_enabled", "clearance_granted",
                                                   "automatic_activation")))
            self.assertFalse({"recipient_ref","person","contact","email"} & card.keys())
        transfer = cards[9]
        self.assertEqual(transfer["title"], "Prison Architect")
        self.assertIsNone(transfer["method"])
        self.assertIn("transfer", transfer["next_step"])
        self.assertFalse(checkpoints.ROOT.exists())

    def test_missing_or_ambiguous_citations_and_changed_identity_stop_the_screen(self):
        day, rows = research.desk()
        first = rows[0]
        for change in (dict(urls=[]), dict(urls=first["urls"] * 2), dict(title="Changed title")):
            with patch.object(research,"desk",return_value=(day,[dict(first,**change),*rows[1:]])):
                with self.assertRaisesRegex(ValueError,"Recheck"):
                    research.screen()

    def test_current_studio_veto_removes_the_original_method_and_proposed_check(self):
        day, rows = research.desk()
        candidate = next(r for r in rows if not r["hold"])
        suppression.register(dict(domain=candidate["domain"]))
        with patch.object(research,"desk",return_value=(day,rows)):
            result = research.screen()
        self.assertEqual(sum(bool(r["hold"]) for r in result), 6)
        stopped = result[candidate["id"]-1]
        self.assertIsNone(stopped["method"])
        self.assertIn("Stop all approaches",stopped["next_step"])

    def test_hold_removal_needs_a_fresh_review(self):
        day, rows = research.desk()
        transfer = next(r for r in rows if r["title"]=="Prison Architect")
        transfer["hold"] = ""
        with patch.object(research,"desk",return_value=(day,rows)):
            with self.assertRaisesRegex(ValueError, "released hold"):
                research.screen()
