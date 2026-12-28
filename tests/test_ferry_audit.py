"""Synthetic replay controls only. The verifier never imports a bundle."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from studio import ferry_audit as ferry


class FerryAuditTests(TestCase):
    def test_reproduce_bug_and_reject_fixed_width_on_equal_exports(self):
        public, held = ferry._cases()
        self.assertEqual(set(public), {"original", "reported"})
        self.assertEqual(len(held["narrow"]["rows"][0]), len(held["wide"]["rows"][0]))
        self.assertEqual(held["narrow"]["left"], held["wide"]["left"])
        receipt = ferry.audit()
        self.assertEqual(receipt["namespace"], "simulation")
        self.assertTrue(receipt["synthetic"] and receipt["human_review_required"])
        self.assertEqual(receipt["status"], "verified")
        self.assertEqual(receipt["checks"], 5)
        self.assertEqual(receipt["passes"], dict(pre_fix=1, shift_four=1, fixed_51=3, reference=5))
        run, repeated = receipt["runs"]
        self.assertEqual(run, repeated)
        self.assertEqual(run["pre_fix"]["cases"]["reported"]["gap"], 4)
        self.assertEqual(run["fixed_51"]["cases"]["narrow"]["gap"], 6)
        self.assertEqual(run["fixed_51"]["cases"]["wide"]["gap"], -5)
        for case in run["reference"]["cases"].values():
            self.assertEqual((case["first_contact"], case["gap"]), (60, 0))
        self.assertTrue(receipt["repeatable"] and receipt["control_unchanged"])

    def test_early_contact_and_shifted_return_fail(self):
        original = ferry.crossing.replay

        def early(*args):
            raster = list(original(*args))
            if args[2]["event"] == "SEND_FERRY":
                raster[-2] = raster[-1]
            yield from raster

        with patch.object(ferry.crossing, "replay", early):
            receipt = ferry.audit()
            self.assertEqual(receipt["status"], "failed")
            self.assertEqual(receipt["passes"]["reference"], 0)
            self.assertTrue(receipt["control_unchanged"])
        with patch.dict(ferry.SCENE, waypoint=49):
            receipt = ferry.audit()
            self.assertEqual(receipt["status"], "failed")
            self.assertFalse(receipt["control_unchanged"])
            self.assertEqual(receipt["passes"]["reference"], 5)

    def test_frozen_bundle_isolated_and_tamper_evident(self):
        with TemporaryDirectory() as tmp, patch("socket.socket.connect", side_effect=AssertionError):
            root = Path(tmp) / "bundle"
            saved = ferry.build(root)
            self.assertEqual(saved, ferry.verify(root))
            with self.assertRaises(FileExistsError):
                ferry.build(root)
            self.assertEqual({p.name for p in (root / "solver").iterdir()},
                             {"crossing.py", "TASK.md", "layout.json", "art.json", "trace.json"})
            self.assertEqual(set(json.loads((root / "solver/art.json").read_text())), {"original", "reported"})
            manifest = (root / "reviewer/manifest.json").read_bytes()
            self.assertEqual(sha256(manifest).hexdigest(), saved["manifest_sha256"])
            for name, expected in json.loads(manifest)["files"].items():
                self.assertEqual(sha256((root / name).read_bytes()).hexdigest(), expected)
            for name in ("reviewer/receipt.json", "reviewer/manifest.json", "solver/trace.json", "solver/crossing.py"):
                path = root / name
                content = path.read_bytes()
                path.write_bytes(b'raise AssertionError("never execute")')
                with self.assertRaisesRegex(ValueError, "Mismatch"):
                    ferry.verify(root)
                path.write_bytes(content)
            (root / "solver/answer.txt").write_text("unexpected")
            with self.assertRaisesRegex(ValueError, "Unexpected contents"):
                ferry.verify(root)
