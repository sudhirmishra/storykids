"""Parser and JSON exporter for the StoryKids World Bible and Forest Prompt Sheets."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from cms.db import ROOT_DIR

DEFAULT_WORLD_BIBLE = ROOT_DIR / "content" / "world-bible.md"
DEFAULT_PROMPT_SHEETS = ROOT_DIR / "content" / "prompt-sheets.md"

DEFAULT_NEGATIVE_PROMPT = (
    "text, words, letters, numbers, speech bubbles, captions, typography, "
    "signs, watermark, signature, logo, comic panel borders, frame border"
)

FOREST_TREE_MAP: dict[int, str] = {
    1: "assets/trees/banyan.svg",
    2: "assets/trees/willow.svg",
    3: "assets/trees/mangrove.svg",
    4: "assets/trees/bamboo.svg",
    5: "assets/trees/pine.svg",
    6: "assets/trees/acacia.svg",
    7: "assets/trees/kapok.svg",
    8: "assets/trees/bamboo.svg",
    9: "",
}


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug


def _strip_md(value: str) -> str:
    """Remove light inline Markdown formatting (bold/italic/links) for plain-text fields."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
    text = text.replace("**", "").replace("*", "").replace("`", "")
    return text.strip()


def _parse_names(raw: str) -> dict[str, str]:
    """Parse '`hi`: **शेरू (Sheru)** | `en`: **Leo** *(or Sheru)* | `es`: **Lolo**' into lang dict."""
    names: dict[str, str] = {}
    for part in raw.split("|"):
        m = re.match(r"\s*`?([a-z]{2})`?\s*:\s*(.+)", part.strip())
        if m:
            names[m.group(1)] = _strip_md(m.group(2))
    return names


def _parse_world_bible(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    forests: list[dict[str, Any]] = []
    characters: list[dict[str, Any]] = []
    habits_matrix: list[dict[str, str]] = []

    section = ""
    current_group = "india"
    current_forest: dict[str, Any] | None = None
    current_char: dict[str, Any] | None = None
    current_cast_forest_name = ""

    forest_name_to_slug: dict[str, str] = {}

    for line in lines:
        if line.startswith("## 3. "):
            section = "realms"
            continue
        if line.startswith("## 4. "):
            section = "characters"
            current_forest = None
            continue
        if line.startswith("## 5. "):
            section = "habits"
            current_char = None
            continue
        if line.startswith("## 6. "):
            section = "other"
            current_char = None
            continue

        if section == "realms":
            if line.startswith("### Part A"):
                current_group = "india"
                continue
            if line.startswith("### Part B"):
                current_group = "world"
                continue

            m_forest = re.match(r"^####\s+(\d+)\.\s+(.+?)\s+\*\((.+?)\)\*\s*$", line)
            if m_forest:
                idx = int(m_forest.group(1))
                name = m_forest.group(2).strip()
                region = m_forest.group(3).strip()
                slug = _slugify(name)
                current_forest = {
                    "index": idx,
                    "slug": slug,
                    "name": name,
                    "region": region,
                    "group": current_group,
                    "landmark": "",
                    "wildlife": "",
                    "visual_palette": "",
                    "storytelling_role": "",
                    "existing_stories": [],
                    "tree_svg": FOREST_TREE_MAP.get(idx, ""),
                    "setting_prompt": "",
                }
                forests.append(current_forest)
                forest_name_to_slug[name.lower()] = slug
                continue

            if current_forest and line.startswith("- **"):
                m_kv = re.match(r"^-\s+\*\*(.+?):\*\*\s*(.+)$", line)
                if m_kv:
                    key = m_kv.group(1).strip().lower()
                    val = m_kv.group(2).strip()
                    if "landmark" in key:
                        current_forest["landmark"] = _strip_md(val)
                    elif "wildlife" in key:
                        current_forest["wildlife"] = _strip_md(val)
                    elif "palette" in key:
                        current_forest["visual_palette"] = _strip_md(val)
                    elif "storytelling role" in key:
                        current_forest["storytelling_role"] = _strip_md(val)
                    elif "existing stories" in key:
                        stories = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", val)
                        current_forest["existing_stories"] = [
                            {"title": title, "path": href} for title, href in stories
                        ]

        elif section == "characters":
            m_cast_hdr = re.match(r"^###\s+(.+?)\s+Cast\s*$", line)
            if m_cast_hdr:
                current_cast_forest_name = m_cast_hdr.group(1).strip()
                continue

            m_char = re.match(r"^####\s+`([^`]+)`\s+—\s+(.+?)\s+\*\((.+?)\)\*\s*$", line)
            if m_char:
                cid = m_char.group(1).strip()
                title = m_char.group(2).strip()
                tag = m_char.group(3).strip()
                is_published = "published" in tag.lower()
                # Infer forest from prefix or cast heading
                forest_slug = _infer_forest_slug(cid, current_cast_forest_name, forests)
                current_char = {
                    "id": cid,
                    "title": title,
                    "tag": tag,
                    "status": "published" if is_published else "new",
                    "forest_slug": forest_slug,
                    "names": {},
                    "role": "",
                    "good_habits": "",
                    "relatable_quirk": "",
                    "catchphrase": "",
                    "visual_description": "",
                    "voice_style": "",
                }
                characters.append(current_char)
                continue

            if current_char and line.startswith("- **"):
                m_kv = re.match(r"^-\s+\*\*(.+?):\*\*\s*(.+)$", line)
                if m_kv:
                    key = m_kv.group(1).strip().lower()
                    val = m_kv.group(2).strip()
                    if key == "names":
                        current_char["names"] = _parse_names(val)
                    elif key == "role":
                        current_char["role"] = _strip_md(val)
                    elif key == "good habits":
                        current_char["good_habits"] = _strip_md(val)
                    elif key == "relatable quirk":
                        current_char["relatable_quirk"] = _strip_md(val)
                    elif "catchphrase" in key:
                        current_char["catchphrase"] = _strip_md(val).strip('"')
                    elif key == "visual description":
                        current_char["visual_description"] = _strip_md(val)
                    elif key == "voice style":
                        current_char["voice_style"] = _strip_md(val)

        elif section == "habits":
            if line.startswith("|") and not line.startswith("| :---") and not line.startswith("| Good Habit"):
                cols = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cols) >= 4:
                    lead_ids = re.findall(r"`([^`]+)`", cols[1])
                    habits_matrix.append(
                        {
                            "habit": _strip_md(cols[0]),
                            "lead_characters": _strip_md(cols[1]),
                            "lead_ids": lead_ids,
                            "forest": _strip_md(cols[2]),
                            "story_ideas": _strip_md(cols[3]),
                        }
                    )

    return {
        "forests": forests,
        "characters": characters,
        "good_habits_matrix": habits_matrix,
    }


def _infer_forest_slug(char_id: str, cast_heading: str, forests: list[dict[str, Any]]) -> str:
    prefix_map = {
        "gir_": "gir-forest",
        "corbett_": "jim-corbett-kanha-meadows",
        "sundarbans_": "sundarbans",
        "kaziranga_": "kaziranga",
        "himalaya_": "himalayan-deodar-forest",
        "serengeti_": "serengeti-savanna",
        "amazon_": "amazon-rainforest",
        "bamboo_": "sichuan-bamboo-forest",
        "eucalyptus_": "eucalyptus-woods-daintree",
    }
    for prefix, slug in prefix_map.items():
        if char_id.startswith(prefix):
            return slug
    heading_slug = _slugify(cast_heading)
    for f in forests:
        if f["slug"] == heading_slug or heading_slug in f["slug"]:
            return f["slug"]
    return forests[0]["slug"] if forests else ""


def _parse_prompt_sheets(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")

    # Extract master formula block
    m_formula = re.search(r"## Master Nano Banana Prompt Formula & Guardrails.*?```text\n(.*?)```", text, re.S)
    master_formula = m_formula.group(1).strip() if m_formula else ""

    # Extract per-forest setting prompts and character table rows
    forest_prompts: dict[int, str] = {}
    char_prompts: dict[str, dict[str, str]] = {}

    current_forest_idx: int | None = None
    expecting_setting_quote = False

    for line in text.splitlines():
        m_fh = re.match(r"^###\s+(\d+)\.\s+", line)
        if m_fh:
            current_forest_idx = int(m_fh.group(1))
            expecting_setting_quote = False
            continue

        if line.strip().startswith("**Forest Setting & Style Prompt:**"):
            expecting_setting_quote = True
            continue

        if expecting_setting_quote and line.startswith("> "):
            if current_forest_idx is not None:
                forest_prompts[current_forest_idx] = _strip_md(line[2:].strip())
            expecting_setting_quote = False
            continue

        if line.startswith("| `"):
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cols) >= 6:
                cid = cols[0].strip("`").strip()
                char_prompts[cid] = {
                    "species_label": _strip_md(cols[1]),
                    "names_summary": _strip_md(cols[2]),
                    "traits_summary": _strip_md(cols[3]),
                    "signature_accessory": _strip_md(cols[4]),
                    "nano_banana_prompt": _strip_md(cols[5]),
                }

    return {
        "master_prompt_formula": master_formula,
        "negative_prompt": DEFAULT_NEGATIVE_PROMPT,
        "forest_prompts": forest_prompts,
        "char_prompts": char_prompts,
    }


def _compose_full_character_prompt(forest: dict[str, Any], char: dict[str, Any]) -> str:
    """Build a ready-to-paste Nano Banana prompt combining forest setting + character + guardrails."""
    parts = [
        f"Forest Setting ({forest['name']} — {forest['landmark']}): {forest['setting_prompt']}",
        f"Character ({char['id']} — {char['title']}): {char['nano_banana_prompt']}",
        f"Signature Accessory to Preserve: {char['signature_accessory']}",
        "Composition: 4:3 landscape children's picture-book framing with clear focal silhouette for mobile screens.",
        f"Negative Prompt (Avoid): {DEFAULT_NEGATIVE_PROMPT}.",
    ]
    return "\n\n".join(parts)


def load_world_data(
    *,
    world_bible_path: Path | None = None,
    prompt_sheets_path: Path | None = None,
) -> dict[str, Any]:
    """Load merged World Bible + Prompt Sheets dataset for CMS Studio & static admin page."""
    wb_path = world_bible_path or DEFAULT_WORLD_BIBLE
    ps_path = prompt_sheets_path or DEFAULT_PROMPT_SHEETS

    wb = _parse_world_bible(wb_path)
    ps = _parse_prompt_sheets(ps_path) if ps_path.exists() else {
        "master_prompt_formula": "",
        "negative_prompt": DEFAULT_NEGATIVE_PROMPT,
        "forest_prompts": {},
        "char_prompts": {},
    }

    forest_by_slug: dict[str, dict[str, Any]] = {}
    for f in wb["forests"]:
        f["setting_prompt"] = ps["forest_prompts"].get(f["index"], "")
        f["character_count"] = 0
        forest_by_slug[f["slug"]] = f

    merged_chars: list[dict[str, Any]] = []
    for c in wb["characters"]:
        forest = forest_by_slug.get(c["forest_slug"])
        pinfo = ps["char_prompts"].get(c["id"], {})
        if forest:
            forest["character_count"] += 1

        species = ""
        m_sp = re.search(r"\(([^)]+)\)", pinfo.get("species_label", ""))
        if m_sp:
            species = m_sp.group(1).strip()

        item: dict[str, Any] = {
            **c,
            "species": species or c["title"],
            "species_label": pinfo.get("species_label", c["title"]),
            "traits_summary": pinfo.get("traits_summary", c["good_habits"]),
            "signature_accessory": pinfo.get("signature_accessory", ""),
            "nano_banana_prompt": pinfo.get("nano_banana_prompt", c["visual_description"]),
            "forest_name": forest["name"] if forest else "",
            "forest_region": forest["region"] if forest else "",
            "forest_group": forest["group"] if forest else "india",
            "forest_landmark": forest["landmark"] if forest else "",
            "forest_tree_svg": forest["tree_svg"] if forest else "",
            "forest_setting_prompt": forest["setting_prompt"] if forest else "",
        }
        item["full_composed_prompt"] = (
            _compose_full_character_prompt(forest, item) if forest else item["nano_banana_prompt"]
        )
        # Ready-to-paste StoryKids bundle.json character block
        primary_name = c["names"].get("en") or c["names"].get("hi") or c["title"]
        item["bundle_character_json"] = {
            "name": f"{primary_name} ({c['title']})",
            "role": c["role"],
            "visual_description": c["visual_description"],
            "voice_style": c["voice_style"],
        }
        merged_chars.append(item)

    published_count = sum(1 for c in merged_chars if c["status"] == "published")
    return {
        "stats": {
            "forest_count": len(wb["forests"]),
            "india_forest_count": sum(1 for f in wb["forests"] if f["group"] == "india"),
            "world_forest_count": sum(1 for f in wb["forests"] if f["group"] == "world"),
            "character_count": len(merged_chars),
            "published_character_count": published_count,
            "new_character_count": len(merged_chars) - published_count,
            "story_starter_count": len(wb["good_habits_matrix"]),
        },
        "master_prompt_formula": ps["master_prompt_formula"],
        "negative_prompt": ps["negative_prompt"],
        "forests": wb["forests"],
        "characters": merged_chars,
        "good_habits_matrix": wb["good_habits_matrix"],
    }


def export_world_json(
    dest_path: Path,
    *,
    world_bible_path: Path | None = None,
    prompt_sheets_path: Path | None = None,
) -> dict[str, Any]:
    """Write structured world & character admin JSON to `dest_path`."""
    data = load_world_data(
        world_bible_path=world_bible_path,
        prompt_sheets_path=prompt_sheets_path,
    )
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    dest_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return data
