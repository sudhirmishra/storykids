"""Static mobile-first website builder for StoryKids."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from PIL import Image

from cms.db import LANGUAGE_META, ROOT_DIR, StoryCMS
from cms.world import DEFAULT_WORLD_BIBLE, export_world_json

WEB_SRC_DIR = ROOT_DIR / "web"
DEFAULT_DIST_DIR = ROOT_DIR / "dist"


def _optimize_image(src: Path, dest_webp: Path, max_width: int = 1280, quality: int = 86) -> tuple[int, int]:
    """Convert/resize scene artwork to crisp mobile-friendly WebP."""
    dest_webp.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as img:
        img = img.convert("RGB")
        w, h = img.size
        if w > max_width:
            ratio = max_width / float(w)
            img = img.resize((max_width, int(round(h * ratio))), Image.Resampling.LANCZOS)
        img.save(dest_webp, format="WEBP", quality=quality, method=4)
        return img.size


def build_static_site(
    cms: StoryCMS,
    *,
    dist_dir: Path | str = DEFAULT_DIST_DIR,
    include_drafts: bool = False,
) -> dict[str, Any]:
    """Compile CMS stories + web frontend into a standalone static site in `dist/`."""
    out = Path(dist_dir)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    # 1. Copy static web frontend files
    if not WEB_SRC_DIR.exists():
        raise FileNotFoundError(f"Web frontend directory not found: {WEB_SRC_DIR}")
    for item in WEB_SRC_DIR.iterdir():
        dest = out / item.name
        if item.is_dir():
            shutil.copytree(item, dest)
        else:
            shutil.copy2(item, dest)

    data_dir = out / "data"
    stories_data_dir = data_dir / "stories"
    stories_data_dir.mkdir(parents=True, exist_ok=True)

    # 2. Export each eligible story
    all_stories = cms.list_stories()
    catalog_entries: list[dict[str, Any]] = []
    built_count = 0

    for meta in all_stories:
        if meta["status"] != "published" and not include_drafts:
            continue

        slug = meta["slug"]
        full = cms.get_full_story(slug)
        sdir = cms.story_dir(slug)
        asset_out = out / "assets" / slug
        img_out = asset_out / "images"
        aud_out = asset_out / "audio"
        img_out.mkdir(parents=True, exist_ok=True)
        aud_out.mkdir(parents=True, exist_ok=True)

        exported_scenes: list[dict[str, Any]] = []
        cover_image_rel: str | None = None
        cover_prompt_text: str | None = None

        for sc in full["scenes"]:
            num = sc["scene_number"]

            # Export image (WebP optimized + original fallback if WebP fails)
            image_payload: dict[str, Any] | None = None
            if sc.get("image"):
                src_img = sdir / sc["image"]["file_path"]
                if src_img.exists():
                    webp_name = f"scene_{num:02d}_v{sc['image']['version']}.webp"
                    dest_webp = img_out / webp_name
                    w, h = _optimize_image(src_img, dest_webp)
                    rel_url = f"assets/{slug}/images/{webp_name}"
                    image_payload = {
                        "url": rel_url,
                        "width": w,
                        "height": h,
                        "version": sc["image"]["version"],
                        "alt": sc["title"],
                    }
                    if num == full["cover_scene_number"] or cover_image_rel is None:
                        cover_image_rel = rel_url

            # Export active image prompt so scenes without generated artwork can display their prompt
            prompt_payload: dict[str, Any] | None = None
            if sc.get("image_prompt"):
                prompt_payload = {
                    "prompt_text": sc["image_prompt"]["prompt_text"],
                    "aspect_ratio": sc["image_prompt"].get("aspect_ratio") or "4:3",
                    "style_tags": sc["image_prompt"].get("style_tags") or "",
                    "version": sc["image_prompt"]["version"],
                }
                if num == full["cover_scene_number"] or cover_prompt_text is None:
                    cover_prompt_text = sc["image_prompt"]["prompt_text"]

            # Export per-language captions, audio, and word timings
            lang_content: dict[str, Any] = {}
            for lcode in full["languages"]:
                script = sc["scripts"].get(lcode)
                audio = sc["audio"].get(lcode)
                if not script and not audio:
                    continue
                audio_url: str | None = None
                duration_ms = 0
                word_timings: list[dict[str, Any]] = []
                voice = ""
                if audio:
                    src_aud = sdir / audio["file_path"]
                    if src_aud.exists():
                        aud_name = f"scene_{num:02d}_{lcode}_v{audio['version']}{src_aud.suffix}"
                        shutil.copy2(src_aud, aud_out / aud_name)
                        audio_url = f"assets/{slug}/audio/{aud_name}"
                        duration_ms = audio["duration_ms"]
                        word_timings = audio["word_timings"]
                        voice = audio["voice"]

                # Fallback token list if audio hasn't been synthesized yet
                if not word_timings and script:
                    word_timings = [
                        {
                            "index": idx,
                            "display": tok,
                            "spoken": tok.strip(".,!?;:\"'“”‘’।¡¿"),
                            "start_ms": idx * 400,
                            "end_ms": (idx + 1) * 400 - 30,
                        }
                        for idx, tok in enumerate(script["narration_text"].split())
                    ]

                lang_content[lcode] = {
                    "narration_text": script["narration_text"] if script else "",
                    "script_type": script["script_type"] if script else "voiceover",
                    "script_version": script["version"] if script else 0,
                    "audio_url": audio_url,
                    "duration_ms": duration_ms,
                    "voice": voice,
                    "words": word_timings,
                }

            exported_scenes.append(
                {
                    "scene_number": num,
                    "title": sc["title"],
                    "mood": sc["mood"],
                    "setting": sc["setting"],
                    "image": image_payload,
                    "image_prompt": prompt_payload,
                    "content": lang_content,
                }
            )

        # Build language metadata array
        lang_list = [
            LANGUAGE_META.get(lc, {"code": lc, "label": lc.upper(), "native": lc.upper(), "short": lc.upper()})
            for lc in full["languages"]
        ]

        # Pick fun vocabulary highlight words per language for the end-of-story Word Explorer
        featured_words: dict[str, list[dict[str, Any]]] = {}
        for lcode in full["languages"]:
            seen: set[str] = set()
            picks: list[dict[str, Any]] = []
            for sc in exported_scenes:
                lc_data = sc["content"].get(lcode)
                if not lc_data or not lc_data.get("audio_url"):
                    continue
                for w in lc_data["words"]:
                    spoken = (w.get("spoken") or "").strip()
                    key = spoken.lower()
                    if len(spoken) >= 4 and key not in seen:
                        seen.add(key)
                        picks.append(
                            {
                                "word": spoken,
                                "scene_number": sc["scene_number"],
                                "audio_url": lc_data["audio_url"],
                                "start_ms": w["start_ms"],
                                "end_ms": w["end_ms"],
                            }
                        )
                        if len(picks) >= 12:
                            break
                if len(picks) >= 12:
                    break
            featured_words[lcode] = picks

        story_payload = {
            "slug": slug,
            "default_lang": full["default_lang"],
            "age_group": full["age_group"],
            "status": full["status"],
            "languages": lang_list,
            "translations": {
                lc: {
                    "title": t["title"],
                    "subtitle": t["subtitle"],
                    "summary": t["summary"],
                    "moral": t["moral"],
                }
                for lc, t in full["translations"].items()
            },
            "cover_image": cover_image_rel,
            "cover_prompt": cover_prompt_text,
            "scene_count": len(exported_scenes),
            "scenes": exported_scenes,
            "featured_words": featured_words,
        }

        (stories_data_dir / f"{slug}.json").write_text(
            json.dumps(story_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

        catalog_entries.append(
            {
                "slug": slug,
                "default_lang": full["default_lang"],
                "age_group": full["age_group"],
                "status": full["status"],
                "languages": lang_list,
                "translations": story_payload["translations"],
                "cover_image": cover_image_rel,
                "cover_prompt": cover_prompt_text,
                "scene_count": len(exported_scenes),
                "data_url": f"data/stories/{slug}.json",
            }
        )
        built_count += 1

    catalog = {
        "app_name": "StoryKids",
        "tagline": "Tap, listen, and read magical stories in every language",
        "stories": catalog_entries,
    }
    (data_dir / "catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if DEFAULT_WORLD_BIBLE.exists():
        export_world_json(data_dir / "world.json")
    # Disable Jekyll on GitHub Pages so all static assets serve cleanly
    (out / ".nojekyll").write_text("", encoding="utf-8")

    return {"dist_dir": str(out), "stories_built": built_count, "slugs": [s["slug"] for s in catalog_entries]}
