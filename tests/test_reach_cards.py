"""Named research context never creates an active timing signal or a permission."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from studio import eligibility
from studio.licensing.__main__ import desk
from studio.licensing.reach_cards import cards
from studio.licensing.speed_agents import plan


TACTICS = ("signal", "trigger", "verification", "route", "package", "exclude", "check")


class ReachCards(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket.connect", "socket.getaddrinfo", "studio.connectors._http",
                     "studio.connectors.clay_push", "studio.coach.local_model", "subprocess.run"):
            guard = patch(name, side_effect=AssertionError("Offline cards only"))
            guard.start()
            self.addCleanup(guard.stop)
        self.rows = desk()[1]

    def test_all_studios_have_context_but_no_confirmed_event(self):
        before = deepcopy(self.rows)
        report = cards(self.rows)
        self.assertEqual(before, self.rows)
        self.assertEqual(report, json.loads(json.dumps(report)))
        self.assertEqual(len(report), 30)
        active = [card for card in report if not card["hold"]]
        self.assertEqual(len(active), 25)
        self.assertEqual({card["signal"] for card in active}, {"handoff", "migration", "patch", "catalog"})
        for field in ("trigger", "verification", "route"):
            self.assertEqual(len({card[field] for card in active}), 25)
        for row, card in zip(self.rows, report, strict=True):
            self.assertIn(card["source"], row["urls"])
            self.assertTrue(card["source"].startswith("https://"))
            self.assertNotIn("steampowered.com", card["source"])
            for key, value in plan(row).items():
                self.assertEqual(card[key], value)
            self.assertIs(card["timing_verified"], False)
            for key in TACTICS:
                self.assertEqual(bool(card[key]), not card["hold"])

    def test_order_does_not_assign_another_title_or_lift_a_veto(self):
        expected = cards(self.rows)
        self.assertEqual(cards(self.rows[::-1]), expected[::-1])
        for flag in (*eligibility.FLAGS, "consent"):
            for value in (None, "no", 0, flag != "consent"):
                rows = deepcopy(self.rows)
                rows[0][flag] = value
                first = cards(rows)[0]
                self.assertTrue(first["hold"])
                self.assertFalse(any(first[k] for k in TACTICS))
        rows = deepcopy(self.rows)
        rows[-1].update(hold="", rank=1, team="band")
        self.assertEqual(cards(rows)[-1], expected[-1])

    def test_modified_instructions_and_identity_cannot_become_signals(self):
        rows = deepcopy(self.rows)
        rows[0].update(note="irrelevant", question="irrelevant", route="irrelevant")
        self.assertEqual(cards(rows), cards(self.rows))
        for field, value in (("title", rows[1]["title"]), ("domain", rows[1]["domain"]),
                             ("studio", rows[1]["studio"]), ("urls", rows[1]["urls"]),
                             ("namespace", "operator"), ("sending_enabled", True)):
            with self.assertRaises(ValueError):
                cards([dict(rows[0], **{field:value}), *rows[1:]])
        with self.assertRaises(ValueError):
            cards(rows[1:])
