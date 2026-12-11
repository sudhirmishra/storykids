---
name: story-breakdown
description: >-
  Breaks a children's story into visual comic-art scenes with a Character Consistency Bible,
  Art Style Bible, master script, and age-appropriate multi-language narration/dialogue scripts,
  then imports or updates them in the StoryKids CMS. Use when adding a new kids story or
  rewriting a specific scene's script.
---

# Story Breakdown Skill

Use this skill to transform a children's story idea, classic fable, or raw script into a structured, multi-language StoryKids CMS entry ready for image prompting and audio synthesis.

## Guiding Principles

1. **Picture-Book Pacing (Ages 4–7):** Split the story into **6 to 10 distinct visual beats** (scenes). Each scene must correspond to ONE clear, drawable visual moment.
2. **Short, Read-Aloud Friendly Scripts:** Keep each scene's narration/dialogue to **1–3 punchy sentences (12–28 words)** so young readers can follow word-by-word karaoke highlighting and tap individual words comfortably on mobile screens.
3. **Character Consistency Bible & World Canon:** Always consult `content/world-bible.md` first! Reuse canonical real-forest settings, visual descriptions (fur/coat color, size ratio, signature accessories), good-habit traits, and per-language character names (`en`, `hi`, `es`, etc.) for any recurring animal. If introducing a new animal or forest, keep it consistent with the World Bible and update `content/world-bible.md`.
4. **Art Style Bible:** Define a unified comic-art / children's picture-book look (palette, linework, lighting, texture) and explicitly forbid text inside illustrations.
5. **Natural Multi-Language Adaptation:** Adapt (don't stiffly word-for-word translate) each scene script into all requested languages (default: `en`, `hi`, `es`) while keeping sentence structure rhythmic and kid-friendly.

## Workflow A: Break Down a New Story

1. Draft a JSON bundle (e.g., `content/drafts/<slug>.bundle.json`) matching this structure:
   ```json
   {
     "slug": "kebab-case-story-slug",
     "default_lang": "en",
     "age_group": "4-7",
     "status": "draft",
     "cover_scene_number": 1,
     "art_style_bible": "Warm hand-inked comic-art picture-book illustration...",
     "translations": {
       "en": { "title": "...", "subtitle": "...", "summary": "...", "moral": "...", "narrator_voice": "en-US-AnaNeural" },
       "hi": { "title": "...", "subtitle": "...", "summary": "...", "moral": "...", "narrator_voice": "hi-IN-SwaraNeural" },
       "es": { "title": "...", "subtitle": "...", "summary": "...", "moral": "...", "narrator_voice": "es-MX-DaliaNeural" }
     },
     "master_scripts": {
       "en": "Full story script...",
       "hi": "पूरी कहानी...",
       "es": "Historia completa..."
     },
     "characters": [
       { "name": "Leo the Lion", "role": "protagonist", "visual_description": "...", "voice_style": "..." }
     ],
     "scenes": [
       {
         "scene_number": 1,
         "title": "Short Scene Title",
         "narrative_beat": "What happens visually and emotionally in this beat",
         "setting": "Location and time of day",
         "mood": "calm / tense / playful / triumphant",
         "camera_shot": "wide establishing shot / medium two-shot / close-up",
         "characters": ["Leo the Lion"],
         "scripts": {
           "en": { "script_type": "voiceover", "narration_text": "...", "delivery_notes": "..." },
           "hi": { "script_type": "voiceover", "narration_text": "..." },
           "es": { "script_type": "voiceover", "narration_text": "..." }
         }
       }
     ]
   }
   ```
2. Import the bundle into the CMS:
   ```bash
   .venv/bin/python -m cms import content/drafts/<slug>.bundle.json
   ```
3. Verify the imported scenes and readiness table:
   ```bash
   .venv/bin/python -m cms status <slug>
   ```

## Workflow B: Iterate on a Single Scene's Script

When the user asks to rewrite only one scene (e.g., "rewrite scene 1 in English"):

1. Update only that scene + language (this creates a new script version and marks only that scene's audio stale):
   ```bash
   .venv/bin/python -m cms script update <slug> --scene 1 --lang en --text "New kid-friendly scene script here."
   ```
2. Check history or roll back if needed:
   ```bash
   .venv/bin/python -m cms script history <slug> --scene 1 --lang en
   .venv/bin/python -m cms rollback <slug> --entity script --scene 1 --lang en --version 1
   ```
3. Next, run `scene-audio-synthesize` with `--only-stale` (and optionally `scene-image-prompts` if the visual action changed).
