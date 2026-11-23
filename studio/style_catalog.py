#!/usr/bin/env python3
"""Unified catalog browser for custom Psychology styles and Lemo-Opuscar styles."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parent.parent
CUSTOM_STYLES_DIR = ROOT_DIR / "styles"
LEMO_STYLES_DIR = ROOT_DIR / "vendor" / "lemo-opuscar" / "styles"


def extract_markdown_meta(style_md: Path) -> tuple[str, str, str]:
    """Extract title, optional category tag, and snippet from a STYLE.md file."""
    text = style_md.read_text(encoding="utf-8", errors="replace")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    title = style_md.parent.name
    category = "Psychology / Custom"
    snippet_parts: list[str] = []

    for line in lines[:25]:
        if line.startswith("# ") and title == style_md.parent.name:
            title = line[2:].split("—")[0].split("- Style Prompt")[0].strip()
            continue
        cat_match = re.match(r"^(?:\*\*)?Categor[ií]a(?:\*\*)?:\s*(.+)$", line, re.IGNORECASE)
        if cat_match:
            category = cat_match.group(1).strip()
            continue
        if not line.startswith("#"):
            snippet_parts.append(line.lstrip("> ").strip())

    return title, category, " ".join(snippet_parts[:3])


def collect_custom_styles() -> list[dict[str, Any]]:
    """Collect user-created styles from styles/*/STYLE.md."""
    entries: list[dict[str, Any]] = []
    if not CUSTOM_STYLES_DIR.exists():
        return entries

    for style_md in sorted(CUSTOM_STYLES_DIR.glob("*/STYLE.md")):
        slug = style_md.parent.name
        meta_json = style_md.parent / "style.json"
        title, category, snippet = extract_markdown_meta(style_md)
        uses: list[str] = ["Psychology 16:9", "Psychology 9:16"]

        if meta_json.exists():
            try:
                data = json.loads(meta_json.read_text(encoding="utf-8"))
                title = data.get("en") or data.get("name") or title
                category = data.get("category_en") or data.get("category") or category
                if isinstance(data.get("uses"), list):
                    uses = [str(u) for u in data["uses"]]
            except json.JSONDecodeError:
                pass

        entries.append(
            {
                "slug": slug,
                "name": title,
                "source": "custom",
                "category": category,
                "uses": uses,
                "path": str(style_md.relative_to(ROOT_DIR)).replace("\\", "/"),
                "search_blob": f"{slug} {title} {category} {' '.join(uses)} {snippet}".lower(),
            }
        )
    return entries


def collect_lemo_styles() -> list[dict[str, Any]]:
    """Collect upstream Lemo-Opuscar styles from vendor/lemo-opuscar/styles/*/STYLE.md."""
    entries: list[dict[str, Any]] = []
    if not LEMO_STYLES_DIR.exists():
        return entries

    for style_md in sorted(LEMO_STYLES_DIR.glob("*/STYLE.md")):
        slug = style_md.parent.name
        meta_json = style_md.parent / "style.json"
        name = slug
        category = "Lemo-Opuscar"
        uses: list[str] = []
        line_desc = ""

        if meta_json.exists():
            try:
                data = json.loads(meta_json.read_text(encoding="utf-8"))
                name = data.get("en") or name
                category = data.get("category_en") or category
                uses = [str(u) for u in data.get("uses", [])]
                line_desc = data.get("line") or ""
            except json.JSONDecodeError:
                pass

        if name == slug:
            title, _, snippet = extract_markdown_meta(style_md)
            name = title
            if not line_desc:
                line_desc = snippet

        entries.append(
            {
                "slug": slug,
                "name": name,
                "source": "lemo-opuscar",
                "category": category,
                "uses": uses,
                "path": str(style_md.relative_to(ROOT_DIR)).replace("\\", "/"),
                "search_blob": f"{slug} {name} {category} {' '.join(uses)} {line_desc}".lower(),
            }
        )
    return entries


def format_table(entries: list[dict[str, Any]]) -> str:
    """Render compact, readable ASCII/UTF-8 table output."""
    if not entries:
        return "No matching styles found."

    headers = ("SOURCE", "SLUG", "NAME", "CATEGORY", "PATH")
    rows = [
        (e["source"], e["slug"], e["name"], e["category"], e["path"])
        for e in entries
    ]
    widths = [
        max(len(headers[i]), *(len(r[i]) for r in rows))
        for i in range(len(headers))
    ]

    def fmt_row(vals: tuple[str, ...]) -> str:
        return " | ".join(vals[i].ljust(widths[i]) for i in range(len(headers)))

    sep = "-+-".join("-" * w for w in widths)
    lines = [fmt_row(headers), sep]
    lines.extend(fmt_row(r) for r in rows)
    lines.append(f"\nTotal: {len(entries)} styles")
    return "\n".join(lines)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="List and search studio & Lemo-Opuscar styles.")
    parser.add_argument("--search", default="", help="Filter by keyword (case-insensitive).")
    parser.add_argument("--custom-only", action="store_true", help="Show only custom styles in styles/.")
    parser.add_argument(
        "--format",
        choices=["table", "json"],
        default="table",
        help="Output format.",
    )
    args = parser.parse_args()

    entries = collect_custom_styles()
    if not args.custom_only:
        entries.extend(collect_lemo_styles())

    if args.search:
        needle = args.search.strip().lower()
        entries = [e for e in entries if needle in e["search_blob"]]

    cleaned = [{k: v for k, v in e.items() if k != "search_blob"} for e in entries]

    if args.format == "json":
        print(json.dumps(cleaned, ensure_ascii=False, indent=2))
    else:
        print(format_table(cleaned))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
