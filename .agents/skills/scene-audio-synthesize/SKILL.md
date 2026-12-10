---
name: scene-audio-synthesize
description: >-
  Synthesizes multi-language narration audio tracks with millisecond-accurate word-level
  timestamps for interactive tap-a-word captions in StoryKids CMS. Use after adding scripts
  or after rewriting any scene's script.
---

# Scene Audio Synthesize Skill

Use this skill to generate warm, natural multi-language storytelling audio (`MP3`) and exact word-level timing maps (`WordBoundary` aligned to display captions) for StoryKids scenes.

## Default Neural Voices

- **English (`en`):** `en-US-AnaNeural` (warm, expressive kid-friendly storyteller)
- **Hindi (`hi`):** `hi-IN-SwaraNeural` (clear, friendly Hindi narrator)
- **Spanish (`es`):** `es-MX-DaliaNeural` (warm, expressive Spanish narrator)

Custom voices can be set per story translation or overridden per run with `--voice`.

## Commands

1. **Synthesize all missing or stale audio tracks across all languages:**
   ```bash
   .venv/bin/python -m cms audio synth <slug> --only-stale
   ```
2. **Synthesize a single scene in one language (e.g., after rewriting Scene 1's English script):**
   ```bash
   .venv/bin/python -m cms audio synth <slug> --scene 1 --lang en
   ```
3. **Adjust pacing for younger readers (default `-6%` is slightly slower and clearer):**
   ```bash
   .venv/bin/python -m cms audio synth <slug> --scene 1 --lang en --rate "-12%"
   ```

## Validation

1. Run `.venv/bin/python -m cms status <slug>` and confirm every `AUD:<LANG>` column reads `v<X>:current`.
2. Verify word-timing JSON files exist under `content/stories/<slug>/assets/audio/` and that every display word has a valid `start_ms` and `end_ms`.
