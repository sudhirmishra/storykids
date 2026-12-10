"""SQLite-backed StoryKids CMS with per-entity versioning, staleness tracking, and JSON sync."""

from __future__ import annotations

import json
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = ROOT_DIR / "cms" / "storykids.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
CONTENT_DIR = ROOT_DIR / "content" / "stories"

DEFAULT_VOICES: dict[str, str] = {
    "en": "en-US-AnaNeural",
    "hi": "hi-IN-SwaraNeural",
    "es": "es-MX-DaliaNeural",
    "fr": "fr-FR-DeniseNeural",
    "de": "de-DE-KatjaNeural",
}

LANGUAGE_META: dict[str, dict[str, str]] = {
    "en": {"code": "en", "label": "English", "native": "English", "short": "EN"},
    "hi": {"code": "hi", "label": "Hindi", "native": "हिन्दी", "short": "हिं"},
    "es": {"code": "es", "label": "Spanish", "native": "Español", "short": "ES"},
    "fr": {"code": "fr", "label": "French", "native": "Français", "short": "FR"},
    "de": {"code": "de", "label": "German", "native": "Deutsch", "short": "DE"},
}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class StoryCMS:
    """Core CMS controller for stories, scripts, scenes, prompts, images, and audio."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH, content_dir: Path | str = CONTENT_DIR):
        self.db_path = Path(db_path)
        self.content_dir = Path(content_dir)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.content_dir.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def init_db(self) -> None:
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        with self.connect() as conn:
            conn.executescript(schema)

    def story_dir(self, slug: str) -> Path:
        path = self.content_dir / slug
        path.mkdir(parents=True, exist_ok=True)
        return path

    # ------------------------------------------------------------------
    # Stories & Translations
    # ------------------------------------------------------------------

    def upsert_story(
        self,
        slug: str,
        *,
        default_lang: str = "en",
        age_group: str = "4-7",
        art_style_bible: str = "",
        cover_scene_number: int = 1,
        status: str = "draft",
    ) -> dict[str, Any]:
        now = utc_now()
        with self.connect() as conn:
            existing = conn.execute("SELECT id FROM stories WHERE slug = ?", (slug,)).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE stories
                    SET default_lang = ?, age_group = ?, art_style_bible = ?,
                        cover_scene_number = ?, status = ?, updated_at = ?
                    WHERE slug = ?
                    """,
                    (default_lang, age_group, art_style_bible, cover_scene_number, status, now, slug),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO stories (slug, default_lang, age_group, art_style_bible, cover_scene_number, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (slug, default_lang, age_group, art_style_bible, cover_scene_number, status, now, now),
                )
        return self.get_story(slug)

    def set_story_status(self, slug: str, status: str) -> dict[str, Any]:
        now = utc_now()
        with self.connect() as conn:
            res = conn.execute(
                "UPDATE stories SET status = ?, updated_at = ? WHERE slug = ?",
                (status, now, slug),
            )
            if res.rowcount == 0:
                raise ValueError(f"Story not found: {slug}")
        self.sync_story_files(slug)
        return self.get_story(slug)

    def upsert_story_translation(
        self,
        slug: str,
        lang: str,
        *,
        title: str,
        subtitle: str = "",
        summary: str = "",
        moral: str = "",
        narrator_voice: str = "",
    ) -> dict[str, Any]:
        story = self.get_story(slug)
        voice = narrator_voice or DEFAULT_VOICES.get(lang, "")
        now = utc_now()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO story_translations (story_id, lang, title, subtitle, summary, moral, narrator_voice, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(story_id, lang) DO UPDATE SET
                    title = excluded.title,
                    subtitle = excluded.subtitle,
                    summary = excluded.summary,
                    moral = excluded.moral,
                    narrator_voice = excluded.narrator_voice,
                    updated_at = excluded.updated_at
                """,
                (story["id"], lang, title, subtitle, summary, moral, voice, now),
            )
            row = conn.execute(
                "SELECT * FROM story_translations WHERE story_id = ? AND lang = ?",
                (story["id"], lang),
            ).fetchone()
        return dict(row)

    def save_master_script(
        self, slug: str, lang: str, raw_text: str, notes: str = ""
    ) -> dict[str, Any]:
        story = self.get_story(slug)
        now = utc_now()
        with self.connect() as conn:
            max_v = conn.execute(
                "SELECT COALESCE(MAX(version), 0) FROM story_scripts WHERE story_id = ? AND lang = ?",
                (story["id"], lang),
            ).fetchone()[0]
            version = max_v + 1
            conn.execute(
                "UPDATE story_scripts SET is_active = 0 WHERE story_id = ? AND lang = ?",
                (story["id"], lang),
            )
            cur = conn.execute(
                """
                INSERT INTO story_scripts (story_id, lang, version, raw_text, notes, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, 1, ?)
                """,
                (story["id"], lang, version, raw_text, notes, now),
            )
            row = conn.execute("SELECT * FROM story_scripts WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)

    def upsert_character(
        self,
        slug: str,
        name: str,
        *,
        role: str = "",
        visual_description: str,
        voice_style: str = "",
    ) -> dict[str, Any]:
        story = self.get_story(slug)
        now = utc_now()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO characters (story_id, name, role, visual_description, voice_style, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(story_id, name) DO UPDATE SET
                    role = excluded.role,
                    visual_description = excluded.visual_description,
                    voice_style = excluded.voice_style,
                    updated_at = excluded.updated_at
                """,
                (story["id"], name, role, visual_description, voice_style, now, now),
            )
            row = conn.execute(
                "SELECT * FROM characters WHERE story_id = ? AND name = ?",
                (story["id"], name),
            ).fetchone()
        return dict(row)

    def list_stories(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM stories ORDER BY created_at DESC, id DESC").fetchall()
            result = []
            for r in rows:
                story = dict(r)
                trans = conn.execute(
                    "SELECT * FROM story_translations WHERE story_id = ? ORDER BY lang",
                    (story["id"],),
                ).fetchall()
                story["translations"] = {t["lang"]: dict(t) for t in trans}
                scene_count = conn.execute(
                    "SELECT COUNT(*) FROM scenes WHERE story_id = ?", (story["id"],)
                ).fetchone()[0]
                story["scene_count"] = scene_count
                result.append(story)
            return result

    def get_story(self, slug: str) -> dict[str, Any]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM stories WHERE slug = ?", (slug,)).fetchone()
            if not row:
                raise ValueError(f"Story not found: {slug}")
            story = dict(row)
            trans = conn.execute(
                "SELECT * FROM story_translations WHERE story_id = ? ORDER BY lang",
                (story["id"],),
            ).fetchall()
            story["translations"] = {t["lang"]: dict(t) for t in trans}
            chars = conn.execute(
                "SELECT * FROM characters WHERE story_id = ? ORDER BY id",
                (story["id"],),
            ).fetchall()
            story["characters"] = [dict(c) for c in chars]
            master_scripts = conn.execute(
                "SELECT * FROM story_scripts WHERE story_id = ? AND is_active = 1 ORDER BY lang",
                (story["id"],),
            ).fetchall()
            story["master_scripts"] = {m["lang"]: dict(m) for m in master_scripts}
            return story

    # ------------------------------------------------------------------
    # Scenes
    # ------------------------------------------------------------------

    def upsert_scene(
        self,
        slug: str,
        scene_number: int,
        *,
        title: str,
        narrative_beat: str = "",
        setting: str = "",
        mood: str = "",
        camera_shot: str = "",
        characters: list[str] | None = None,
    ) -> dict[str, Any]:
        story = self.get_story(slug)
        now = utc_now()
        chars_json = json.dumps(characters or [], ensure_ascii=False)
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO scenes (story_id, scene_number, title, narrative_beat, setting, mood, camera_shot, characters_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(story_id, scene_number) DO UPDATE SET
                    title = excluded.title,
                    narrative_beat = excluded.narrative_beat,
                    setting = excluded.setting,
                    mood = excluded.mood,
                    camera_shot = excluded.camera_shot,
                    characters_json = excluded.characters_json,
                    updated_at = excluded.updated_at
                """,
                (story["id"], scene_number, title, narrative_beat, setting, mood, camera_shot, chars_json, now, now),
            )
            row = conn.execute(
                "SELECT * FROM scenes WHERE story_id = ? AND scene_number = ?",
                (story["id"], scene_number),
            ).fetchone()
        return self._hydrate_scene_row(row)

    def _hydrate_scene_row(self, row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        d["characters"] = json.loads(d.pop("characters_json", "[]") or "[]")
        return d

    def get_scene(self, slug: str, scene_number: int) -> dict[str, Any]:
        story = self.get_story(slug)
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM scenes WHERE story_id = ? AND scene_number = ?",
                (story["id"], scene_number),
            ).fetchone()
            if not row:
                raise ValueError(f"Scene {scene_number} not found in story '{slug}'")
            return self._hydrate_scene_row(row)

    def list_scenes(self, slug: str) -> list[dict[str, Any]]:
        story = self.get_story(slug)
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM scenes WHERE story_id = ? ORDER BY scene_number",
                (story["id"],),
            ).fetchall()
            return [self._hydrate_scene_row(r) for r in rows]

    # ------------------------------------------------------------------
    # Versioned Scene Scripts (per scene + language)
    # ------------------------------------------------------------------

    def save_scene_script(
        self,
        slug: str,
        scene_number: int,
        lang: str,
        narration_text: str,
        *,
        audio_script: str | None = None,
        script_type: str = "voiceover",
        delivery_notes: str = "",
    ) -> dict[str, Any]:
        scene = self.get_scene(slug, scene_number)
        now = utc_now()
        spoken = audio_script if audio_script is not None else narration_text
        with self.connect() as conn:
            max_v = conn.execute(
                "SELECT COALESCE(MAX(version), 0) FROM scene_scripts WHERE scene_id = ? AND lang = ?",
                (scene["id"], lang),
            ).fetchone()[0]
            version = max_v + 1
            conn.execute(
                "UPDATE scene_scripts SET is_active = 0 WHERE scene_id = ? AND lang = ?",
                (scene["id"], lang),
            )
            cur = conn.execute(
                """
                INSERT INTO scene_scripts (scene_id, lang, version, script_type, narration_text, audio_script, delivery_notes, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (scene["id"], lang, version, script_type, narration_text.strip(), spoken.strip(), delivery_notes, now),
            )
            row = conn.execute("SELECT * FROM scene_scripts WHERE id = ?", (cur.lastrowid,)).fetchone()
        self.sync_story_files(slug)
        return dict(row)

    def get_active_scene_scripts(self, scene_id: int) -> dict[str, dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM scene_scripts WHERE scene_id = ? AND is_active = 1 ORDER BY lang",
                (scene_id,),
            ).fetchall()
            return {r["lang"]: dict(r) for r in rows}

    def list_scene_script_versions(self, slug: str, scene_number: int, lang: str) -> list[dict[str, Any]]:
        scene = self.get_scene(slug, scene_number)
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM scene_scripts WHERE scene_id = ? AND lang = ? ORDER BY version DESC",
                (scene["id"], lang),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Versioned Image Prompts (per scene)
    # ------------------------------------------------------------------

    def save_image_prompt(
        self,
        slug: str,
        scene_number: int,
        prompt_text: str,
        *,
        negative_prompt: str = "text, words, letters, speech bubbles, captions, typography, watermark, signature, logo, frame border",
        aspect_ratio: str = "4:3",
        style_tags: str = "",
    ) -> dict[str, Any]:
        story = self.get_story(slug)
        scene = self.get_scene(slug, scene_number)
        active_scripts = self.get_active_scene_scripts(scene["id"])
        default_script = active_scripts.get(story["default_lang"])
        source_script_id = default_script["id"] if default_script else None
        now = utc_now()

        with self.connect() as conn:
            max_v = conn.execute(
                "SELECT COALESCE(MAX(version), 0) FROM image_prompts WHERE scene_id = ?",
                (scene["id"],),
            ).fetchone()[0]
            version = max_v + 1
            conn.execute(
                "UPDATE image_prompts SET is_active = 0 WHERE scene_id = ?",
                (scene["id"],),
            )
            cur = conn.execute(
                """
                INSERT INTO image_prompts (scene_id, version, prompt_text, negative_prompt, aspect_ratio, style_tags, source_script_id, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (scene["id"], version, prompt_text.strip(), negative_prompt.strip(), aspect_ratio, style_tags, source_script_id, now),
            )
            row = conn.execute("SELECT * FROM image_prompts WHERE id = ?", (cur.lastrowid,)).fetchone()
        self.sync_story_files(slug)
        return dict(row)

    def get_active_image_prompt(self, scene_id: int) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM image_prompts WHERE scene_id = ? AND is_active = 1",
                (scene_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_image_prompt_versions(self, slug: str, scene_number: int) -> list[dict[str, Any]]:
        scene = self.get_scene(slug, scene_number)
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM image_prompts WHERE scene_id = ? ORDER BY version DESC",
                (scene["id"],),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Versioned Scene Images (per scene)
    # ------------------------------------------------------------------

    def attach_scene_image(
        self,
        slug: str,
        scene_number: int,
        source_file: Path | str,
        *,
        provider: str = "nano-banana",
        model: str = "nano-banana",
        prompt_id: int | None = None,
    ) -> dict[str, Any]:
        scene = self.get_scene(slug, scene_number)
        src = Path(source_file).resolve()
        if not src.exists():
            raise FileNotFoundError(f"Image file not found: {src}")

        active_prompt = self.get_active_image_prompt(scene["id"])
        linked_prompt_id = prompt_id if prompt_id is not None else (active_prompt["id"] if active_prompt else None)
        now = utc_now()

        with self.connect() as conn:
            max_v = conn.execute(
                "SELECT COALESCE(MAX(version), 0) FROM scene_images WHERE scene_id = ?",
                (scene["id"],),
            ).fetchone()[0]
            version = max_v + 1

        images_dir = self.story_dir(slug) / "assets" / "images"
        images_dir.mkdir(parents=True, exist_ok=True)
        ext = src.suffix.lower() or ".png"
        if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
            ext = ".png"
        dest_name = f"scene_{scene_number:02d}_v{version}{ext}"
        dest = images_dir / dest_name
        if src != dest.resolve():
            shutil.copy2(src, dest)

        width, height = 0, 0
        try:
            with Image.open(dest) as img:
                width, height = img.size
        except Exception:
            pass

        rel_path = dest.relative_to(self.story_dir(slug)).as_posix()
        with self.connect() as conn:
            conn.execute("UPDATE scene_images SET is_active = 0 WHERE scene_id = ?", (scene["id"],))
            cur = conn.execute(
                """
                INSERT INTO scene_images (scene_id, prompt_id, version, file_path, provider, model, width, height, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (scene["id"], linked_prompt_id, version, rel_path, provider, model, width, height, now),
            )
            row = conn.execute("SELECT * FROM scene_images WHERE id = ?", (cur.lastrowid,)).fetchone()
        self.sync_story_files(slug)
        return dict(row)

    def get_active_scene_image(self, scene_id: int) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM scene_images WHERE scene_id = ? AND is_active = 1",
                (scene_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_scene_image_versions(self, slug: str, scene_number: int) -> list[dict[str, Any]]:
        scene = self.get_scene(slug, scene_number)
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM scene_images WHERE scene_id = ? ORDER BY version DESC",
                (scene["id"],),
            ).fetchall()
            return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Versioned Audio Tracks + Word Timings (per scene + language)
    # ------------------------------------------------------------------

    def save_audio_track(
        self,
        slug: str,
        scene_number: int,
        lang: str,
        *,
        script_id: int | None,
        voice: str,
        rate: str,
        pitch: str,
        audio_bytes: bytes,
        duration_ms: int,
        word_timings: list[dict[str, Any]],
        provider: str = "edge-tts",
        ext: str = ".mp3",
    ) -> dict[str, Any]:
        scene = self.get_scene(slug, scene_number)
        now = utc_now()
        with self.connect() as conn:
            max_v = conn.execute(
                "SELECT COALESCE(MAX(version), 0) FROM audio_tracks WHERE scene_id = ? AND lang = ?",
                (scene["id"], lang),
            ).fetchone()[0]
            version = max_v + 1

        audio_dir = self.story_dir(slug) / "assets" / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        dest_name = f"scene_{scene_number:02d}_{lang}_v{version}{ext}"
        dest = audio_dir / dest_name
        dest.write_bytes(audio_bytes)

        timings_path = audio_dir / f"scene_{scene_number:02d}_{lang}_v{version}.timings.json"
        timings_path.write_text(json.dumps(word_timings, ensure_ascii=False, indent=2), encoding="utf-8")

        rel_path = dest.relative_to(self.story_dir(slug)).as_posix()
        with self.connect() as conn:
            conn.execute(
                "UPDATE audio_tracks SET is_active = 0 WHERE scene_id = ? AND lang = ?",
                (scene["id"], lang),
            )
            cur = conn.execute(
                """
                INSERT INTO audio_tracks (scene_id, lang, script_id, version, voice, rate, pitch, file_path, duration_ms, word_timings_json, provider, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    scene["id"],
                    lang,
                    script_id,
                    version,
                    voice,
                    rate,
                    pitch,
                    rel_path,
                    duration_ms,
                    json.dumps(word_timings, ensure_ascii=False),
                    provider,
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM audio_tracks WHERE id = ?", (cur.lastrowid,)).fetchone()
        self.sync_story_files(slug)
        d = dict(row)
        d["word_timings"] = json.loads(d.pop("word_timings_json", "[]") or "[]")
        return d

    def get_active_audio_tracks(self, scene_id: int) -> dict[str, dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audio_tracks WHERE scene_id = ? AND is_active = 1 ORDER BY lang",
                (scene_id,),
            ).fetchall()
            out: dict[str, dict[str, Any]] = {}
            for r in rows:
                d = dict(r)
                d["word_timings"] = json.loads(d.pop("word_timings_json", "[]") or "[]")
                out[d["lang"]] = d
            return out

    # ------------------------------------------------------------------
    # Rollback Any Versioned Entity
    # ------------------------------------------------------------------

    def rollback(
        self,
        slug: str,
        entity: str,
        scene_number: int,
        version: int,
        lang: str | None = None,
    ) -> dict[str, Any]:
        scene = self.get_scene(slug, scene_number)
        table_map = {
            "script": ("scene_scripts", True),
            "prompt": ("image_prompts", False),
            "image": ("scene_images", False),
            "audio": ("audio_tracks", True),
        }
        if entity not in table_map:
            raise ValueError(f"Unknown entity '{entity}'. Must be one of: {', '.join(table_map)}")
        table, needs_lang = table_map[entity]
        if needs_lang and not lang:
            raise ValueError(f"--lang is required when rolling back '{entity}'")

        with self.connect() as conn:
            if needs_lang:
                target = conn.execute(
                    f"SELECT * FROM {table} WHERE scene_id = ? AND lang = ? AND version = ?",
                    (scene["id"], lang, version),
                ).fetchone()
                if not target:
                    raise ValueError(f"{entity} v{version} ({lang}) not found for scene {scene_number}")
                conn.execute(
                    f"UPDATE {table} SET is_active = 0 WHERE scene_id = ? AND lang = ?",
                    (scene["id"], lang),
                )
            else:
                target = conn.execute(
                    f"SELECT * FROM {table} WHERE scene_id = ? AND version = ?",
                    (scene["id"], version),
                ).fetchone()
                if not target:
                    raise ValueError(f"{entity} v{version} not found for scene {scene_number}")
                conn.execute(f"UPDATE {table} SET is_active = 0 WHERE scene_id = ?", (scene["id"],))
            conn.execute(f"UPDATE {table} SET is_active = 1 WHERE id = ?", (target["id"],))
            row = conn.execute(f"SELECT * FROM {table} WHERE id = ?", (target["id"],)).fetchone()
        self.sync_story_files(slug)
        return dict(row)

    # ------------------------------------------------------------------
    # Full Story Snapshot, Staleness Diagnostics & Bulk Import/Sync
    # ------------------------------------------------------------------

    def get_full_story(self, slug: str) -> dict[str, Any]:
        story = self.get_story(slug)
        scenes = self.list_scenes(slug)
        langs = sorted(story["translations"].keys()) or [story["default_lang"]]

        hydrated_scenes = []
        for scene in scenes:
            scripts = self.get_active_scene_scripts(scene["id"])
            prompt = self.get_active_image_prompt(scene["id"])
            image = self.get_active_scene_image(scene["id"])
            audio = self.get_active_audio_tracks(scene["id"])

            # Compute dependency staleness
            image_status = "missing"
            if image:
                if prompt and image["prompt_id"] != prompt["id"]:
                    image_status = "stale"
                else:
                    image_status = "current"

            prompt_status = "missing"
            default_script = scripts.get(story["default_lang"])
            if prompt:
                if default_script and prompt["source_script_id"] and prompt["source_script_id"] != default_script["id"]:
                    prompt_status = "stale"
                else:
                    prompt_status = "current"

            audio_status: dict[str, str] = {}
            for lang in langs:
                sc = scripts.get(lang)
                au = audio.get(lang)
                if not sc:
                    audio_status[lang] = "no-script"
                elif not au:
                    audio_status[lang] = "missing"
                elif au["script_id"] != sc["id"]:
                    audio_status[lang] = "stale"
                else:
                    audio_status[lang] = "current"

            scene["scripts"] = scripts
            scene["image_prompt"] = prompt
            scene["image"] = image
            scene["audio"] = audio
            scene["readiness"] = {
                "prompt": prompt_status,
                "image": image_status,
                "audio": audio_status,
            }
            hydrated_scenes.append(scene)

        story["languages"] = langs
        story["scenes"] = hydrated_scenes
        return story

    def import_story_bundle(self, bundle: dict[str, Any]) -> dict[str, Any]:
        """Ingest a structured story breakdown JSON into the CMS (idempotent upsert + versioning)."""
        slug = bundle["slug"]
        self.upsert_story(
            slug,
            default_lang=bundle.get("default_lang", "en"),
            age_group=bundle.get("age_group", "4-7"),
            art_style_bible=bundle.get("art_style_bible", ""),
            cover_scene_number=bundle.get("cover_scene_number", 1),
            status=bundle.get("status", "draft"),
        )

        for lang, t in bundle.get("translations", {}).items():
            self.upsert_story_translation(
                slug,
                lang,
                title=t["title"],
                subtitle=t.get("subtitle", ""),
                summary=t.get("summary", ""),
                moral=t.get("moral", ""),
                narrator_voice=t.get("narrator_voice", ""),
            )

        for lang, raw in bundle.get("master_scripts", {}).items():
            text = raw["raw_text"] if isinstance(raw, dict) else str(raw)
            notes = raw.get("notes", "") if isinstance(raw, dict) else ""
            self.save_master_script(slug, lang, text, notes=notes)

        for ch in bundle.get("characters", []):
            self.upsert_character(
                slug,
                ch["name"],
                role=ch.get("role", ""),
                visual_description=ch["visual_description"],
                voice_style=ch.get("voice_style", ""),
            )

        for sc in bundle.get("scenes", []):
            scene_num = int(sc["scene_number"])
            self.upsert_scene(
                slug,
                scene_num,
                title=sc["title"],
                narrative_beat=sc.get("narrative_beat", ""),
                setting=sc.get("setting", ""),
                mood=sc.get("mood", ""),
                camera_shot=sc.get("camera_shot", ""),
                characters=sc.get("characters", []),
            )
            for lang, sc_script in sc.get("scripts", {}).items():
                if isinstance(sc_script, str):
                    self.save_scene_script(slug, scene_num, lang, sc_script)
                else:
                    self.save_scene_script(
                        slug,
                        scene_num,
                        lang,
                        sc_script["narration_text"],
                        audio_script=sc_script.get("audio_script"),
                        script_type=sc_script.get("script_type", "voiceover"),
                        delivery_notes=sc_script.get("delivery_notes", ""),
                    )
            if sc.get("image_prompt"):
                ip = sc["image_prompt"]
                if isinstance(ip, str):
                    self.save_image_prompt(slug, scene_num, ip)
                else:
                    self.save_image_prompt(
                        slug,
                        scene_num,
                        ip["prompt_text"],
                        negative_prompt=ip.get(
                            "negative_prompt",
                            "text, words, letters, speech bubbles, captions, typography, watermark, signature, logo, frame border",
                        ),
                        aspect_ratio=ip.get("aspect_ratio", "4:3"),
                        style_tags=ip.get("style_tags", ""),
                    )

        self.sync_story_files(slug)
        return self.get_full_story(slug)

    def sync_story_files(self, slug: str) -> Path:
        """Write human-readable JSON snapshots under content/stories/<slug>/ for Git visibility."""
        full = self.get_full_story(slug)
        sdir = self.story_dir(slug)
        scenes_dir = sdir / "scenes"
        scenes_dir.mkdir(parents=True, exist_ok=True)

        story_meta = {k: v for k, v in full.items() if k != "scenes"}
        story_meta["scene_count"] = len(full["scenes"])
        (sdir / "story.json").write_text(
            json.dumps(story_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        for sc in full["scenes"]:
            fname = scenes_dir / f"scene_{sc['scene_number']:02d}.json"
            fname.write_text(
                json.dumps(sc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        return sdir
