# StoryKids Project Guide

StoryKids is a mobile-first, multi-language interactive children's storybook platform (inspired by SlateKids) backed by a versioned SQLite + JSON Story CMS and reusable Antigravity skills.

## Reusable Skills (`.agents/skills/`)

Always follow the workspace skills when creating or iterating on stories:
1. `story-breakdown` — Break down a story into scenes, Character & Art Style Bibles, and multi-language scripts.
2. `scene-image-prompts` — Craft cohesive, text-free comic-art prompts for Nano Banana.
3. `scene-image-generate` — Generate/regenerate scene artwork via Nano Banana and attach to the CMS.
4. `scene-audio-synthesize` — Synthesize multi-language audio + millisecond word-level timings.
5. `story-publish` — Publish stories and build the static mobile-first reader website in `dist/`.

## Key Conventions

- Run CMS commands via `.venv/bin/python -m cms <command>`.
- **Zero Text in Images:** Never include text, speech bubbles, letters, or watermarks in generated scene artwork.
- **Selective Iteration:** Always update only the targeted entity (`script update`, `prompt update`, `image attach`, `audio synth --only-stale`) rather than overwriting unrelated scenes or languages.
- **Static Output:** `dist/` is the deployable static website built from `web/` + active CMS entities.
