---
name: scene-image-generate
description: >-
  Generates or regenerates scene comic-art illustrations using Nano Banana from active prompts
  in the StoryKids CMS and attaches them as versioned scene images. Use when generating images
  for a new story or recreating a single stale/updated scene image.
---

# Scene Image Generation Skill (Nano Banana)

Use this skill to turn active `image_prompts` in the StoryKids CMS into consistent, text-free comic-art illustrations using **Nano Banana** and register them in the CMS.

## Two Supported Execution Modes

### Mode 1: Antigravity `image-generator` Subagent (Default inside Agent Sessions — No API Key Required)

1. Print the composed Nano Banana prompt(s) from the CMS:
   ```bash
   .venv/bin/python -m cms prompt show <slug> --scene <N> --composed
   ```
2. **Generate Scene 1 first** (or anchor character sheet scene) using `invoke_subagent` with `TypeName: "image-generator"`. Instruct it to generate a `4:3` comic-art children's book illustration with strictly NO text, words, letters, or speech bubbles.
3. For Scenes 2..N, pass the composed prompt AND reference Scene 1's saved image path in the brief so the character designs (lion, mouse, colors, linework) stay visually consistent across the whole book!
4. After each image is saved, register it in the CMS (this copies it into `content/stories/<slug>/assets/images/scene_NN_vX.png` and records dimensions + prompt linkage):
   ```bash
   .venv/bin/python -m cms image attach <slug> --scene <N> --file <generated_image_path> --provider nano-banana --model nano-banana
   ```
5. Visually inspect generated images with `read_file` to verify:
   - Zero stray text, letters, or speech bubbles
   - Consistent character appearance
   - Clean, appealing kid-friendly comic art

### Mode 2: Direct Gemini Nano Banana API (CLI / Automation)

If `GEMINI_API_KEY` is set in the environment:

```bash
# Generate all missing or stale scene images (automatically uses Scene 1 as style reference)
.venv/bin/python -m cms image generate <slug> --only-stale

# Or regenerate a single scene
.venv/bin/python -m cms image generate <slug> --scene 3
```

## Validation

Run `.venv/bin/python -m cms status <slug>` and confirm every scene's `IMAGE` column reads `v<X>:current`.
If an earlier generation looked better, roll back without losing the new one:
```bash
.venv/bin/python -m cms rollback <slug> --entity image --scene <N> --version 1
```
