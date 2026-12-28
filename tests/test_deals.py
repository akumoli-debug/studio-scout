"""Pure offline tests for discovery, contact routing and file permissions."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from studio.deals import WEIGHTS, source, route, rights, sample_manifest, import_listing


DATA = json.loads((Path(__file__).resolve().parents[1] / "data/studios.json").read_text(encoding="utf-8"))
DEMO = {"studio": "Example Studio", "game": "Test Puzzle"}


class StudioProspects(unittest.TestCase):
    def test_existing_leads(self):
        original = deepcopy(DATA)
        ranked = source(DATA)
        self.assertEqual(len(ranked), 13)
        self.assertEqual(DATA, original)
        for r in ranked:
            self.assertTrue(0 <= r["priority_score"] <= 100)
            self.assertTrue(all(0 <= v <= 1 for v in r["features"].values()))
            self.assertEqual(set(r["features"]), set(WEIGHTS))
            self.assertIn(route(r)["status"], ("unverified", "hold"))
            self.assertEqual(rights(r)["status"], "hold")
        self.assertEqual(route(next(r for r in ranked if r["studio"] == "Klei Entertainment"))["status"], "hold")

    def test_aliases_and_publisher(self):
        rows = [
            dict(studio="Example, Ltd.", game="A", publisher="West"),
            dict(studio="EXAMPLE LLC", game="B", publisher="West"),
            dict(studio="Other Studio", game="C", publisher="West Inc."),
            dict(studio="Old Name", game="D", studio_aliases=["Example"]),
        ]
        ranked = source(rows)
        self.assertEqual(len(ranked), 2)
        self.assertTrue(all(r["shared_publisher"] for r in ranked))
        self.assertEqual(max(len(r["matched_titles"]) for r in ranked), 3)

    def test_feature_weights(self):
        w = dict.fromkeys(WEIGHTS, 0)
        with self.assertRaises(ValueError):
            source(DATA, w)
        with self.assertRaises(ValueError):
            source(DATA, {"catalog": float("nan")})
        w["catalog"] = -1
        self.assertEqual(source(DATA, w)[-1]["priority_score"], 0)

    def test_public_store_import(self):
        row = import_listing("<h1>Puzzle</h1> <div>Developer:</div> <a>Example Studio</a><p>Publisher: Press Ltd.</p>",
                             "https://store.steampowered.com/app/123", game="Puzzle",
                             official_url="https://www.example.com/contact",
                             official_text="Press@Example.com <script>business@bad.example</script> licensing@example.com")
        self.assertEqual(row["contact"], "licensing@example.com")
        self.assertEqual(row["studio"], "Example Studio")
        self.assertEqual(row["publisher"], "Press Ltd.")
        self.assertEqual(route(row)["status"], "unverified")
        self.assertEqual(route(dict(row, contact="licensing@example.com.invalid"))["status"], "hold")
        self.assertEqual(route(dict(row, sources=[]))["status"], "hold")
        self.assertEqual(route(dict(row, contact="jobs@example.com"))["status"], "hold")
        row = import_listing("Title: Puzzle\nDeveloper\nExample Studio\nPublisher\nExample Studio",
                             "https://store.epicgames.com/en-US/p/puzzle")
        self.assertEqual(row["publisher"], "Example Studio")
        self.assertEqual(route(row)["status"], "hold")

    def test_unusable_store_input(self):
        for url in ("http://store.epicgames.com", "https://store.epicgames.com.fake.test",
                    "https://other.example@store.epicgames.com/"):
            with self.assertRaises(ValueError):
                import_listing("Developer: Example Studio", url, game="Test")
        with self.assertRaises(ValueError):
            import_listing("Developer:", "https://store.epicgames.com", game="Test")


class PackageReview(unittest.TestCase):
    def test_synthetic_review_has_no_approval_state(self):
        m = sample_manifest()
        outcome = rights(DEMO, m)
        self.assertEqual(outcome["status"], "review")
        self.assertTrue(outcome["simulation"])
        self.assertEqual(outcome["blockers"], [])
        self.assertEqual(rights(dict(DEMO, game="Another Puzzle"), m)["status"], "hold")
        self.assertEqual(rights(DEMO, m, "training")["status"], "hold")
        m["uses"].append("training")
        self.assertEqual(rights(DEMO, m, "training")["status"], "hold")
        for f in m["files"]:
            f["uses"].append("training")
        self.assertEqual(rights(DEMO, m, "training")["status"], "review")
        self.assertEqual(rights(DEMO, m, "client_transfer")["status"], "hold")

    def test_missing_controls_and_inventory(self):
        for key in list(sample_manifest()):
            if key == "simulation":
                continue
            m = sample_manifest()
            del m[key]
            self.assertEqual(rights(DEMO, m)["status"], "hold", key)
        for value in (1, "yes", False, None):
            self.assertEqual(rights(DEMO, dict(sample_manifest(), executed=value))["status"], "hold")
        for patch in (dict(id="fixture-code"), dict(revision="older"), dict(cleared=False), dict(uses=[])):
            m = sample_manifest()
            m["files"][0].update(patch)
            self.assertEqual(rights(DEMO, m)["status"], "hold", patch)
        m = sample_manifest()
        m["files"].pop()
        self.assertEqual(rights(DEMO, m)["status"], "hold")


if __name__ == "__main__":
    unittest.main()
