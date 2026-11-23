#!/usr/bin/env python3
"""Generate static HyperFrames captions.html sub-compositions from studio/tts.py timings.json."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from typing import Any


THEMES: dict[str, dict[str, str]] = {
    "clinical": {
        "bg": "rgba(17, 20, 24, 0.92)",
        "border": "border-top: 3px solid #E09F3E;",
        "shadow": "0 10px 28px rgba(0, 0, 0, 0.45)",
        "ink": "#F4F1EA",
        "active": "#E09F3E",
        "radius": "10px",
    },
    "noir": {
        "bg": "rgba(14, 16, 22, 0.90)",
        "border": "border: 1px solid rgba(212, 163, 89, 0.42);",
        "shadow": "0 12px 32px rgba(0, 0, 0, 0.45)",
        "ink": "#F2EFE9",
        "active": "#D4A359",
        "radius": "16px",
    },
    "whiteboard": {
        "bg": "rgba(28, 30, 33, 0.94)",
        "border": "border: 2px solid #1C1E21;",
        "shadow": "5px 5px 0 #2B59C3",
        "ink": "#F7F4EC",
        "active": "#F4B942",
        "radius": "14px",
    },
}

FORMATS: dict[str, dict[str, Any]] = {
    "long": {
        "width": 1920,
        "height": 1080,
        "stage": "left: 160px; top: 912px; width: 1600px; height: 108px;",
        "pill_max": "1560px",
        "pill_pad": "16px 36px",
        "font_size": "38px",
        "font_weight": "700",
    },
    "short": {
        "width": 1080,
        "height": 1920,
        "stage": "left: 120px; top: 1052px; width: 660px; height: 176px;",
        "pill_max": "650px",
        "pill_pad": "16px 24px",
        "font_size": "42px",
        "font_weight": "800",
    },
}


def build_captions_html(
    timings_path: Path,
    duration: float,
    fmt: str,
    offset: float,
    theme: str,
) -> str:
    """Build deterministic static captions.html string from timings.json."""
    data = json.loads(timings_path.read_text(encoding="utf-8"))
    cues = data.get("cues", [])
    fmt_cfg = FORMATS[fmt]
    thm_cfg = THEMES[theme]

    groups_html: list[str] = []
    cues_js: list[dict[str, Any]] = []

    for idx, cue in enumerate(cues):
        cap_id = f"cap-{cue['index']}"
        spans = "".join(
            f'<span id="w-{w["index"]}" class="cap-word">{html.escape(str(w["word"]))}</span>'
            for w in cue["words"]
        )
        groups_html.append(
            f'      <div id="{cap_id}" class="cap-group"><div class="cap-pill">{spans}</div></div>'
        )
        start_s = cue["start_ms"] / 1000.0
        end_s = cue["end_ms"] / 1000.0
        if idx + 1 < len(cues):
            next_s = cues[idx + 1]["start_ms"] / 1000.0
            end_s = min(end_s + 0.18, next_s - 0.015)
        else:
            end_s = min(end_s + 0.35, max(start_s + 0.25, duration - offset - 0.05))
        end_s = max(end_s, start_s + 0.14)

        w_tuples = [
            [w["index"], round(w["start_ms"] / 1000.0, 3), round(w["end_ms"] / 1000.0, 3)]
            for w in cue["words"]
        ]
        cues_js.append(
            {"id": f"#{cap_id}", "s": round(start_s, 3), "e": round(end_s, 3), "w": w_tuples}
        )

    return f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      font-family: "Inter", sans-serif;
      pointer-events: none;
    }}
    .cap-stage {{
      position: absolute;
      {fmt_cfg["stage"]}
    }}
    .cap-group {{
      position: absolute;
      inset: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      visibility: hidden;
      opacity: 0;
    }}
    .cap-pill {{
      background: {thm_cfg["bg"]};
      {thm_cfg["border"]}
      border-radius: {thm_cfg["radius"]};
      padding: {fmt_cfg["pill_pad"]};
      text-align: center;
      line-height: 1.22;
      box-shadow: {thm_cfg["shadow"]};
      max-width: {fmt_cfg["pill_max"]};
    }}
    .cap-word {{
      display: inline-block;
      margin: 0 6px;
      font-family: "Inter", sans-serif;
      font-size: {fmt_cfg["font_size"]};
      font-weight: {fmt_cfg["font_weight"]};
      color: {thm_cfg["ink"]};
      letter-spacing: -0.01em;
    }}
  </style>

  <div id="root" data-composition-id="captions" data-width="{fmt_cfg["width"]}" data-height="{fmt_cfg["height"]}">
    <div id="cap-stage-clip" class="clip cap-stage" data-start="0" data-duration="{duration}" data-track-index="0">
{chr(10).join(groups_html)}
    </div>
  </div>

  <script>
    const OFFSET = {offset};
    const cues = {json.dumps(cues_js, ensure_ascii=False)};

    const tl = gsap.timeline({{ paused: true }});
    for (const cue of cues) {{
      const start = Math.max(0.05, cue.s + OFFSET);
      const end = cue.e + OFFSET;
      tl.set(cue.id, {{ visibility: "visible", opacity: 0 }}, start - 0.03);
      tl.fromTo(
        cue.id,
        {{ opacity: 0, y: 8 }},
        {{ opacity: 1, y: 0, duration: 0.08, ease: "power2.out" }},
        start
      );
      for (const [wIdx, ws, we] of cue.w) {{
        const wSel = `#w-${{wIdx}}`;
        tl.set(wSel, {{ color: "{thm_cfg["active"]}" }}, ws + OFFSET);
        tl.set(wSel, {{ color: "{thm_cfg["ink"]}" }}, we + OFFSET);
      }}
      tl.to(cue.id, {{ opacity: 0, duration: 0.08, ease: "power2.in" }}, end - 0.08);
      tl.set(cue.id, {{ opacity: 0, visibility: "hidden" }}, end);
    }}

    window.__timelines = window.__timelines || {{}};
    window.__timelines["captions"] = tl;
  </script>
</template>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build HyperFrames captions.html from timings.json.")
    parser.add_argument("--timings", type=Path, required=True, help="Path to timings.json.")
    parser.add_argument("--out", type=Path, required=True, help="Output captions.html path.")
    parser.add_argument("--duration", type=float, required=True, help="Root composition duration (seconds).")
    parser.add_argument("--format", choices=["long", "short"], default="long", help="Video aspect format.")
    parser.add_argument("--offset", type=float, default=0.2, help="Audio start offset in seconds.")
    parser.add_argument("--theme", choices=sorted(THEMES), default="clinical", help="Visual theme preset.")
    args = parser.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    rendered = build_captions_html(
        timings_path=args.timings,
        duration=round(args.duration, 2),
        fmt=args.format,
        offset=args.offset,
        theme=args.theme,
    )
    args.out.write_text(rendered, encoding="utf-8")
    print(f"Wrote {args.out} ({args.format}, theme={args.theme}, duration={args.duration})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
