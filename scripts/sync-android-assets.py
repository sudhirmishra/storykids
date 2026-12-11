#!/usr/bin/env python3
"""Sync StoryKids CMS static build output (`dist/`) into Android app assets."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DIST_DIR = ROOT_DIR / "dist"
DEFAULT_ANDROID_ASSETS_DIR = ROOT_DIR / "android" / "app" / "src" / "main" / "assets"


def sync_android_assets(
    dist_dir: Path = DEFAULT_DIST_DIR,
    android_assets_dir: Path = DEFAULT_ANDROID_ASSETS_DIR,
) -> dict[str, int]:
    """Copy `dist/data` and `dist/assets` into `android/app/src/main/assets`."""
    dist_data = dist_dir / "data"
    dist_assets = dist_dir / "assets"
    catalog_path = dist_data / "catalog.json"

    if not catalog_path.is_file():
        raise FileNotFoundError(
            f"Catalog not found at {catalog_path}. Run `python -m cms build` first."
        )

    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    stories = catalog.get("stories")
    if not isinstance(stories, list):
        raise ValueError(f"Invalid catalog format in {catalog_path}: 'stories' must be a list.")

    android_assets_dir.mkdir(parents=True, exist_ok=True)

    dest_data = android_assets_dir / "data"
    dest_assets = android_assets_dir / "assets"

    if dest_data.exists():
        shutil.rmtree(dest_data)
    shutil.copytree(dist_data, dest_data)

    if dest_assets.exists():
        shutil.rmtree(dest_assets)
    if dist_assets.exists():
        shutil.copytree(dist_assets, dest_assets)
    else:
        dest_assets.mkdir(parents=True, exist_ok=True)

    asset_files = sum(1 for p in dest_assets.rglob("*") if p.is_file())
    data_files = sum(1 for p in dest_data.rglob("*") if p.is_file())

    return {
        "stories": len(stories),
        "data_files": data_files,
        "asset_files": asset_files,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync dist/ stories into Android assets.")
    parser.add_argument(
        "--dist",
        type=Path,
        default=DEFAULT_DIST_DIR,
        help="Path to compiled CMS dist/ directory (default: dist/)",
    )
    parser.add_argument(
        "--android-assets",
        type=Path,
        default=DEFAULT_ANDROID_ASSETS_DIR,
        help="Path to Android assets directory (default: android/app/src/main/assets)",
    )
    args = parser.parse_args(argv)

    summary = sync_android_assets(args.dist, args.android_assets)
    print(
        f"Synced {summary['stories']} stories "
        f"({summary['data_files']} data files, {summary['asset_files']} media files) "
        f"to {args.android_assets}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
