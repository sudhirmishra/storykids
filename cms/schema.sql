PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS stories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    default_lang TEXT NOT NULL DEFAULT 'en',
    age_group TEXT NOT NULL DEFAULT '4-7',
    art_style_bible TEXT NOT NULL DEFAULT '',
    cover_scene_number INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'published', 'archived')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS story_translations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE,
    lang TEXT NOT NULL,
    title TEXT NOT NULL,
    subtitle TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT '',
    moral TEXT NOT NULL DEFAULT '',
    narrator_voice TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL,
    UNIQUE(story_id, lang)
);

CREATE TABLE IF NOT EXISTS story_scripts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE,
    lang TEXT NOT NULL DEFAULT 'en',
    version INTEGER NOT NULL,
    raw_text TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    UNIQUE(story_id, lang, version)
);

CREATE TABLE IF NOT EXISTS characters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT '',
    visual_description TEXT NOT NULL,
    voice_style TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(story_id, name)
);

CREATE TABLE IF NOT EXISTS scenes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE,
    scene_number INTEGER NOT NULL,
    title TEXT NOT NULL,
    narrative_beat TEXT NOT NULL DEFAULT '',
    setting TEXT NOT NULL DEFAULT '',
    mood TEXT NOT NULL DEFAULT '',
    camera_shot TEXT NOT NULL DEFAULT '',
    characters_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(story_id, scene_number)
);

CREATE TABLE IF NOT EXISTS scene_scripts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scene_id INTEGER NOT NULL REFERENCES scenes(id) ON DELETE CASCADE,
    lang TEXT NOT NULL,
    version INTEGER NOT NULL,
    script_type TEXT NOT NULL DEFAULT 'voiceover' CHECK (script_type IN ('voiceover', 'dialogue', 'mixed')),
    narration_text TEXT NOT NULL,
    audio_script TEXT NOT NULL,
    delivery_notes TEXT NOT NULL DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    UNIQUE(scene_id, lang, version)
);

CREATE TABLE IF NOT EXISTS image_prompts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scene_id INTEGER NOT NULL REFERENCES scenes(id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    prompt_text TEXT NOT NULL,
    negative_prompt TEXT NOT NULL DEFAULT 'text, words, letters, speech bubbles, captions, typography, watermark, signature, logo',
    aspect_ratio TEXT NOT NULL DEFAULT '4:3',
    style_tags TEXT NOT NULL DEFAULT '',
    source_script_id INTEGER REFERENCES scene_scripts(id) ON DELETE SET NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    UNIQUE(scene_id, version)
);

CREATE TABLE IF NOT EXISTS scene_images (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scene_id INTEGER NOT NULL REFERENCES scenes(id) ON DELETE CASCADE,
    prompt_id INTEGER REFERENCES image_prompts(id) ON DELETE SET NULL,
    version INTEGER NOT NULL,
    file_path TEXT NOT NULL,
    provider TEXT NOT NULL DEFAULT 'nano-banana',
    model TEXT NOT NULL DEFAULT 'nano-banana',
    width INTEGER NOT NULL DEFAULT 0,
    height INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    UNIQUE(scene_id, version)
);

CREATE TABLE IF NOT EXISTS audio_tracks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scene_id INTEGER NOT NULL REFERENCES scenes(id) ON DELETE CASCADE,
    lang TEXT NOT NULL,
    script_id INTEGER REFERENCES scene_scripts(id) ON DELETE SET NULL,
    version INTEGER NOT NULL,
    voice TEXT NOT NULL,
    rate TEXT NOT NULL DEFAULT '-5%',
    pitch TEXT NOT NULL DEFAULT '+0Hz',
    file_path TEXT NOT NULL,
    duration_ms INTEGER NOT NULL DEFAULT 0,
    word_timings_json TEXT NOT NULL DEFAULT '[]',
    provider TEXT NOT NULL DEFAULT 'edge-tts',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    UNIQUE(scene_id, lang, version)
);

CREATE INDEX IF NOT EXISTS idx_scenes_story ON scenes(story_id, scene_number);
CREATE INDEX IF NOT EXISTS idx_scene_scripts_active ON scene_scripts(scene_id, lang, is_active);
CREATE INDEX IF NOT EXISTS idx_image_prompts_active ON image_prompts(scene_id, is_active);
CREATE INDEX IF NOT EXISTS idx_scene_images_active ON scene_images(scene_id, is_active);
CREATE INDEX IF NOT EXISTS idx_audio_tracks_active ON audio_tracks(scene_id, lang, is_active);
