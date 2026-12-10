"""Nano Banana (Gemini native image generation) adapter for StoryKids CMS."""

from __future__ import annotations

import base64
import json
import os
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from cms.db import StoryCMS

DEFAULT_NANO_BANANA_MODEL = os.environ.get("STORYKIDS_IMAGE_MODEL", "gemini-2.5-flash-image")


def compose_nano_banana_prompt(story: dict[str, Any], scene: dict[str, Any]) -> str:
    """Build a complete, text-free comic-art Nano Banana prompt from CMS entities."""
    prompt_obj = scene.get("image_prompt")
    if not prompt_obj:
        raise ValueError(f"Scene {scene['scene_number']} has no active image prompt.")

    parts: list[str] = []
    if story.get("art_style_bible"):
        parts.append(f"Art Style Bible: {story['art_style_bible']}")

    # Include visual descriptions for characters present in this scene
    present = set(scene.get("characters", []))
    char_lines = []
    for ch in story.get("characters", []):
        if not present or ch["name"] in present:
            char_lines.append(f"- {ch['name']}: {ch['visual_description']}")
    if char_lines:
        parts.append("Character Consistency:\n" + "\n".join(char_lines))

    parts.append(f"Scene Illustration Brief:\n{prompt_obj['prompt_text']}")
    parts.append(
        "CRITICAL RULES: Strictly NO text, NO words, NO letters, NO speech bubbles, "
        "NO captions, NO watermarks, and NO comic borders anywhere in the artwork. "
        f"Avoid: {prompt_obj['negative_prompt']}. Aspect ratio: {prompt_obj['aspect_ratio']}."
    )
    return "\n\n".join(parts)


def generate_via_gemini_api(
    prompt: str,
    *,
    api_key: str,
    model: str = DEFAULT_NANO_BANANA_MODEL,
    aspect_ratio: str = "4:3",
    reference_image_path: Path | None = None,
) -> tuple[bytes, str]:
    """Call Gemini Nano Banana image generation REST endpoint directly (stdlib only)."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    parts: list[dict[str, Any]] = []

    if reference_image_path and reference_image_path.exists():
        mime = "image/png" if reference_image_path.suffix.lower() == ".png" else "image/jpeg"
        b64 = base64.b64encode(reference_image_path.read_bytes()).decode("ascii")
        parts.append(
            {
                "text": "Use the following illustration as a strict character design and comic-art style reference:"
            }
        )
        parts.append({"inlineData": {"mimeType": mime, "data": b64}})

    parts.append({"text": prompt})

    payload: dict[str, Any] = {
        "contents": [{"parts": parts}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": aspect_ratio},
        },
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini Nano Banana API error ({e.code}): {err_body}") from e

    for cand in body.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                mime = inline.get("mimeType") or inline.get("mime_type") or "image/png"
                ext = ".jpg" if "jpeg" in mime else (".webp" if "webp" in mime else ".png")
                return base64.b64decode(inline["data"]), ext

    raise RuntimeError(f"No image returned by Gemini Nano Banana API: {json.dumps(body)[:400]}")


def generate_story_images(
    cms: StoryCMS,
    slug: str,
    *,
    scene_number: int | None = None,
    only_stale: bool = False,
    model: str = DEFAULT_NANO_BANANA_MODEL,
    use_scene1_reference: bool = True,
) -> list[dict[str, Any]]:
    """Generate scene images via Gemini Nano Banana API (requires GEMINI_API_KEY)."""
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Either export GEMINI_API_KEY to call the Nano Banana API directly, "
            "or generate images with the Antigravity `image-generator` subagent and run `python -m cms image attach`."
        )

    full = cms.get_full_story(slug)
    sdir = cms.story_dir(slug)
    ref_image: Path | None = None
    if use_scene1_reference and full["scenes"] and full["scenes"][0].get("image"):
        candidate = sdir / full["scenes"][0]["image"]["file_path"]
        if candidate.exists():
            ref_image = candidate

    results: list[dict[str, Any]] = []
    for sc in full["scenes"]:
        if scene_number is not None and sc["scene_number"] != scene_number:
            continue
        if not sc.get("image_prompt"):
            continue
        if only_stale and sc["readiness"]["image"] == "current":
            continue

        prompt = compose_nano_banana_prompt(full, sc)
        aspect = sc["image_prompt"].get("aspect_ratio") or "4:3"
        ref = ref_image if (use_scene1_reference and sc["scene_number"] > 1) else None
        img_bytes, ext = generate_via_gemini_api(
            prompt, api_key=api_key, model=model, aspect_ratio=aspect, reference_image_path=ref
        )
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
            tmp.write(img_bytes)
            tmp_path = Path(tmp.name)
        try:
            saved = cms.attach_scene_image(
                slug,
                sc["scene_number"],
                tmp_path,
                provider="nano-banana-api",
                model=model,
                prompt_id=sc["image_prompt"]["id"],
            )
        finally:
            tmp_path.unlink(missing_ok=True)

        if sc["scene_number"] == 1:
            ref_image = sdir / saved["file_path"]
        results.append(saved)

    return results
