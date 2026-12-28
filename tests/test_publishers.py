"""Publisher comparison with intentionally invented observations only."""
import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import run
from studio import publishers, review


class PublisherLoop(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket.connect", "socket.getaddrinfo", "studio.review.write"):
            guard = patch(name, side_effect=AssertionError("No requests or state writes"))
            guard.start()
            self.addCleanup(guard.stop)
        self.rows = publishers.rehearsal()

    def replay(self, rows):
        return publishers.replay(rows, simulated=True)

    def test_disjoint_confirmation_and_later_reversal(self):
        result = self.replay(self.rows)
        history = result["history"]
        self.assertEqual([r["research"] for r in history],
                         ["balanced", "storefront", "balanced", "balanced"])
        self.assertEqual(history[0]["candidate"], "storefront")
        self.assertAlmostEqual(history[1]["sign_p"], 2 / 256)
        self.assertEqual(history[2]["decision"], "return to balance")
        self.assertEqual(history[3]["unresolved"], 1)
        self.assertEqual(history[:2], self.replay([r for r in self.rows if r["wave"] <= 2])["history"])
        self.assertEqual(result, self.replay(self.rows[::-1]))
        self.assertEqual(result["blockers"][0]["reason"], "price")

    def test_quote_signature_and_acceptance_have_distinct_credit(self):
        first = self.rows[0]
        rows = [first, dict(self.rows[1], reason="build", accepted_day=None),
                dict(first, group="fiction-500", match="demo-500", reason="price",
                     qualified_quote_day=8, signed_day=None, accepted_day=None)]
        result = self.replay(rows)["by_arm"]
        c = result["catalog"]
        self.assertEqual((c["quotes_7d"], c["qualified_quotes"], c["signed"], c["accepted"]),
                         (1, 2, 1, 1))
        s = result["storefront"]
        self.assertEqual((s["signed"], s["accepted"]), (1, 0))

    def test_cannot_skip_stages_or_mix_scopes_or_leak_unreviewed_fields(self):
        for patch_row in ({"accepted_day": None}, {"accepted_day": 15}, {"signed_day": None},
                          {"accepted_day": 61}, {"qualified_quote_day": None}, {"reply_day": True},
                          {"reviewed": 1}, {"offer": "different-scope"}, {"reason": "silence"},
                          {"reason": "art", "reply_day": None}, {"arm": "unknown"},
                          {"age_days": -1}, {"wave": 0}, {"notes": "extra field"}):
            with self.subTest(patch_row=patch_row), self.assertRaises(ValueError):
                self.replay([dict(self.rows[0], **patch_row)])

    def test_replays_conflicts_and_entity_overlap(self):
        first = self.rows[0]
        original = self.replay(self.rows)
        retry = self.replay(self.rows + [first])
        self.assertEqual(retry, dict(original, duplicates=1))
        for changes in ({"wave": 9}, {"match": "demo-999"}, {"group": "fiction-900"},
                        {"group": "fiction-900", "wave": 3}, {"arm": "storefront"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.replay(self.rows + [dict(first, **changes)])
        with self.assertRaises(ValueError):
            self.replay(self.rows[1:])

    def test_silence_opt_out_and_delayed_data_are_not_losses(self):
        unknown = next(row for row in self.rows if row["reason"] == "silence")
        for reason in publishers.UNKNOWN:
            group = [dict(unknown, reason=reason), dict(self.rows[1], match=unknown["match"])]
            stats = self.replay(group)["history"][0]
            self.assertEqual((stats["unresolved"], stats["complete"], stats["leader"]), (1, 0, None))
            self.assertEqual(stats["wins"], {"catalog": 0, "storefront": 0})
        h = self.replay([dict(r, age_days=44) for r in self.rows if r["wave"] == 1])["history"][0]
        self.assertEqual(h["research"], "balanced")
        self.assertEqual(h["complete"], 0)

    def test_unresolved_matches_can_overturn_a_lead(self):
        wave = [r for r in self.rows if r["wave"] == 1]
        for n in range(100, 108):
            item = dict(self.rows[0], group=f"fiction-{n}", match=f"demo-{n}")
            wave.extend([item, dict(item, arm="storefront", group=f"fiction-{n+100}",
                                    accepted_day=None, reason="pending")])
        h = self.replay(wave)["history"][0]
        self.assertGreaterEqual(h["complete"], 10)
        self.assertLess(h["sign_p"], .05)
        self.assertIsNone(h["candidate"])

    def test_weak_confirmation_is_rejected(self):
        rows = [r.copy() for r in self.rows if r["wave"] <= 2]
        for r in rows:
            if r["wave"] == 2 and r["arm"] == "catalog" and int(r["match"][5:]) > 27:
                r.update(accepted_day=36, signed_day=20, reason="accepted")
        h = self.replay(rows)["history"][-1]
        self.assertEqual(h["decision"], "reject weak confirmation")
        self.assertEqual(h["research"], "balanced")

    def test_more_replies_cannot_win_the_format_test(self):
        rows = publishers.rehearsal("format")
        result = publishers.replay(rows, simulated=True, comparison="format")
        a, b = result["by_arm"]["playable"], result["by_arm"]["text"]
        self.assertGreater(a["replies"], b["replies"])
        self.assertGreater(a["qualified_quotes"], b["qualified_quotes"])
        self.assertEqual(a["accepted"], b["accepted"])
        self.assertEqual(result["research"], "balanced")
        self.assertIsNone(result["history"][0]["candidate"])
        with self.assertRaises(ValueError):
            self.replay(rows)

    def test_feedback_namespaces_and_empty_input(self):
        with self.assertRaises(ValueError):
            publishers.replay(self.rows)
        for row in self.rows[:2]:
            with self.assertRaises(ValueError):
                review.check_label(row, simulated=False)
        with self.assertRaises(ValueError):
            self.replay([dict(self.rows[0], group="org-1")])
        self.assertEqual(publishers.replay([])["research"], "balanced")

    def test_cli_uses_only_local_aggregates(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "empty.json"
            path.write_text("[]", encoding="utf8")
            for args, mode in [([], "Synthetic rehearsal"), (["--reviewed", str(path)], "Reviewed local")]:
                output = io.StringIO()
                with patch("sys.argv", ["run.py", "publishers", "--json", *args]), contextlib.redirect_stdout(output):
                    run.main()
                result = json.loads(output.getvalue())
                self.assertTrue(result["mode"].startswith(mode))
                self.assertNotIn("fiction-", output.getvalue())
            self.assertEqual(list(Path(folder).iterdir()), [path])
