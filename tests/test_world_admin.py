"""Tests for StoryKids World Bible parser, prompt sheets exporter, static admin build, and Studio /admin routes."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from cms.builder import build_static_site
from cms.db import StoryCMS
from cms.world import load_world_data


class TestWorldAdmin(unittest.TestCase):
    def test_load_world_data_complete(self) -> None:
        data = load_world_data()
        stats = data["stats"]
        self.assertEqual(stats["forest_count"], 9)
        self.assertEqual(stats["india_forest_count"], 5)
        self.assertEqual(stats["world_forest_count"], 4)
        self.assertEqual(stats["character_count"], 40)
        self.assertEqual(stats["published_character_count"], 4)
        self.assertTrue(data["master_prompt_formula"])
        self.assertTrue(data["negative_prompt"])
        self.assertGreaterEqual(len(data["good_habits_matrix"]), 15)

        forest_slugs = {f["slug"] for f in data["forests"]}
        for f in data["forests"]:
            self.assertTrue(f["setting_prompt"], f"Missing setting_prompt for {f['name']}")
            self.assertTrue(f["landmark"], f"Missing landmark for {f['name']}")

        seen_ids: set[str] = set()
        for c in data["characters"]:
            self.assertNotIn(c["id"], seen_ids)
            seen_ids.add(c["id"])
            self.assertIn(c["forest_slug"], forest_slugs)
            self.assertEqual(set(c["names"].keys()), {"hi", "en", "es"})
            self.assertTrue(c["good_habits"])
            self.assertTrue(c["signature_accessory"])
            self.assertTrue(c["nano_banana_prompt"])
            self.assertIn(c["forest_name"], c["full_composed_prompt"])
            self.assertIn("Negative Prompt", c["full_composed_prompt"])
            self.assertIn("visual_description", c["bundle_character_json"])

    def test_static_build_includes_admin_and_world_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cms = StoryCMS(db_path=tmp_path / "test.db", content_dir=tmp_path / "stories")
            dist_dir = tmp_path / "dist"
            build_static_site(cms, dist_dir=dist_dir)

            self.assertTrue((dist_dir / "admin.html").is_file())
            self.assertTrue((dist_dir / "css" / "admin.css").is_file())
            self.assertTrue((dist_dir / "js" / "admin.js").is_file())
            self.assertTrue((dist_dir / "assets" / "trees" / "banyan.svg").is_file())

            world_json = dist_dir / "data" / "world.json"
            self.assertTrue(world_json.is_file())
            parsed = json.loads(world_json.read_text(encoding="utf-8"))
            self.assertEqual(parsed["stats"]["character_count"], 40)
            self.assertEqual(parsed["stats"]["forest_count"], 9)


if __name__ == "__main__":
    unittest.main()
