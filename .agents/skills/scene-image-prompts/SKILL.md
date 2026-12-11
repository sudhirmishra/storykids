---
name: scene-image-prompts
description: >-
  Generates or refines text-free comic-art image prompts optimized for Nano Banana from a
  story's Art Style Bible, Character Consistency Bible, and scene scripts in the StoryKids CMS.
  Use after breaking down a story or when rewriting a single scene's visual prompt.
---

# Scene Image Prompts Skill (Nano Banana)

Use this skill to craft cohesive, expressive, **strictly text-free** comic-art prompts for every scene (or a single scene you want to iterate on) and save them as versioned `image_prompts` in the StoryKids CMS.

## Prompt Engineering Rules for Nano Banana

1. **Zero Text Policy (Mandatory):** Never ask for speech bubbles, sound-effect words ("ROAR!", "SNAP!"), signs, titles, or comic borders. Always reinforce in the prompt: *"No text, no words, no letters, no speech bubbles, no borders."*
2. **Comic-Art Picture-Book Look:** Describe crisp expressive ink outlines, vibrant storybook gouache/watercolor fills, warm rim lighting, readable silhouettes, and exaggerated kid-friendly facial expressions.
3. **Strict Character & World Consistency:** Reference the exact visual traits from `story.json` -> `characters`, `content/world-bible.md`, and the ready-to-use tables in `content/prompt-sheets.md` (colors, proportions, mane shape, signature accessories, forest lighting/palette) in every scene where those characters appear.
4. **Cinematic Variety:** Vary camera angles across consecutive scenes (`wide establishing shot`, `low-angle heroic shot`, `close-up reaction`, `over-the-shoulder`, `dynamic diagonal action shot`) so flipping scenes feels like reading a great graphic novel.
5. **4:3 Landscape Framing:** Compose subjects comfortably inside a `4:3` frame with clean focal points that read clearly even on a small phone screen.

## Workflow A: Write Prompts for All Scenes

1. Inspect the story's `story.json` and `scenes/scene_*.json` under `content/stories/<slug>/`.
2. For each scene, craft a vivid 3–5 sentence prompt covering:
   - Camera framing & composition
   - Character positions, poses, eye-line, and emotions
   - Key action prop (e.g., thorn, rope net, forest clearing)
   - Environment, lighting, color palette, and foreground/background depth
   - Explicit text-free comic-art style reminder
3. Save each prompt into the CMS:
   ```bash
   .venv/bin/python -m cms prompt update <slug> --scene <N> --prompt "<prompt text>" --aspect-ratio 4:3
   ```
4. Inspect the composed Nano Banana prompts (which automatically combine Style Bible + Character Bible + Scene Prompt + No-Text guardrails):
   ```bash
   .venv/bin/python -m cms prompt show <slug> --composed
   ```

## Workflow B: Rewrite a Single Scene's Prompt

When iterating on just one scene's artwork direction:

1. Run:
   ```bash
   .venv/bin/python -m cms prompt update <slug> --scene <N> --prompt "<revised prompt>"
   ```
2. Verify that `cms status <slug>` now shows the scene's prompt version incremented and its image marked `stale`.
3. Hand off to the `scene-image-generate` skill to regenerate ONLY that scene's image.
