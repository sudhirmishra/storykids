# StoryKids — Interactive Multi-Language Picture Books

**Live Website:** [https://sudhirmishra.github.io/storykids/](https://sudhirmishra.github.io/storykids/) · **Android APKs:** [GitHub Releases](https://github.com/sudhirmishra/storykids/releases) · **Repository:** [github.com/sudhirmishra/storykids](https://github.com/sudhirmishra/storykids) · **Deployments:** [GitHub Actions](https://github.com/sudhirmishra/storykids/actions)

StoryKids is a mobile-first, SlateKids-inspired interactive children's storybook platform backed by a versioned **Story CMS** (SQLite + Git-friendly JSON) and reusable **Antigravity Skills** for breaking down stories, generating text-free comic-art illustrations via **Nano Banana**, synthesizing multi-language narration with exact word-level timestamps, and compiling a deployable static website.

## Published Stories

- **[The Lion and the Mouse](https://sudhirmishra.github.io/storykids/)** — Ages 4–7 · English, Hindi, Spanish · 8 scenes with Nano Banana comic-art illustrations & tap-a-word audio.
- **[The Tortoise and the Hare](https://sudhirmishra.github.io/storykids/)** — Ages 4–7 · English, Hindi, Spanish · 8 scenes with Nano Banana comic-art illustrations & tap-a-word audio.

## Android APK Releases

Download the standalone, offline-capable native Android APK directly on your phone (see [Native Android App & APK Releases](#native-android-app--apk-releases) for build & release workflow details):

<!-- ANDROID_APK_RELEASES_START -->
| Release | Released (UTC) | APK Download | Checksum | Size | Stories Included |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [`v2026.12.11-070627`](https://github.com/sudhirmishra/storykids/releases/tag/v2026.12.11-070627) *(latest)* | 2026-12-11 07:06:27 | [storykids-v2026.12.11-070627.apk](https://github.com/sudhirmishra/storykids/releases/download/v2026.12.11-070627/storykids-v2026.12.11-070627.apk) | [.sha256](https://github.com/sudhirmishra/storykids/releases/download/v2026.12.11-070627/storykids-v2026.12.11-070627.apk.sha256) | 19.6 MB | The Lion and the Mouse, The Tortoise and the Hare (`en`, `hi`, `es`) |
<!-- ANDROID_APK_RELEASES_END -->

## Features

- **Mobile-First Picture-Book Reader (`web/` -> `dist/`):**
  - Clean, distraction-free comic-art visual storytelling (zero text baked into images), with an automatic **Storyboard Prompt Card** fallback for scenes whose artwork hasn't been generated yet.
  - Synchronized **karaoke word highlighting** as the story plays aloud.
  - **Tap-Any-Word Replay:** Kids can tap any individual word in the captions to hear just that word played again instantly via Web Audio API millisecond sub-clipping.
  - **Multi-Language Support:** Switch seamlessly between **English (`en`)**, **Hindi (`hi`)**, and **Spanish (`es`)** (extensible to any language) — captions, audio, UI, and the end-of-story Word Explorer update together.
  - **Kid-Friendly Controls:** Play/Pause, Replay Scene, Slow Reading Mode (`0.8x` / `1.0x`), Auto-Advance toggle, touch swipe navigation, and an End-of-Story Moral & Word Explorer screen.
- **Versioned Story CMS (`cms/`):**
  - First-class entities: `stories`, `story_translations`, `story_scripts`, `characters`, `scenes`, `scene_scripts`, `image_prompts`, `scene_images`, and `audio_tracks` (with millisecond `word_timings`).
  - **Selective Entity Iteration:** Rewrite just Scene 1's English script, revise just Scene 3's image prompt, regenerate just Scene 3's image, or re-synthesize only stale audio tracks — with automatic staleness tracking and instant rollback to any prior version.
  - **Local CMS Studio (`python -m cms studio`):** Browser dashboard to visually inspect scenes, edit scripts/prompts, synthesize audio, and rebuild `dist/`.
- **Reusable Antigravity Skills (`.agents/skills/`):**
  1. `story-breakdown` — Story -> Character/Style Bibles + Scenes + Multi-language scripts
  2. `scene-image-prompts` — Scenes + Bibles -> Text-free comic-art Nano Banana prompts
  3. `scene-image-generate` — Prompts -> Nano Banana illustrations (via Antigravity `image-generator` or Gemini API)
  4. `scene-audio-synthesize` — Multi-language scripts -> Neural TTS MP3s + word-level timings
  5. `story-publish` — Validate, publish, and build `dist/`

## Sample Usage with Antigravity

Open this repository in **Google Antigravity** (CLI `agy` or Antigravity IDE). Antigravity automatically discovers `AGENTS.md` and the five skills in `.agents/skills/`, so you can author, iterate, and deploy stories in plain English:

### 1. Create & Publish a New Story End-to-End

```text
Add "The Tortoise and the Hare" for ages 4–7 in English, Hindi, and Spanish
(8 scenes, comic art with no text, Toby the Tortoise in a blue cap and Harry
the Hare in a green bandana), generate the images and audio, and publish it
to GitHub Pages.
```

Antigravity automatically runs the full skill pipeline:
1. `story-breakdown` -> writes `content/drafts/<slug>.bundle.json` and imports it into the CMS.
2. `scene-image-prompts` -> stores versioned 4:3 text-free prompts linked to the Art Style & Character Consistency Bibles.
3. `scene-image-generate` -> generates Scene 1 first as the visual anchor, then Scenes 2–8 using Scene 1 as the character/style reference, visually inspects for zero stray text, and attaches them to the CMS.
4. `scene-audio-synthesize` -> generates `en`, `hi`, and `es` MP3 narration + millisecond word timings.
5. `story-publish` -> marks the story `published`, builds `dist/`, verifies tests, and pushes to `main` to trigger GitHub Pages deployment.

### 2. Selective Iteration Prompts

```text
# Rewrite a single scene's script and re-synthesize only stale audio
Rewrite Scene 1 of the-lion-and-the-mouse in English to be warmer and shorter,
re-synthesize only the stale audio, and rebuild the site.

# Update a single scene's visual direction and regenerate just that image
Update Scene 3's image prompt for the-tortoise-and-the-hare to use a dramatic
low-angle shot, regenerate only Scene 3's image, and publish to GitHub Pages.

# Ship a story right away using storyboard prompts before artwork is generated
Publish the-tortoise-and-the-hare with prompts instead of images and deploy to
GitHub Pages.
```

## Sample Scene Image Prompt

The CMS composes each scene's prompt automatically (`python -m cms prompt show <slug> --scene 1 --composed`) by combining the **Art Style Bible**, **Character Consistency Bible**, **Scene Illustration Brief**, and **No-Text Guardrails**:

```text
Art Style Bible: Vibrant hand-inked comic-art children's picture-book illustration,
crisp dark-brown expressive ink linework, rich sunlit gouache and watercolor shading,
bright cheerful meadow daylight and warm golden rim lighting, charming cartoon
proportions, expressive eyes and playful body language, clean readable silhouettes,
lush stylized grass and wildflowers, strictly NO text, NO words, NO letters, NO
numbers, NO speech bubbles, NO signs with writing, NO comic panel borders.

Character Consistency:
- Toby the Tortoise: Adorable cartoon tortoise wearing a bright royal-blue peaked
  baseball cap tilted cheerfully on his head. He has soft sage-green skin, big warm
  friendly dark-brown eyes, a gentle confident smile, a rounded olive-green domed
  shell patterned with warm golden-ochre hexagonal patches, cream-yellow underbelly
  plastron, and sturdy little legs.
- Harry the Hare: Lanky energetic cartoon hare wearing a bright emerald-green
  knotted bandana tied neatly around his neck. He has warm caramel-tan fur,
  cream-colored chest and muzzle, very tall expressive sandy-brown ears with soft
  cream inner ears, bright lively amber eyes, a twitching pink nose, long nimble
  springy legs, and a fluffy white cottontail.

Scene Illustration Brief:
Wide establishing comic-art children's book illustration of a sunlit green meadow
with blooming daisies and a winding golden dirt trail. On the right, lanky energetic
Harry the Hare wearing his bright emerald-green knotted bandana around his neck
strikes a proud, boastful pose mid-hop on one springy foot, pointing dramatically to
his chest with a huge cheeky grin and tall caramel ears perked high. On the left,
adorable shorter Toby the Tortoise wearing his bright royal-blue peaked baseball cap
stands calmly on the mossy grass beside wildflowers, looking up at Harry with warm
amused brown eyes and a gentle smile. Lush rolling hills, fluffy white clouds in a
blue sky, colorful butterflies, crisp ink outlines and warm gouache colors. Strictly
no text, no words, no letters, no speech bubbles, no borders.

CRITICAL RULES: Strictly NO text, NO words, NO letters, NO speech bubbles, NO
captions, NO watermarks, and NO comic borders anywhere in the artwork. Avoid: text,
words, letters, speech bubbles, captions, typography, watermark, signature, logo,
frame border. Aspect ratio: 4:3.
```

## Quick Start

```bash
# 1. Inspect stories and per-scene readiness
.venv/bin/python -m cms list
.venv/bin/python -m cms status the-lion-and-the-mouse

# 2. Build the static mobile-first website into dist/
.venv/bin/python -m cms build

# 3. Preview the static website locally
.venv/bin/python -m cms serve --port 8080
# Open http://127.0.0.1:8080/

# 4. Or open the CMS Studio (includes live reader preview!)
.venv/bin/python -m cms studio --port 8765
# Open http://127.0.0.1:8765/
```

## Selective Iteration Examples

```bash
# Rewrite ONLY Scene 1's English script (marks only Scene 1 EN audio as stale)
.venv/bin/python -m cms script update the-lion-and-the-mouse --scene 1 --lang en \
  --text "Deep in a golden sunny forest, a mighty lion napped peacefully under an old oak tree."

# Re-synthesize ONLY stale audio tracks
.venv/bin/python -m cms audio synth the-lion-and-the-mouse --only-stale

# Rewrite ONLY Scene 3's image prompt (marks only Scene 3 image as stale)
.venv/bin/python -m cms prompt update the-lion-and-the-mouse --scene 3 \
  --prompt "Dynamic low-angle comic-art illustration..."

# Regenerate ONLY Scene 3's image via Gemini Nano Banana API (requires GEMINI_API_KEY)
GEMINI_API_KEY=... .venv/bin/python -m cms image generate the-lion-and-the-mouse --scene 3
# Or attach an image generated by the Antigravity `image-generator` subagent:
.venv/bin/python -m cms image attach the-lion-and-the-mouse --scene 3 --file path/to/image.jpg

# Roll back any entity to a previous version
.venv/bin/python -m cms rollback the-lion-and-the-mouse --entity script --scene 1 --lang en --version 1

# Rebuild the static site
.venv/bin/python -m cms build
```

## Project Layout

```text
storykids/
├── .agents/skills/          # 5 reusable Antigravity workspace skills
├── android/                 # Native Kotlin + Jetpack Compose + Media3 Android app
├── cms/                     # SQLite + JSON Story CMS, CLI, TTS, Nano Banana adapter, Builder, Studio
├── content/stories/         # Human-readable JSON snapshots + versioned images & audio assets
├── scripts/                 # Helper scripts (GitHub Pages setup, Android asset sync, release tagging)
├── web/                     # Mobile-first static reader frontend source
└── dist/                    # Compiled static website (deploy to GitHub Pages / Netlify / Vercel / S3)
```

## Native Android App & APK Releases

StoryKids ships a standalone, offline-capable native Android app (`android/`, built with **Kotlin**, **Jetpack Compose**, **Coil**, and **AndroidX Media3**) that bundles the CMS-compiled `dist/data/` and `dist/assets/` directly inside the APK.

### Triggering a GitHub APK Release

The [Build & Release Android APK](.github/workflows/android-release.yml) workflow produces a signed `storykids-<release_tag>.apk` (plus `.sha256` checksum) as a GitHub Release artifact using a UTC date-time release number up to seconds (`vYYYY.MM.DD-HHMMSS`):

```bash
# 1. Create and push a UTC timestamp tag (e.g. v2026.12.11-143025)
./scripts/tag-release.sh

# Or preview the tag first without pushing
./scripts/tag-release.sh --dry-run
```

You can also trigger the workflow manually from **GitHub Actions -> Build & Release Android APK -> Run workflow**, which automatically generates a `vYYYY.MM.DD-HHMMSS` UTC tag and GitHub Release.

### Building Locally

```bash
# 1. Build CMS static output and sync stories/media into android/app/src/main/assets/
.venv/bin/python -m cms build
.venv/bin/python scripts/sync-android-assets.py

# 2. Run Android unit tests and assemble APK (requires JDK 17 + Android SDK + Gradle 8.11.1)
gradle -p android testDebugUnitTest assembleRelease
```

### Optional Persistent Release Signing Secrets

Out of the box, the GitHub Actions workflow generates a fallback PKCS12 signing key so every release APK is immediately installable on Android devices. For seamless in-place upgrades across releases (or Play Store distribution), configure these repository secrets in GitHub Settings:

- `ANDROID_KEYSTORE_BASE64` — base64-encoded `.jks` or `.p12` keystore
- `ANDROID_KEYSTORE_PASSWORD` — keystore password
- `ANDROID_KEY_ALIAS` — signing key alias
- `ANDROID_KEY_PASSWORD` — signing key password
