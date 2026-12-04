#!/usr/bin/env python3
"""Publishing calendar, inventory scanner, and metadata extractor for the studio."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any

# Allow importing sibling studio modules whether invoked as script or module
STUDIO_DIR = Path(__file__).resolve().parent
ROOT_DIR = STUDIO_DIR.parent
if str(STUDIO_DIR) not in sys.path:
    sys.path.insert(0, str(STUDIO_DIR))

from dashboard import write_dashboard  # noqa: E402
from qa_check import find_ffprobe, probe_video  # noqa: E402

DEFAULT_CALENDAR_PATH = ROOT_DIR / "channels" / "psicologia" / "publishing-calendar.json"
DEFAULT_DASHBOARD_PATH = ROOT_DIR / "channels" / "psicologia" / "calendario.html"
PROJECTS_DIR = ROOT_DIR / "projects"
RENDERS_DIR = ROOT_DIR / "renders"

STATUS_LABELS = {
    "draft_in_progress": "En producción",
    "ready": "Listo (sin fecha)",
    "scheduled_local": "Por subir (Agendado)",
    "uploaded_private": "Subido en Privado",
    "scheduled_youtube": "Programado en plataforma",
    "published": "Ya publicado",
}

PROTECTED_STATUSES = {"scheduled_local", "uploaded_private", "scheduled_youtube", "published"}
UPLOADED_STATUSES = {"uploaded_private", "scheduled_youtube", "published"}

DEFAULT_CADENCE = {
    "timezone": "-05:00",
    "long_weekdays": [1, 4],      # Tuesday, Friday (Monday=0 .. Sunday=6)
    "long_time": "18:00",
    "short_weekdays": [0, 2, 3, 5, 6],
    "short_time": "18:30",
    "bridge_offsets_hours": [0, 24, 72],
}


def rel_posix(path: Path | None) -> str | None:
    if path is None or not path.exists():
        return None
    return path.resolve().relative_to(ROOT_DIR.resolve()).as_posix()


def strip_md(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^\*\*|\*\*$", "", text).strip()
    text = re.sub(r"^`+|`+$", "", text).strip()
    text = re.sub(r"^\*+|\*+$", "", text).strip()
    for left, right in (("«", "»"), ('"', '"'), ("'", "'")):
        if len(text) >= 2 and text.startswith(left) and text.endswith(right):
            text = text[1:-1].strip()
    return text.strip()


def extract_fenced_after(md_text: str, heading_pattern: str) -> str | None:
    match = re.search(heading_pattern, md_text, flags=re.IGNORECASE | re.MULTILINE)
    if not match:
        return None
    tail = md_text[match.end():]
    fence = re.search(r"```(?:text|txt)?\s*\r?\n(.*?)\r?\n```", tail, flags=re.DOTALL)
    if not fence:
        return None
    return fence.group(1).strip()


def trim_tags_to_youtube_limit(raw_tags: list[str], max_chars: int = 490) -> list[str]:
    """Keep tags whose comma-joined length stays safely under YouTube's 500-char limit."""
    kept: list[str] = []
    total = 0
    for tag in raw_tags:
        clean = re.sub(r"\s+", " ", tag).strip().strip(",")
        if not clean or clean in kept:
            continue
        added = len(clean) + (1 if kept else 0)
        if total + added > max_chars:
            break
        kept.append(clean)
        total += added
    return kept


def parse_publishing_kit(kit_path: Path) -> dict[str, Any]:
    """Extract titles, SEO description, tags, pinned comment, and bridge offset from publishing-kit.md."""
    text = kit_path.read_text(encoding="utf-8")
    titles: list[str] = []

    # 1) Parse markdown table rows looking for Principal / Variante B / Variante C (skip headers)
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or all(set(c) <= set("-: ") for c in cells):
            continue
        role_low = cells[0].lower()
        if role_low in {"variante", "rol"} or "título" in cells[1].lower() or "canal / uso" in cells[1].lower():
            continue
        if "principal" in role_low or re.search(r"\bvariante\b", role_low):
            candidate = (
                cells[2]
                if (len(cells) >= 4 and ("shorts" in cells[1].lower() or "test" in cells[1].lower() or "video" in cells[1].lower()))
                else cells[1]
            )
            clean = strip_md(candidate)
            if clean and clean not in titles:
                titles.append(clean)

    # 2) Fallback/support for bulleted title format:
    #    - **Título Principal (...):**\n  `Title`
    if not titles:
        for m in re.finditer(
            r"^\s*[-*]\s+\*\*(?:T[ií]tulo\s+Principal|Variante\s+A/B)[^*]*\*\*\s*(?:\r?\n\s*|\s+)`([^`]+)`",
            text,
            flags=re.IGNORECASE | re.MULTILINE,
        ):
            clean = strip_md(m.group(1))
            if clean and clean not in titles:
                titles.append(clean)

    # 3) Fallback: Reel short title line
    if not titles:
        m = re.search(r"\*\*Título corto.*?\*\*[:\s]*`([^`]+)`", text, flags=re.IGNORECASE)
        if m:
            titles.append(strip_md(m.group(1)))

    description = extract_fenced_after(text, r"^#{2,3}\s+.*Descripci[oó]n\s+SEO.*$")
    raw_tags_block = extract_fenced_after(text, r"^#{2,3}\s+.*Etiquetas.*$")
    tags: list[str] = []
    if raw_tags_block:
        tags = trim_tags_to_youtube_limit([t for t in raw_tags_block.split(",")])

    pinned_comment = extract_fenced_after(text, r"^#{2,3}\s+.*Comentario\s+Fijado.*$")
    if not pinned_comment:
        m_sec = re.search(r"^#{2,3}\s+.*Comentario\s+Fijado.*$", text, flags=re.IGNORECASE | re.MULTILINE)
        if m_sec:
            tail_lines = text[m_sec.end():].splitlines()
            quote_lines: list[str] = []
            for ln in tail_lines:
                s = ln.strip()
                if not s and not quote_lines:
                    continue
                if s.startswith(">"):
                    q = re.sub(r"^>\s*", "", s)
                    q = re.sub(r"^\*\*Comentario fijado:\*\*\s*", "", q, flags=re.IGNORECASE)
                    quote_lines.append(q)
                elif quote_lines:
                    break
                elif s.startswith("#"):
                    break
            if quote_lines:
                pinned_comment = strip_md("\n".join(quote_lines).rstrip("."))

    reel_caption = None
    m_cap = re.search(r"^#{2,3}\s+.*Caption\s+corto.*$", text, flags=re.IGNORECASE | re.MULTILINE)
    if m_cap:
        cap_lines: list[str] = []
        for ln in text[m_cap.end():].splitlines():
            s = ln.strip()
            if not s and not cap_lines:
                continue
            if s.startswith(">"):
                cap_lines.append(re.sub(r"^>\s*", "", s))
            elif cap_lines:
                break
            elif s.startswith("#") or s.startswith("---"):
                break
        if cap_lines:
            reel_caption = "\n".join(cap_lines).strip()

    bridge_offset_hours: int | None = None
    bridge_hint: str | None = None
    m_role = re.search(r"\*\*Rol en la Trilogía.*?\*\*\s*(.+)$", text, flags=re.IGNORECASE | re.MULTILINE)
    if m_role:
        role_line = m_role.group(1)
        if re.search(r"D[ií]a\s*0", role_line, re.IGNORECASE):
            bridge_offset_hours = 0
            bridge_hint = "Día 0"
        else:
            m_hrs = re.search(r"\+(\d+)\s*h", role_line, re.IGNORECASE)
            if m_hrs:
                bridge_offset_hours = int(m_hrs.group(1))
                bridge_hint = f"+{bridge_offset_hours} h"

    return {
        "title": titles[0] if titles else None,
        "title_variants": titles,
        "description": description,
        "tags": tags,
        "pinned_comment": pinned_comment,
        "reel_caption": reel_caption,
        "bridge_offset_hours": bridge_offset_hours,
        "bridge_hint": bridge_hint,
        "metadata_source": "publishing-kit.md",
    }


def parse_storyboard_fallback(sb_path: Path, slug: str) -> dict[str, Any]:
    """Extract basic title/candidates from storyboard.md when publishing-kit.md is missing."""
    text = sb_path.read_text(encoding="utf-8")
    titles: list[str] = []
    in_titles = False
    for line in text.splitlines():
        if re.match(r"^##\s+T[ií]tulos", line, re.IGNORECASE):
            in_titles = True
            continue
        if in_titles and line.startswith("## "):
            break
        if in_titles:
            m = re.match(r"^\s*\d+\.\s+(.+)$", line)
            if m:
                titles.append(strip_md(m.group(1)))

    if not titles:
        m_h1 = re.match(r"^#\s+(?:Guion y Storyboard|Storyboard)\s*[—-]\s*(.+)$", text, re.MULTILINE)
        if m_h1:
            titles.append(strip_md(m_h1.group(1)))

    return {
        "title": titles[0] if titles else slug.replace("-", " ").title(),
        "title_variants": titles,
        "description": None,
        "tags": [],
        "pinned_comment": None,
        "reel_caption": None,
        "bridge_offset_hours": None,
        "bridge_hint": None,
        "metadata_source": "storyboard.md (parcial)",
    }


def pick_best_video(render_dir: Path, slug: str) -> Path | None:
    if not render_dir.exists():
        return None
    mp4s = sorted(p for p in render_dir.glob("*.mp4") if p.is_file())
    if not mp4s:
        return None

    # Prefer full/master renders over min1 previews or check clips
    preferred = [
        p for p in mp4s
        if not any(tok in p.stem.lower() for tok in ("-min1", "-check", "raw"))
    ]
    pool = preferred or mp4s
    for p in pool:
        if "completo" in p.stem.lower() or p.stem == slug:
            return p
    return pool[0]


def pick_best_srt(project_dir: Path) -> Path | None:
    for name in ("subtitles-completo.srt", "subtitles.srt"):
        cand = project_dir / name
        if cand.is_file():
            return cand
    srts = sorted(p for p in project_dir.glob("*.srt") if "min1" not in p.stem.lower())
    return srts[0] if srts else None


def detect_format(project_dir: Path, slug: str, is_reel: bool, media_info: dict[str, Any]) -> str:
    if is_reel or slug.endswith("-short"):
        return "short"
    w = media_info.get("width")
    h = media_info.get("height")
    if w and h:
        return "short" if h > w else "long"
    sb = project_dir / "storyboard.md"
    if sb.is_file():
        head = sb.read_text(encoding="utf-8")[:600]
        if "9:16" in head and "16:9" not in head:
            return "short"
    return "long"


def probe_media_summary(video_path: Path | None) -> dict[str, Any]:
    if not video_path or not video_path.exists():
        return {}
    size_mb = round(video_path.stat().st_size / (1024 * 1024), 2)
    info: dict[str, Any] = {"size_mb": size_mb}
    try:
        ffprobe_bin = find_ffprobe()
        meta = probe_video(ffprobe_bin, video_path)
        streams = meta.get("streams", [])
        fmt = meta.get("format", {})
        v = next((s for s in streams if s.get("codec_type") == "video"), {})
        info["duration_sec"] = round(float(fmt.get("duration") or 0.0), 2)
        if v.get("width") and v.get("height"):
            info["width"] = int(v["width"])
            info["height"] = int(v["height"])
    except Exception:
        pass
    return info


def scan_project_entry(
    item_id: str,
    slug: str,
    project_dir: Path,
    render_dir: Path,
    parent_id: str | None = None,
) -> dict[str, Any]:
    video_path = pick_best_video(render_dir, slug)
    media_info = probe_media_summary(video_path)
    fmt = detect_format(project_dir, slug, parent_id is not None, media_info)

    thumb_16x9_jpg = render_dir / "thumb-16x9.jpg"
    thumb_9x16_jpg = render_dir / "thumb-9x16.jpg"
    srt_path = pick_best_srt(project_dir)
    kit_path = project_dir / "publishing-kit.md"
    sb_path = project_dir / "storyboard.md"

    if kit_path.is_file():
        meta = parse_publishing_kit(kit_path)
    elif sb_path.is_file():
        meta = parse_storyboard_fallback(sb_path, slug)
    else:
        meta = {
            "title": slug.replace("-", " ").title(),
            "title_variants": [],
            "description": None,
            "tags": [],
            "pinned_comment": None,
            "bridge_offset_hours": None,
            "bridge_hint": None,
            "metadata_source": "none",
        }

    missing: list[str] = []
    if not video_path:
        missing.append("video_mp4")
    if fmt == "long" and not thumb_16x9_jpg.is_file():
        missing.append("thumb-16x9.jpg")
    if fmt == "short" and not (thumb_9x16_jpg.is_file() or thumb_16x9_jpg.is_file()):
        missing.append("thumb-9x16.jpg")
    if not kit_path.is_file():
        missing.append("publishing-kit.md")
    if not meta.get("description"):
        missing.append("seo_description")

    return {
        "id": item_id,
        "slug": slug,
        "parent_id": parent_id,
        "format": fmt,
        "title": meta["title"] or slug,
        "title_variants": meta["title_variants"],
        "description": meta["description"],
        "tags": meta["tags"],
        "pinned_comment": meta["pinned_comment"],
        "reel_caption": meta.get("reel_caption"),
        "bridge_offset_hours": meta["bridge_offset_hours"],
        "bridge_hint": meta["bridge_hint"],
        "metadata_source": meta["metadata_source"],
        "files": {
            "project_dir": rel_posix(project_dir),
            "render_dir": rel_posix(render_dir) if render_dir.exists() else None,
            "video_mp4": rel_posix(video_path),
            "thumb_16x9_jpg": rel_posix(thumb_16x9_jpg),
            "thumb_9x16_jpg": rel_posix(thumb_9x16_jpg),
            "srt": rel_posix(srt_path),
            "publishing_kit": rel_posix(kit_path),
        },
        "media": media_info,
        "missing": missing,
        "is_ready": len(missing) == 0,
    }


def discover_all_entries() -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    if not PROJECTS_DIR.exists():
        return entries

    for proj in sorted(PROJECTS_DIR.iterdir()):
        if not proj.is_dir() or proj.name.startswith("template-"):
            continue
        slug = proj.name
        entries.append(
            scan_project_entry(
                item_id=slug,
                slug=slug,
                project_dir=proj,
                render_dir=RENDERS_DIR / slug,
                parent_id=None,
            )
        )
        reels_dir = proj / "reels"
        if reels_dir.is_dir():
            for reel in sorted(reels_dir.iterdir()):
                if not reel.is_dir():
                    continue
                rslug = reel.name
                entries.append(
                    scan_project_entry(
                        item_id=f"{slug}/{rslug}",
                        slug=rslug,
                        project_dir=reel,
                        render_dir=RENDERS_DIR / slug / "reels" / rslug,
                        parent_id=slug,
                    )
                )
    return entries


def load_calendar(path: Path = DEFAULT_CALENDAR_PATH) -> dict[str, Any]:
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        data.setdefault("cadence", dict(DEFAULT_CADENCE))
        data.setdefault("items", [])
        return data
    return {
        "version": 1,
        "channel": "Psicología Faceless Studio",
        "timezone": DEFAULT_CADENCE["timezone"],
        "cadence": dict(DEFAULT_CADENCE),
        "updated_at": None,
        "items": [],
    }


def save_calendar(data: dict[str, Any], path: Path = DEFAULT_CALENDAR_PATH, dashboard_path: Path = DEFAULT_DASHBOARD_PATH) -> None:
    tz_offset = data.get("timezone") or "-05:00"
    now_iso = dt.datetime.now().replace(microsecond=0).isoformat() + tz_offset
    data["updated_at"] = now_iso
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    write_dashboard(data, dashboard_path)


def cmd_scan(calendar_path: Path, dashboard_path: Path) -> dict[str, Any]:
    cal = load_calendar(calendar_path)
    existing_by_id = {it["id"]: it for it in cal.get("items", [])}
    discovered = discover_all_entries()

    merged: list[dict[str, Any]] = []
    for fresh in discovered:
        prev = existing_by_id.get(fresh["id"], {})
        prev_status = prev.get("status", "draft_in_progress")
        if prev_status in PROTECTED_STATUSES:
            status = prev_status
        else:
            status = "ready" if fresh["is_ready"] else "draft_in_progress"

        prev_platforms = prev.get("platforms") or {}
        platforms = {
            k: {
                "done": bool((prev_platforms.get(k) or {}).get("done", False)),
                "url": str((prev_platforms.get(k) or {}).get("url", "")),
            }
            for k in ("youtube", "instagram", "tiktok")
        }
        if (prev.get("youtube") or {}).get("url") and not platforms["youtube"]["url"]:
            platforms["youtube"]["url"] = prev["youtube"]["url"]
            platforms["youtube"]["done"] = True

        item = {
            **fresh,
            "status": status,
            "scheduled_for": prev.get("scheduled_for"),
            "selected_title_variant": prev.get("selected_title_variant", 0),
            "platforms": platforms,
            "youtube": prev.get("youtube", {}),
            "notes": prev.get("notes", ""),
        }
        merged.append(item)

    cal["items"] = merged
    save_calendar(cal, calendar_path, dashboard_path)
    return cal


def parse_tz(tz_str: str) -> dt.timezone:
    m = re.match(r"^([+-])(\d{2}):(\d{2})$", tz_str.strip())
    if not m:
        return dt.timezone(dt.timedelta(hours=-5))
    sign = 1 if m.group(1) == "+" else -1
    return dt.timezone(dt.timedelta(hours=sign * int(m.group(2)), minutes=sign * int(m.group(3))))


def parse_hhmm(hhmm: str) -> tuple[int, int]:
    parts = hhmm.split(":")
    return int(parts[0]), int(parts[1])


def cmd_auto_plan(
    calendar_path: Path,
    dashboard_path: Path,
    start_date_str: str | None = None,
) -> list[dict[str, Any]]:
    cal = cmd_scan(calendar_path, dashboard_path)
    cadence = cal.get("cadence", DEFAULT_CADENCE)
    tz_str = cal.get("timezone", "-05:00")
    tz = parse_tz(tz_str)
    now = dt.datetime.now(tz)

    if start_date_str:
        start_day = dt.date.fromisoformat(start_date_str)
    else:
        start_day = (now + dt.timedelta(days=1)).date()

    items = cal["items"]
    by_id = {it["id"]: it for it in items}

    # Track occupied dates/slots to avoid stacking two videos at the exact same timestamp
    occupied_slots: set[str] = set()
    occupied_long_days: set[dt.date] = set()
    for it in items:
        sf = it.get("scheduled_for")
        if sf:
            occupied_slots.add(sf[:16])
            if it["format"] == "long":
                occupied_long_days.add(dt.date.fromisoformat(sf[:10]))

    def next_slot(after_day: dt.date, allowed_weekdays: list[int], hhmm: str, avoid_long_days: bool = False) -> dt.datetime:
        hour, minute = parse_hhmm(hhmm)
        cur = after_day
        for _ in range(180):
            if cur.weekday() in allowed_weekdays:
                if avoid_long_days and cur in occupied_long_days:
                    cur += dt.timedelta(days=1)
                    continue
                candidate = dt.datetime(cur.year, cur.month, cur.day, hour, minute, tzinfo=tz)
                key = candidate.isoformat()[:16]
                if key not in occupied_slots and candidate > now + dt.timedelta(minutes=30):
                    return candidate
            cur += dt.timedelta(days=1)
        raise RuntimeError("No free calendar slot found in the next 180 days.")

    planned: list[dict[str, Any]] = []

    # 1. Plan ready long-form videos first, plus any ready bridge Reels attached to them
    for it in items:
        if it["format"] == "long" and it["status"] == "ready" and not it.get("scheduled_for"):
            slot = next_slot(start_day, cadence.get("long_weekdays", [1, 4]), cadence.get("long_time", "18:00"), avoid_long_days=True)
            it["scheduled_for"] = slot.isoformat()
            it["status"] = "scheduled_local"
            occupied_slots.add(it["scheduled_for"][:16])
            occupied_long_days.add(slot.date())
            planned.append(it)

    # 2. Plan ready bridge Reels relative to their parent video's scheduled_for (or start_day)
    short_h, short_m = parse_hhmm(cadence.get("short_time", "18:30"))
    bridge_idx_by_parent: dict[str, int] = {}
    default_offsets = cadence.get("bridge_offsets_hours", [0, 24, 72])

    for it in items:
        if it["parent_id"] and it["status"] == "ready" and not it.get("scheduled_for"):
            parent = by_id.get(it["parent_id"])
            idx = bridge_idx_by_parent.get(it["parent_id"], 0)
            bridge_idx_by_parent[it["parent_id"]] = idx + 1

            offset_h = it.get("bridge_offset_hours")
            if offset_h is None:
                offset_h = default_offsets[min(idx, len(default_offsets) - 1)]

            if parent and parent.get("scheduled_for"):
                base_dt = dt.datetime.fromisoformat(parent["scheduled_for"])
                target_day = (base_dt + dt.timedelta(hours=offset_h)).date()
            else:
                target_day = start_day + dt.timedelta(hours=offset_h)

            candidate = dt.datetime(target_day.year, target_day.month, target_day.day, short_h, short_m, tzinfo=tz)
            while candidate.isoformat()[:16] in occupied_slots or candidate <= now + dt.timedelta(minutes=30):
                candidate += dt.timedelta(days=1)

            it["scheduled_for"] = candidate.isoformat()
            it["status"] = "scheduled_local"
            occupied_slots.add(it["scheduled_for"][:16])
            planned.append(it)

    # 3. Plan standalone ready Shorts
    for it in items:
        if it["format"] == "short" and not it["parent_id"] and it["status"] == "ready" and not it.get("scheduled_for"):
            slot = next_slot(start_day, cadence.get("short_weekdays", [0, 2, 3, 5, 6]), cadence.get("short_time", "18:30"))
            it["scheduled_for"] = slot.isoformat()
            it["status"] = "scheduled_local"
            occupied_slots.add(it["scheduled_for"][:16])
            planned.append(it)

    save_calendar(cal, calendar_path, dashboard_path)
    return planned


def cmd_set_item(
    calendar_path: Path,
    dashboard_path: Path,
    item_id: str,
    date_str: str | None,
    status: str | None,
    youtube_id: str | None,
    notes: str | None,
) -> dict[str, Any]:
    cal = load_calendar(calendar_path)
    tz_str = cal.get("timezone", "-05:00")
    target = next((it for it in cal["items"] if it["id"] == item_id), None)
    if not target:
        raise KeyError(f"Video id '{item_id}' not found. Run 'scan' first.")

    if date_str:
        # Accept YYYY-MM-DDTHH:MM or full ISO
        if re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$", date_str):
            date_str = f"{date_str}:00{tz_str}"
        elif re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$", date_str):
            date_str = f"{date_str}{tz_str}"
        target["scheduled_for"] = date_str
        if target["status"] == "ready" and not status:
            target["status"] = "scheduled_local"

    if status:
        if status not in STATUS_LABELS:
            raise ValueError(f"Invalid status '{status}'. Valid: {', '.join(STATUS_LABELS)}")
        target["status"] = status

    if youtube_id:
        target["youtube"] = {
            **(target.get("youtube") or {}),
            "video_id": youtube_id,
            "url": f"https://youtu.be/{youtube_id}",
        }
        if not status and target["status"] not in UPLOADED_STATUSES:
            target["status"] = "published"

    if notes is not None:
        target["notes"] = notes

    save_calendar(cal, calendar_path, dashboard_path)
    return target


def print_status_table(cal: dict[str, Any]) -> None:
    items = cal.get("items", [])
    if not items:
        print("No se encontraron proyectos en projects/.")
        return

    print(f"\nCanal: {cal.get('channel')} | Zona horaria: {cal.get('timezone')} | Total: {len(items)} videos\n")
    header = f"{'ID':<44} {'FMT':<6} {'ESTADO':<18} {'FECHA PROGRAMADA':<22} {'YT / FALTANTES'}"
    print(header)
    print("-" * len(header))

    ordered = sorted(items, key=lambda x: (x.get("scheduled_for") or "9999", x["id"]))
    for it in ordered:
        st_label = STATUS_LABELS.get(it["status"], it["status"])
        sf = (it.get("scheduled_for") or "—")[:16].replace("T", " ")
        yt = it.get("youtube") or {}
        if yt.get("video_id"):
            tail = f"https://youtu.be/{yt['video_id']}"
        elif it.get("missing"):
            tail = "Falta: " + ", ".join(it["missing"])
        else:
            tail = "Listo para subir"
        print(f"{it['id']:<44} {it['format']:<6} {st_label:<18} {sf:<22} {tail}")
    print(f"\nPanel visual actualizado: {rel_posix(DEFAULT_DASHBOARD_PATH)}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Gestor de calendario y estado de subida de videos.")
    p.add_argument("--calendar", type=Path, default=DEFAULT_CALENDAR_PATH)
    p.add_argument("--dashboard", type=Path, default=DEFAULT_DASHBOARD_PATH)

    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scan", help="Escanea projects/ y renders/, extrae metadatos y actualiza el calendario.")
    sub.add_parser("status", help="Muestra el estado de todos los videos (pendientes, agendados, subidos).")

    ap = sub.add_parser("auto-plan", help="Asigna fechas automáticamente a los videos listos sin fecha.")
    ap.add_argument("--start", help="Fecha inicial YYYY-MM-DD (por defecto mañana).")

    st = sub.add_parser("set", help="Modifica fecha, estado o ID de YouTube de un video.")
    st.add_argument("--id", required=True, help="ID del video (ej. experimento-milgram/milgram-reel-1-muro)")
    st.add_argument("--date", help="Fecha y hora YYYY-MM-DDTHH:MM (ej. 2026-12-02T18:30)")
    st.add_argument("--status", choices=list(STATUS_LABELS.keys()))
    st.add_argument("--youtube-id", help="Registrar manualmente un ID de video ya subido a YouTube")
    st.add_argument("--notes", help="Nota libre")

    sub.add_parser("build-dashboard", help="Regenera channels/psicologia/calendario.html")
    return p


def main() -> int:
    args = build_parser().parse_args()
    if args.cmd == "scan":
        cal = cmd_scan(args.calendar, args.dashboard)
        print_status_table(cal)
        return 0
    if args.cmd == "status":
        cal = load_calendar(args.calendar) if args.calendar.is_file() else cmd_scan(args.calendar, args.dashboard)
        print_status_table(cal)
        return 0
    if args.cmd == "auto-plan":
        planned = cmd_auto_plan(args.calendar, args.dashboard, args.start)
        print(f"Agendados automáticamente: {len(planned)} videos.")
        for it in planned:
            print(f"  - {it['id']} -> {it['scheduled_for']}")
        print_status_table(load_calendar(args.calendar))
        return 0
    if args.cmd == "set":
        item = cmd_set_item(args.calendar, args.dashboard, args.id, args.date, args.status, args.youtube_id, args.notes)
        print(f"Actualizado {item['id']}: status={item['status']} scheduled_for={item.get('scheduled_for')}")
        return 0
    if args.cmd == "build-dashboard":
        cal = load_calendar(args.calendar)
        save_calendar(cal, args.calendar, args.dashboard)
        print(f"Dashboard generado en {args.dashboard}")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
