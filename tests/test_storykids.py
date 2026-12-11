"""End-to-end verification tests for StoryKids CMS, selective iteration, word alignment, and static build."""

from __future__ import annotations

import functools
import json
import tempfile
import threading
import unittest
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from cms.builder import DEFAULT_DIST_DIR, build_static_site
from cms.db import StoryCMS
from cms.tts import align_word_timings


class TestStoryKidsCMS(unittest.TestCase):
    def test_selective_iteration_and_rollback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cms = StoryCMS(db_path=tmp_path / "test.db", content_dir=tmp_path / "stories")

            bundle = {
                "slug": "tiny-test",
                "default_lang": "en",
                "status": "published",
                "translations": {
                    "en": {"title": "Tiny Test", "moral": "Kindness wins."},
                    "hi": {"title": "छोटा टेस्ट", "moral": "दया की जीत।"},
                },
                "scenes": [
                    {
                        "scene_number": 1,
                        "title": "Opening",
                        "scripts": {
                            "en": "Hello little mouse!",
                            "hi": "नमस्ते नन्हे चूहे!",
                        },
                        "image_prompt": "A smiling mouse in a sunlit forest, comic art, no text.",
                    },
                    {
                        "scene_number": 2,
                        "title": "Ending",
                        "scripts": {
                            "en": "Goodnight forest friends.",
                            "hi": "शुभरात्रि जंगल के दोस्तों।",
                        },
                        "image_prompt": "A starry forest night, comic art, no text.",
                    },
                ],
            }
            cms.import_story_bundle(bundle)

            # Attach dummy audio & image for scene 1
            full = cms.get_full_story("tiny-test")
            sc1 = full["scenes"][0]
            cms.save_audio_track(
                "tiny-test",
                1,
                "en",
                script_id=sc1["scripts"]["en"]["id"],
                voice="en-US-AnaNeural",
                rate="-6%",
                pitch="+0Hz",
                audio_bytes=b"FAKE_MP3_EN",
                duration_ms=1200,
                word_timings=[{"index": 0, "display": "Hello", "spoken": "Hello", "start_ms": 0, "end_ms": 300}],
            )
            cms.save_audio_track(
                "tiny-test",
                1,
                "hi",
                script_id=sc1["scripts"]["hi"]["id"],
                voice="hi-IN-SwaraNeural",
                rate="-6%",
                pitch="+0Hz",
                audio_bytes=b"FAKE_MP3_HI",
                duration_ms=1200,
                word_timings=[],
            )
            dummy_img = tmp_path / "img.png"
            from PIL import Image

            Image.new("RGB", (64, 48), (240, 200, 120)).save(dummy_img)
            cms.attach_scene_image("tiny-test", 1, dummy_img)

            # Verify everything on scene 1 is current
            s1 = cms.get_full_story("tiny-test")["scenes"][0]
            self.assertEqual(s1["readiness"]["image"], "current")
            self.assertEqual(s1["readiness"]["audio"]["en"], "current")
            self.assertEqual(s1["readiness"]["audio"]["hi"], "current")

            # 1. Rewrite ONLY Scene 1's English script -> ONLY EN audio becomes stale!
            cms.save_scene_script("tiny-test", 1, "en", "Hello brave little mouse!")
            s1_after = cms.get_full_story("tiny-test")["scenes"][0]
            self.assertEqual(s1_after["scripts"]["en"]["version"], 2)
            self.assertEqual(s1_after["readiness"]["audio"]["en"], "stale")
            self.assertEqual(s1_after["readiness"]["audio"]["hi"], "current")
            self.assertEqual(s1_after["readiness"]["image"], "current")

            # 2. Rewrite ONLY Scene 1's image prompt -> ONLY Scene 1 image becomes stale!
            cms.save_image_prompt("tiny-test", 1, "Updated comic art prompt with golden wildflowers, no text.")
            s1_prompt = cms.get_full_story("tiny-test")["scenes"][0]
            self.assertEqual(s1_prompt["image_prompt"]["version"], 2)
            self.assertEqual(s1_prompt["readiness"]["image"], "stale")

            # 3. Roll back both to v1 -> everything returns to current!
            cms.rollback("tiny-test", "script", 1, 1, lang="en")
            cms.rollback("tiny-test", "prompt", 1, 1)
            s1_rolled = cms.get_full_story("tiny-test")["scenes"][0]
            self.assertEqual(s1_rolled["scripts"]["en"]["version"], 1)
            self.assertEqual(s1_rolled["image_prompt"]["version"], 1)
            self.assertEqual(s1_rolled["readiness"]["audio"]["en"], "current")
            self.assertEqual(s1_rolled["readiness"]["image"], "current")

    def test_word_timing_alignment_multilang(self) -> None:
        # English with quotes and hyphenation
        en_bounds = [
            {"text": "Please", "start_ms": 100, "end_ms": 400},
            {"text": "let", "start_ms": 420, "end_ms": 580},
            {"text": "me", "start_ms": 600, "end_ms": 740},
            {"text": "go", "start_ms": 760, "end_ms": 1020},
        ]
        aligned = align_word_timings('"Please let me go!"', en_bounds)
        self.assertEqual([w["display"] for w in aligned], ['"Please', "let", "me", 'go!"'])
        self.assertEqual([w["spoken"] for w in aligned], ["Please", "let", "me", "go"])
        self.assertEqual(aligned[0]["start_ms"], 100)
        self.assertEqual(aligned[-1]["end_ms"], 1020)

        # Hindi with purna viram
        hi_bounds = [
            {"text": "शेर", "start_ms": 100, "end_ms": 450},
            {"text": "जाग", "start_ms": 500, "end_ms": 800},
            {"text": "गया", "start_ms": 850, "end_ms": 1200},
        ]
        hi_aligned = align_word_timings("शेर जाग गया।", hi_bounds)
        self.assertEqual(len(hi_aligned), 3)
        self.assertEqual(hi_aligned[2]["display"], "गया।")
        self.assertEqual(hi_aligned[2]["spoken"], "गया")

    def test_built_static_site_and_http_serving(self) -> None:
        dist = DEFAULT_DIST_DIR
        self.assertTrue((dist / "index.html").exists(), "dist/index.html missing")
        catalog = json.loads((dist / "data" / "catalog.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(catalog["stories"]), 1)

        slug = "the-lion-and-the-mouse"
        story_json = json.loads((dist / "data" / "stories" / f"{slug}.json").read_text(encoding="utf-8"))
        self.assertEqual(story_json["scene_count"], 8)
        self.assertEqual(len(story_json["scenes"]), 8)

        for sc in story_json["scenes"]:
            self.assertIsNotNone(sc["image"], f"Scene {sc['scene_number']} missing image")
            img_path = dist / sc["image"]["url"]
            self.assertTrue(img_path.exists() and img_path.stat().st_size > 10_000)
            for lang in ("en", "hi", "es"):
                lc = sc["content"][lang]
                aud_path = dist / lc["audio_url"]
                self.assertTrue(aud_path.exists() and aud_path.stat().st_size > 5_000)
                self.assertGreater(len(lc["words"]), 5)
                for w in lc["words"]:
                    self.assertGreaterEqual(w["start_ms"], 0)
                    self.assertGreater(w["end_ms"], w["start_ms"])

        # Verify The Tortoise and the Hare (all 8 scene images + prompts + 3 audio langs)
        tth_slug = "the-tortoise-and-the-hare"
        tth_json = json.loads((dist / "data" / "stories" / f"{tth_slug}.json").read_text(encoding="utf-8"))
        self.assertEqual(tth_json["scene_count"], 8)
        self.assertEqual(len(tth_json["scenes"]), 8)
        self.assertIsNotNone(tth_json.get("cover_image"))
        for sc in tth_json["scenes"]:
            self.assertIsNotNone(sc.get("image"), f"Tortoise & Hare Scene {sc['scene_number']} missing image")
            tth_img_path = dist / sc["image"]["url"]
            self.assertTrue(tth_img_path.exists() and tth_img_path.stat().st_size > 10_000)
            self.assertTrue(sc.get("image_prompt") and sc["image_prompt"].get("prompt_text"))
            for lang in ("en", "hi", "es"):
                lc = sc["content"][lang]
                aud_path = dist / lc["audio_url"]
                self.assertTrue(aud_path.exists() and aud_path.stat().st_size > 5_000)
                self.assertGreater(len(lc["words"]), 5)

        # Serve dist/ on an ephemeral local port and verify HTTP 200 responses
        handler = functools.partial(SimpleHTTPRequestHandler, directory=str(dist))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for path in (
                "/index.html",
                "/css/styles.css",
                "/js/app.js",
                "/js/player.js",
                "/data/catalog.json",
                f"/data/stories/{slug}.json",
                f"/data/stories/{tth_slug}.json",
                f"/{story_json['scenes'][0]['image']['url']}",
                f"/{story_json['scenes'][0]['content']['en']['audio_url']}",
                f"/{story_json['scenes'][0]['content']['hi']['audio_url']}",
                f"/{story_json['scenes'][0]['content']['es']['audio_url']}",
                f"/{tth_json['scenes'][0]['image']['url']}",
                f"/{tth_json['scenes'][0]['content']['en']['audio_url']}",
                f"/{tth_json['scenes'][0]['content']['hi']['audio_url']}",
                f"/{tth_json['scenes'][0]['content']['es']['audio_url']}",
            ):
                with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=5) as resp:
                    self.assertEqual(resp.status, 200, f"Expected 200 for {path}")
                    self.assertGreater(len(resp.read()), 0)
        finally:
            server.shutdown()
            server.server_close()

    def test_sync_android_assets(self) -> None:
        import importlib.util

        script_path = Path(__file__).resolve().parent.parent / "scripts" / "sync-android-assets.py"
        spec = importlib.util.spec_from_file_location("sync_android_assets", script_path)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            missing_dist = tmp_path / "missing_dist"
            with self.assertRaises(FileNotFoundError):
                mod.sync_android_assets(missing_dist, tmp_path / "out_assets")

            out_assets = tmp_path / "android_assets"
            summary = mod.sync_android_assets(DEFAULT_DIST_DIR, out_assets)
            self.assertGreaterEqual(summary["stories"], 2)
            self.assertTrue((out_assets / "data" / "catalog.json").is_file())
            self.assertTrue((out_assets / "data" / "stories" / "the-lion-and-the-mouse.json").is_file())
            self.assertGreater(summary["asset_files"], 10)


if __name__ == "__main__":
    unittest.main()
