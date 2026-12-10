"""StoryKids CMS CLI — manage stories, iterate on individual scenes/scripts/prompts/images/audio, and build static sites."""

from __future__ import annotations

import argparse
import functools
import json
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from cms.builder import DEFAULT_DIST_DIR, build_static_site
from cms.db import StoryCMS
from cms.imagen import compose_nano_banana_prompt, generate_story_images
from cms.studio import run_studio_server
from cms.tts import synthesize_story_audio


def cmd_list(cms: StoryCMS, args: argparse.Namespace) -> None:
    stories = cms.list_stories()
    if not stories:
        print("No stories in CMS yet. Run `python -m cms import <bundle.json>`.")
        return
    print(f"{'SLUG':<28} {'STATUS':<10} {'SCENES':<7} {'LANGS':<14} TITLE")
    print("-" * 82)
    for s in stories:
        langs = ",".join(sorted(s["translations"].keys()))
        title = (s["translations"].get(s["default_lang"]) or {}).get("title", "")
        print(f"{s['slug']:<28} {s['status']:<10} {s['scene_count']:<7} {langs:<14} {title}")


def cmd_status(cms: StoryCMS, args: argparse.Namespace) -> None:
    full = cms.get_full_story(args.slug)
    langs = full["languages"]
    title = (full["translations"].get(full["default_lang"]) or {}).get("title", full["slug"])
    print(f"Story: {title} ({full['slug']}) | Status: {full['status']} | Ages: {full['age_group']}")
    print(f"Languages: {', '.join(langs)} | Scenes: {len(full['scenes'])}")
    print()

    audio_hdr = "  ".join(f"AUD:{l.upper():<10}" for l in langs)
    print(f"{'#':<3} {'SCENE TITLE':<28} {'PROMPT':<14} {'IMAGE':<14} {audio_hdr}")
    print("-" * (64 + 16 * len(langs)))
    for sc in full["scenes"]:
        pv = f"v{sc['image_prompt']['version']}" if sc["image_prompt"] else "-"
        ps = f"{pv}:{sc['readiness']['prompt']}"
        iv = f"v{sc['image']['version']}" if sc["image"] else "-"
        ims = f"{iv}:{sc['readiness']['image']}"
        aud_cols = []
        for l in langs:
            av = f"v{sc['audio'][l]['version']}" if l in sc["audio"] else "-"
            ast = sc["readiness"]["audio"].get(l, "missing")
            aud_cols.append(f"{av}:{ast:<10}")
        print(f"{sc['scene_number']:<3} {sc['title'][:27]:<28} {ps:<14} {ims:<14} {'  '.join(aud_cols)}")


def cmd_import(cms: StoryCMS, args: argparse.Namespace) -> None:
    bundle_path = Path(args.file)
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    full = cms.import_story_bundle(bundle)
    print(f"Imported '{full['slug']}' with {len(full['scenes'])} scenes and languages {full['languages']}.")


def cmd_publish(cms: StoryCMS, args: argparse.Namespace) -> None:
    cms.set_story_status(args.slug, "published")
    print(f"Story '{args.slug}' marked as published.")


def cmd_draft(cms: StoryCMS, args: argparse.Namespace) -> None:
    cms.set_story_status(args.slug, "draft")
    print(f"Story '{args.slug}' marked as draft.")


def cmd_script_update(cms: StoryCMS, args: argparse.Namespace) -> None:
    text = args.text
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8").strip()
    if not text:
        raise SystemExit("Provide --text or --file.")
    saved = cms.save_scene_script(
        args.slug,
        args.scene,
        args.lang,
        text,
        audio_script=args.audio_script,
        script_type=args.type,
        delivery_notes=args.notes or "",
    )
    print(
        f"Updated scene {args.scene} ({args.lang}) script -> v{saved['version']}. "
        f"Audio for scene {args.scene} ({args.lang}) is now marked stale."
    )


def cmd_script_history(cms: StoryCMS, args: argparse.Namespace) -> None:
    rows = cms.list_scene_script_versions(args.slug, args.scene, args.lang)
    for r in rows:
        flag = "*" if r["is_active"] else " "
        print(f"{flag} v{r['version']} ({r['created_at']}) [{r['script_type']}]: {r['narration_text']}")


def cmd_prompt_show(cms: StoryCMS, args: argparse.Namespace) -> None:
    full = cms.get_full_story(args.slug)
    for sc in full["scenes"]:
        if args.scene is not None and sc["scene_number"] != args.scene:
            continue
        print(f"=== Scene {sc['scene_number']}: {sc['title']} ===")
        if not sc["image_prompt"]:
            print("(no image prompt yet)\n")
            continue
        if args.composed:
            print(compose_nano_banana_prompt(full, sc))
        else:
            print(f"[v{sc['image_prompt']['version']} | {sc['image_prompt']['aspect_ratio']}]")
            print(sc["image_prompt"]["prompt_text"])
        print()


def cmd_prompt_update(cms: StoryCMS, args: argparse.Namespace) -> None:
    prompt_text = args.prompt
    if args.file:
        prompt_text = Path(args.file).read_text(encoding="utf-8").strip()
    if not prompt_text:
        raise SystemExit("Provide --prompt or --file.")
    kwargs = {"aspect_ratio": args.aspect_ratio, "style_tags": args.style_tags or ""}
    if args.negative_prompt:
        kwargs["negative_prompt"] = args.negative_prompt
    saved = cms.save_image_prompt(args.slug, args.scene, prompt_text, **kwargs)
    print(
        f"Updated scene {args.scene} image prompt -> v{saved['version']}. "
        f"Image for scene {args.scene} is now marked stale."
    )


def cmd_prompt_history(cms: StoryCMS, args: argparse.Namespace) -> None:
    rows = cms.list_image_prompt_versions(args.slug, args.scene)
    for r in rows:
        flag = "*" if r["is_active"] else " "
        print(f"{flag} v{r['version']} ({r['created_at']}): {r['prompt_text'][:120]}...")


def cmd_image_attach(cms: StoryCMS, args: argparse.Namespace) -> None:
    saved = cms.attach_scene_image(
        args.slug,
        args.scene,
        args.file,
        provider=args.provider,
        model=args.model,
    )
    print(
        f"Attached scene {args.scene} image -> v{saved['version']} "
        f"({saved['width']}x{saved['height']}, {saved['file_path']})."
    )


def cmd_image_generate(cms: StoryCMS, args: argparse.Namespace) -> None:
    generated = generate_story_images(
        cms,
        args.slug,
        scene_number=args.scene,
        only_stale=args.only_stale,
        model=args.model,
        use_scene1_reference=not args.no_ref,
    )
    print(f"Generated {len(generated)} image(s) via Nano Banana API.")
    for g in generated:
        print(f"  - scene_id={g['scene_id']} v{g['version']} -> {g['file_path']}")


def cmd_audio_synth(cms: StoryCMS, args: argparse.Namespace) -> None:
    results = synthesize_story_audio(
        cms,
        args.slug,
        scene_number=args.scene,
        lang=args.lang,
        only_stale=args.only_stale,
        rate=args.rate,
        pitch=args.pitch,
        voice_override=args.voice,
    )
    print(f"Synthesized {len(results)} audio track(s):")
    for r in results:
        print(
            f"  - Scene {r['scene_number']:02d} [{r['lang']}] v{r['version']} "
            f"({r['voice']}, {r['words']} words, {r['duration_ms']}ms) -> {r['file_path']}"
        )


def cmd_rollback(cms: StoryCMS, args: argparse.Namespace) -> None:
    res = cms.rollback(args.slug, args.entity, args.scene, args.version, lang=args.lang)
    print(f"Rolled back {args.entity} on scene {args.scene} to v{res['version']}.")


def cmd_build(cms: StoryCMS, args: argparse.Namespace) -> None:
    res = build_static_site(cms, dist_dir=args.out, include_drafts=args.include_drafts)
    print(f"Built static site in {res['dist_dir']} with {res['stories_built']} story(ies): {', '.join(res['slugs'])}")


def cmd_serve(cms: StoryCMS, args: argparse.Namespace) -> None:
    dist_path = Path(args.dir).resolve()
    if not dist_path.exists():
        raise SystemExit(f"Static directory not found: {dist_path}. Run `python -m cms build` first.")
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(dist_path))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"Serving StoryKids static website at http://{args.host}:{args.port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def cmd_studio(cms: StoryCMS, args: argparse.Namespace) -> None:
    run_studio_server(cms, host=args.host, port=args.port)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cms", description="StoryKids CMS CLI")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("list", help="List all stories in the CMS")
    sp.set_defaults(func=cmd_list)

    sp = sub.add_parser("status", help="Show per-scene readiness and staleness for a story")
    sp.add_argument("slug")
    sp.set_defaults(func=cmd_status)

    sp = sub.add_parser("import", help="Import a structured story bundle JSON")
    sp.add_argument("file")
    sp.set_defaults(func=cmd_import)

    sp = sub.add_parser("publish", help="Mark a story as published")
    sp.add_argument("slug")
    sp.set_defaults(func=cmd_publish)

    sp = sub.add_parser("draft", help="Mark a story as draft")
    sp.add_argument("slug")
    sp.set_defaults(func=cmd_draft)

    # script subcommands
    script_p = sub.add_parser("script", help="Manage versioned scene scripts")
    script_sub = script_p.add_subparsers(dest="script_cmd", required=True)
    sp = script_sub.add_parser("update", help="Rewrite/update a single scene script")
    sp.add_argument("slug")
    sp.add_argument("--scene", type=int, required=True)
    sp.add_argument("--lang", required=True)
    sp.add_argument("--text")
    sp.add_argument("--file")
    sp.add_argument("--audio-script")
    sp.add_argument("--type", default="voiceover", choices=["voiceover", "dialogue", "mixed"])
    sp.add_argument("--notes")
    sp.set_defaults(func=cmd_script_update)

    sp = script_sub.add_parser("history", help="Show version history for a scene script")
    sp.add_argument("slug")
    sp.add_argument("--scene", type=int, required=True)
    sp.add_argument("--lang", required=True)
    sp.set_defaults(func=cmd_script_history)

    # prompt subcommands
    prompt_p = sub.add_parser("prompt", help="Manage versioned scene image prompts")
    prompt_sub = prompt_p.add_subparsers(dest="prompt_cmd", required=True)
    sp = prompt_sub.add_parser("show", help="Print active scene image prompts")
    sp.add_argument("slug")
    sp.add_argument("--scene", type=int)
    sp.add_argument("--composed", action="store_true", help="Include Style Bible + Character Bible + No-Text rules")
    sp.set_defaults(func=cmd_prompt_show)

    sp = prompt_sub.add_parser("update", help="Rewrite/update a single scene image prompt")
    sp.add_argument("slug")
    sp.add_argument("--scene", type=int, required=True)
    sp.add_argument("--prompt")
    sp.add_argument("--file")
    sp.add_argument("--negative-prompt")
    sp.add_argument("--aspect-ratio", default="4:3")
    sp.add_argument("--style-tags")
    sp.set_defaults(func=cmd_prompt_update)

    sp = prompt_sub.add_parser("history", help="Show version history for a scene prompt")
    sp.add_argument("slug")
    sp.add_argument("--scene", type=int, required=True)
    sp.set_defaults(func=cmd_prompt_history)

    # image subcommands
    img_p = sub.add_parser("image", help="Attach or generate Nano Banana scene images")
    img_sub = img_p.add_subparsers(dest="image_cmd", required=True)
    sp = img_sub.add_parser("attach", help="Attach a generated image file to a scene")
    sp.add_argument("slug")
    sp.add_argument("--scene", type=int, required=True)
    sp.add_argument("--file", required=True)
    sp.add_argument("--provider", default="nano-banana")
    sp.add_argument("--model", default="nano-banana")
    sp.set_defaults(func=cmd_image_attach)

    sp = img_sub.add_parser("generate", help="Generate scene images using Gemini Nano Banana API")
    sp.add_argument("slug")
    sp.add_argument("--scene", type=int)
    sp.add_argument("--only-stale", action="store_true")
    sp.add_argument("--model", default="gemini-2.5-flash-image")
    sp.add_argument("--no-ref", action="store_true")
    sp.set_defaults(func=cmd_image_generate)

    # audio subcommands
    aud_p = sub.add_parser("audio", help="Synthesize multi-language scene audio + word timings")
    aud_sub = aud_p.add_subparsers(dest="audio_cmd", required=True)
    sp = aud_sub.add_parser("synth", help="Synthesize audio for all or selected scenes/languages")
    sp.add_argument("slug")
    sp.add_argument("--scene", type=int)
    sp.add_argument("--lang")
    sp.add_argument("--only-stale", action="store_true")
    sp.add_argument("--rate", default="-6%")
    sp.add_argument("--pitch", default="+0Hz")
    sp.add_argument("--voice")
    sp.set_defaults(func=cmd_audio_synth)

    # rollback
    sp = sub.add_parser("rollback", help="Roll back a scene entity to a previous version")
    sp.add_argument("slug")
    sp.add_argument("--entity", required=True, choices=["script", "prompt", "image", "audio"])
    sp.add_argument("--scene", type=int, required=True)
    sp.add_argument("--version", type=int, required=True)
    sp.add_argument("--lang")
    sp.set_defaults(func=cmd_rollback)

    # build / serve / studio
    sp = sub.add_parser("build", help="Build the static mobile-first reader website into dist/")
    sp.add_argument("--out", default=str(DEFAULT_DIST_DIR))
    sp.add_argument("--include-drafts", action="store_true")
    sp.set_defaults(func=cmd_build)

    sp = sub.add_parser("serve", help="Serve the built static website locally")
    sp.add_argument("--dir", default=str(DEFAULT_DIST_DIR))
    sp.add_argument("--host", default="127.0.0.1")
    sp.add_argument("--port", type=int, default=8080)
    sp.set_defaults(func=cmd_serve)

    sp = sub.add_parser("studio", help="Run the local CMS Studio web interface")
    sp.add_argument("--host", default="127.0.0.1")
    sp.add_argument("--port", type=int, default=8765)
    sp.set_defaults(func=cmd_studio)

    return p


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    cms = StoryCMS()
    args.func(cms, args)


if __name__ == "__main__":
    main(sys.argv[1:])
