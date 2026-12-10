"""Multi-language neural TTS synthesis with millisecond word-level timestamp alignment."""

from __future__ import annotations

import asyncio
import re
import unicodedata
from typing import Any

from cms.db import DEFAULT_VOICES, StoryCMS

# Strip punctuation/quotes around a display token for matching against TTS WordBoundary tokens.
_EDGE_PUNCT_RE = re.compile(r"^[\s\"'“”‘’.,!?;:¡¿।॥—–\-()\[\]{}…]+|[\s\"'“”‘’.,!?;:¡¿।॥—–\-()\[\]{}…]+$")
_NON_WORD_RE = re.compile(r"[^\w]+", re.UNICODE)


def _norm(token: str) -> str:
    s = unicodedata.normalize("NFC", token).strip()
    s = _EDGE_PUNCT_RE.sub("", s)
    s = _NON_WORD_RE.sub("", s).lower()
    return s


def align_word_timings(
    display_text: str, raw_boundaries: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Map TTS WordBoundary timestamps onto whitespace-delimited display tokens.

    Preserves all punctuation/quotes in `display` while attaching accurate
    `start_ms` and `end_ms` intervals for karaoke highlighting and tap-to-replay.
    """
    display_tokens = display_text.split()
    if not display_tokens:
        return []
    if not raw_boundaries:
        # Fallback: evenly spaced timings if a voice didn't emit WordBoundary events
        step = 420
        return [
            {
                "index": i,
                "display": tok,
                "spoken": _EDGE_PUNCT_RE.sub("", tok) or tok,
                "start_ms": i * step,
                "end_ms": (i + 1) * step - 20,
            }
            for i, tok in enumerate(display_tokens)
        ]

    aligned: list[dict[str, Any]] = []
    b_idx = 0
    n_b = len(raw_boundaries)

    for i, disp in enumerate(display_tokens):
        disp_norm = _norm(disp)
        spoken_clean = _EDGE_PUNCT_RE.sub("", disp) or disp

        if b_idx >= n_b:
            prev_end = aligned[-1]["end_ms"] if aligned else 0
            aligned.append(
                {
                    "index": i,
                    "display": disp,
                    "spoken": spoken_clean,
                    "start_ms": prev_end,
                    "end_ms": prev_end + 250,
                }
            )
            continue

        # Handle standalone punctuation tokens (e.g. "—") without consuming a spoken word
        if not disp_norm:
            prev_end = aligned[-1]["end_ms"] if aligned else raw_boundaries[b_idx]["start_ms"]
            aligned.append(
                {
                    "index": i,
                    "display": disp,
                    "spoken": "",
                    "start_ms": prev_end,
                    "end_ms": prev_end,
                }
            )
            continue

        start_ms = raw_boundaries[b_idx]["start_ms"]
        end_ms = raw_boundaries[b_idx]["end_ms"]
        acc_norm = _norm(raw_boundaries[b_idx]["text"])
        b_idx += 1

        # If a single display token (like "tip-toe" or "don't") split into multiple WordBoundaries,
        # absorb subsequent boundary tokens while their concatenation builds up `disp_norm`.
        while (
            b_idx < n_b
            and acc_norm
            and acc_norm != disp_norm
            and disp_norm.startswith(acc_norm)
            and len(acc_norm) < len(disp_norm)
        ):
            nxt = raw_boundaries[b_idx]
            nxt_norm = _norm(nxt["text"])
            if nxt_norm and disp_norm.startswith(acc_norm + nxt_norm):
                acc_norm += nxt_norm
                end_ms = nxt["end_ms"]
                b_idx += 1
            else:
                break

        aligned.append(
            {
                "index": i,
                "display": disp,
                "spoken": spoken_clean,
                "start_ms": int(start_ms),
                "end_ms": int(max(end_ms, start_ms + 80)),
            }
        )

    return aligned


async def synthesize_text_async(
    text: str,
    *,
    voice: str,
    rate: str = "-6%",
    pitch: str = "+0Hz",
) -> tuple[bytes, list[dict[str, Any]], int]:
    """Synthesize text via edge-tts and return (mp3_bytes, raw_word_boundaries, duration_ms)."""
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    audio_chunks: list[bytes] = []
    boundaries: list[dict[str, Any]] = []

    async for chunk in comm.stream():
        ctype = chunk.get("type")
        if ctype == "audio":
            audio_chunks.append(chunk["data"])
        elif ctype == "WordBoundary":
            start_ms = round(chunk["offset"] / 10_000)
            dur_ms = round(chunk["duration"] / 10_000)
            boundaries.append(
                {
                    "text": chunk["text"],
                    "start_ms": start_ms,
                    "end_ms": start_ms + dur_ms,
                }
            )

    audio_bytes = b"".join(audio_chunks)
    if not audio_bytes:
        raise RuntimeError(f"TTS produced empty audio for voice={voice}")

    duration_ms = (boundaries[-1]["end_ms"] + 350) if boundaries else 1500
    return audio_bytes, boundaries, duration_ms


def synthesize_story_audio(
    cms: StoryCMS,
    slug: str,
    *,
    scene_number: int | None = None,
    lang: str | None = None,
    only_stale: bool = False,
    rate: str = "-6%",
    pitch: str = "+0Hz",
    voice_override: str | None = None,
) -> list[dict[str, Any]]:
    """Synthesize audio for a story (or a single scene/language) and persist versioned tracks."""
    full = cms.get_full_story(slug)
    translations = full["translations"]
    target_langs = [lang] if lang else full["languages"]

    results: list[dict[str, Any]] = []

    async def _run() -> None:
        for sc in full["scenes"]:
            if scene_number is not None and sc["scene_number"] != scene_number:
                continue
            for lcode in target_langs:
                script = sc["scripts"].get(lcode)
                if not script:
                    continue
                status = sc["readiness"]["audio"].get(lcode, "missing")
                if only_stale and status == "current":
                    continue

                voice = (
                    voice_override
                    or translations.get(lcode, {}).get("narrator_voice")
                    or DEFAULT_VOICES.get(lcode, "en-US-AnaNeural")
                )
                spoken_text = script["audio_script"] or script["narration_text"]
                audio_bytes, raw_bounds, duration_ms = await synthesize_text_async(
                    spoken_text, voice=voice, rate=rate, pitch=pitch
                )
                word_timings = align_word_timings(script["narration_text"], raw_bounds)
                track = cms.save_audio_track(
                    slug,
                    sc["scene_number"],
                    lcode,
                    script_id=script["id"],
                    voice=voice,
                    rate=rate,
                    pitch=pitch,
                    audio_bytes=audio_bytes,
                    duration_ms=duration_ms,
                    word_timings=word_timings,
                    provider="edge-tts",
                )
                results.append(
                    {
                        "scene_number": sc["scene_number"],
                        "lang": lcode,
                        "version": track["version"],
                        "voice": voice,
                        "duration_ms": duration_ms,
                        "words": len(word_timings),
                        "file_path": track["file_path"],
                    }
                )

    asyncio.run(_run())
    return results
