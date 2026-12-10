---
name: story-publish
description: >-
  Validates story completeness in the StoryKids CMS, publishes the story, compiles the
  mobile-first static reader website into dist/, and verifies all assets and interactive data.
  Use when ready to preview or ship stories on the static site.
---

# Story Publish Skill

Use this skill to verify that a story is complete across visuals, captions, and multi-language audio, publish it in the CMS, and build the self-contained static website in `dist/`.

## Steps

1. **Check CMS Readiness:**
   ```bash
   .venv/bin/python -m cms status <slug>
   ```
   Ensure all scenes have `current` prompts, `current` images, and `current` audio in all target languages.
2. **Mark Story Published:**
   ```bash
   .venv/bin/python -m cms publish <slug>
   ```
3. **Build the Static Website (`dist/`):**
   ```bash
   .venv/bin/python -m cms build
   ```
   This copies the mobile-first web app from `web/`, converts scene artwork to crisp mobile-friendly WebP, copies active audio tracks, and emits `dist/data/catalog.json` + `dist/data/stories/<slug>.json`.
4. **Validate Output:**
   Confirm `dist/index.html`, `dist/data/catalog.json`, `dist/data/stories/<slug>.json`, and every referenced image/audio file exist.
5. **Preview Locally:**
   - Static Reader only: `.venv/bin/python -m cms serve --port 8080`
   - CMS Studio + Preview: `.venv/bin/python -m cms studio --port 8765`
