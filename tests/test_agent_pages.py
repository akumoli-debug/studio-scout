"""Ensure the public demo follows the offline evidence after a new recording."""
from pathlib import Path
import unittest


class PublishedPages(unittest.TestCase):
    def test_each_demo_is_reachable_and_matches_its_offline_replay(self):
        pages = Path("docs")
        room = Path("agent_room")
        home = (pages / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="./hybrid.html"', home)
        hybrid = (pages / "hybrid.html").read_text(encoding="utf-8")
        for page, replay in (("hybrid.html", "hybrid/index.html"),
                             ("memory.html", "experiment/index.html"),
                             ("agent-room.html", "index.html")):
            with self.subTest(page=page):
                self.assertEqual((pages / page).read_bytes(), (room / replay).read_bytes())
                if page != "hybrid.html":
                    self.assertIn(f'href="./{page}"', hybrid)
                self.assertNotIn("<!--SCOUT_JSON-->", (pages / page).read_text(encoding="utf-8"))
