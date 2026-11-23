#!/usr/bin/env python3
"""Automated quality gate for rendered MP4 videos using ffprobe."""

from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


FORMAT_DIMENSIONS: dict[str, tuple[int, int]] = {
    "short": (1080, 1920),
    "long": (1920, 1080),
}

ALLOWED_VIDEO_CODECS = {"h264", "hevc", "h265"}
ALLOWED_AUDIO_CODECS = {"aac", "mp3", "opus", "flac", "pcm_s16le"}


def find_ffprobe() -> str:
    """Resolve ffprobe executable path across PATH and WinGet install locations."""
    found = shutil.which("ffprobe")
    if found:
        return found

    local_app_data = os.environ.get("LOCALAPPDATA", "")
    candidates = []
    if local_app_data:
        candidates.append(
            os.path.join(local_app_data, "Microsoft", "WinGet", "Links", "ffprobe.exe")
        )
        pattern = os.path.join(
            local_app_data,
            "Microsoft",
            "WinGet",
            "Packages",
            "*FFmpeg*",
            "**",
            "ffprobe.exe",
        )
        candidates.extend(glob.glob(pattern, recursive=True))

    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate

    raise FileNotFoundError(
        "ffprobe executable not found in PATH or WinGet installation directories."
    )


def parse_fraction(rate_str: str | None) -> float:
    """Parse an ffprobe rational string such as '30000/1001' or '30/1'."""
    if not rate_str or rate_str == "0/0":
        return 0.0
    if "/" in rate_str:
        num_s, den_s = rate_str.split("/", 1)
        num = float(num_s)
        den = float(den_s)
        return num / den if den else 0.0
    return float(rate_str)


def probe_video(ffprobe_bin: str, video_path: Path) -> dict[str, Any]:
    """Run ffprobe and return parsed JSON metadata."""
    cmd = [
        ffprobe_bin,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed (exit {proc.returncode}): {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def validate_video(
    video_path: Path,
    fmt: str,
    width: int | None,
    height: int | None,
    min_fps: float,
    min_sec: float | None,
    max_sec: float | None,
    allow_silent: bool,
) -> tuple[bool, list[str], dict[str, Any]]:
    """Validate rendered video streams, dimensions, duration, and audio."""
    errors: list[str] = []
    summary: dict[str, Any] = {"file": str(video_path)}

    if not video_path.exists():
        return False, [f"File does not exist: {video_path}"], summary

    size_bytes = video_path.stat().st_size
    summary["size_bytes"] = size_bytes
    if size_bytes == 0:
        errors.append("File size is 0 bytes.")
        return False, errors, summary

    ffprobe_bin = find_ffprobe()
    meta = probe_video(ffprobe_bin, video_path)
    streams = meta.get("streams", [])
    fmt_info = meta.get("format", {})

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    duration = float(fmt_info.get("duration") or 0.0)
    summary["duration_sec"] = round(duration, 3)
    if duration <= 0.0:
        errors.append(f"Invalid video duration: {duration}s")
    if min_sec is not None and duration < min_sec:
        errors.append(f"Duration {duration:.2f}s is shorter than --min-sec {min_sec:.2f}s")
    if max_sec is not None and duration > max_sec:
        errors.append(f"Duration {duration:.2f}s exceeds --max-sec {max_sec:.2f}s")

    expected_dims = FORMAT_DIMENSIONS.get(fmt)
    if fmt == "custom" and (width is not None or height is not None):
        expected_dims = (width or 0, height or 0)

    if not video_stream:
        errors.append("Missing video stream.")
    else:
        v_codec = (video_stream.get("codec_name") or "").lower()
        v_width = int(video_stream.get("width") or 0)
        v_height = int(video_stream.get("height") or 0)
        fps = parse_fraction(
            video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate")
        )
        summary.update(
            {
                "video_codec": v_codec,
                "width": v_width,
                "height": v_height,
                "fps": round(fps, 2),
            }
        )
        if v_codec not in ALLOWED_VIDEO_CODECS:
            errors.append(f"Unsupported video codec '{v_codec}'; expected one of {sorted(ALLOWED_VIDEO_CODECS)}")
        if fps < min_fps:
            errors.append(f"FPS {fps:.2f} is below minimum {min_fps:.2f}")
        if expected_dims:
            exp_w, exp_h = expected_dims
            if exp_w and v_width != exp_w:
                errors.append(f"Width {v_width}px != expected {exp_w}px for format '{fmt}'")
            if exp_h and v_height != exp_h:
                errors.append(f"Height {v_height}px != expected {exp_h}px for format '{fmt}'")

    if not audio_stream:
        if not allow_silent:
            errors.append("Missing audio stream (pass --allow-silent only for silent templates).")
    else:
        a_codec = (audio_stream.get("codec_name") or "").lower()
        sample_rate = int(audio_stream.get("sample_rate") or 0)
        summary.update({"audio_codec": a_codec, "sample_rate": sample_rate})
        if a_codec not in ALLOWED_AUDIO_CODECS:
            errors.append(f"Unsupported audio codec '{a_codec}'; expected one of {sorted(ALLOWED_AUDIO_CODECS)}")
        if sample_rate < 24000:
            errors.append(f"Audio sample rate {sample_rate} Hz is below 24000 Hz minimum")

    return len(errors) == 0, errors, summary


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Validate rendered MP4 quality with ffprobe.")
    parser.add_argument("video", type=Path, help="Path to rendered MP4 file.")
    parser.add_argument(
        "--format",
        choices=["short", "long", "custom"],
        default="custom",
        help="Target aspect format: short (1080x1920), long (1920x1080), or custom.",
    )
    parser.add_argument("--width", type=int, default=None, help="Expected width when --format custom.")
    parser.add_argument("--height", type=int, default=None, help="Expected height when --format custom.")
    parser.add_argument("--min-fps", type=float, default=24.0, help="Minimum required frame rate.")
    parser.add_argument("--min-sec", type=float, default=None, help="Minimum duration in seconds.")
    parser.add_argument("--max-sec", type=float, default=None, help="Maximum duration in seconds.")
    parser.add_argument("--allow-silent", action="store_true", help="Allow missing audio stream.")
    parser.add_argument("--json", action="store_true", help="Print output as JSON.")
    args = parser.parse_args()

    try:
        ok, errors, summary = validate_video(
            video_path=args.video,
            fmt=args.format,
            width=args.width,
            height=args.height,
            min_fps=args.min_fps,
            min_sec=args.min_sec,
            max_sec=args.max_sec,
            allow_silent=args.allow_silent,
        )
    except Exception as exc:
        if args.json:
            print(json.dumps({"ok": False, "errors": [str(exc)]}, ensure_ascii=False, indent=2))
        else:
            print(f"FAIL | {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "errors": errors}, ensure_ascii=False, indent=2))
    else:
        if ok:
            size_mb = summary["size_bytes"] / (1024 * 1024)
            audio_desc = (
                f"{summary.get('audio_codec')} {summary.get('sample_rate')}Hz"
                if "audio_codec" in summary
                else "silent"
            )
            print(
                f"PASS | {summary.get('width')}x{summary.get('height')} | "
                f"{summary.get('fps')} fps | {summary.get('video_codec')} | "
                f"{audio_desc} | {summary.get('duration_sec')}s | {size_mb:.2f} MB"
            )
        else:
            print(f"FAIL | {args.video}")
            for err in errors:
                print(f"  - {err}")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
