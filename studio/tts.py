#!/usr/bin/env python3
"""Unified voiceover and word-level timing generator (Edge-TTS primary, Piper optional)."""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

# Allow running either as `python studio/tts.py` or `python -m studio.tts`
_STUDIO_DIR = Path(__file__).resolve().parent
if str(_STUDIO_DIR) not in sys.path:
    sys.path.insert(0, str(_STUDIO_DIR))

from qa_check import find_ffprobe  # noqa: E402


VOICE_PRESETS: dict[str, dict[str, str]] = {
    "psico-es-grave": {
        "voice": "es-MX-JorgeNeural",
        "rate": "-4%",
        "pitch": "-3Hz",
        "description": "Deep, calm Spanish documentary & dark psychology narration",
    },
    "psico-es-narrador": {
        "voice": "es-ES-AlvaroNeural",
        "rate": "+0%",
        "pitch": "-2Hz",
        "description": "Authoritative European Spanish psychology explainer",
    },
    "psico-es-femenina": {
        "voice": "es-MX-DaliaNeural",
        "rate": "-2%",
        "pitch": "+0Hz",
        "description": "Clear, empathetic Latin American behavioral psychology voice",
    },
    "psico-es-col": {
        "voice": "es-CO-GonzaloNeural",
        "rate": "-2%",
        "pitch": "-2Hz",
        "description": "Warm neutral Latin American Spanish narration",
    },
    "psico-en-doc": {
        "voice": "en-US-AndrewNeural",
        "rate": "-3%",
        "pitch": "-2Hz",
        "description": "English faceless psychology documentary voice",
    },
    "psico-en-deep": {
        "voice": "en-US-ChristopherNeural",
        "rate": "-5%",
        "pitch": "-3Hz",
        "description": "Deep English dark psychology & storytelling voice",
    },
}


def format_srt_timestamp(ms: int) -> str:
    """Convert milliseconds into HH:MM:SS,mmm SRT timestamp."""
    clamped = max(0, int(ms))
    hours, rem = divmod(clamped, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    seconds, millis = divmod(rem, 1_000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def build_phrase_cues(words: list[dict[str, Any]], max_words: int = 4) -> list[dict[str, Any]]:
    """Group word timings into readable 1-4 word subtitle cues for Shorts and Long-form."""
    cues: list[dict[str, Any]] = []
    if not words:
        return cues

    bucket: list[dict[str, Any]] = []
    for idx, word_entry in enumerate(words):
        bucket.append(word_entry)
        token = word_entry["word"]
        ends_clause = token.endswith((".", "?", "!", ",", ";", ":", "—", "..."))
        next_gap_ms = 0
        if idx + 1 < len(words):
            next_gap_ms = words[idx + 1]["start_ms"] - word_entry["end_ms"]

        if ends_clause or len(bucket) >= max_words or next_gap_ms >= 220 or idx == len(words) - 1:
            cues.append(
                {
                    "index": len(cues) + 1,
                    "text": " ".join(item["word"] for item in bucket),
                    "start_ms": bucket[0]["start_ms"],
                    "end_ms": bucket[-1]["end_ms"],
                    "words": bucket,
                }
            )
            bucket = []

    return cues


def cues_to_srt(cues: list[dict[str, Any]]) -> str:
    """Serialize phrase cues to standard UTF-8 SRT subtitle text."""
    blocks: list[str] = []
    for cue in cues:
        start_ts = format_srt_timestamp(cue["start_ms"])
        end_ts = format_srt_timestamp(max(cue["end_ms"], cue["start_ms"] + 120))
        blocks.append(f"{cue['index']}\n{start_ts} --> {end_ts}\n{cue['text']}")
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def probe_audio_duration(audio_path: Path) -> float:
    """Determine exact audio duration in seconds via ffprobe."""
    ffprobe_bin = find_ffprobe()
    cmd = [
        ffprobe_bin,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        str(audio_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(proc.stdout)
    return round(float(data.get("format", {}).get("duration", 0.0)), 3)


async def synthesize_edge_tts(
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    out_audio: Path,
) -> list[dict[str, Any]]:
    """Synthesize MP3 audio and collect WordBoundary word timings using edge-tts."""
    import edge_tts

    out_audio.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        pitch=pitch,
        boundary="WordBoundary",
    )

    words: list[dict[str, Any]] = []
    with out_audio.open("wb") as audio_file:
        async for chunk in communicate.stream():
            chunk_type = chunk.get("type")
            if chunk_type == "audio":
                audio_file.write(chunk["data"])
            elif chunk_type in ("WordBoundary", "SentenceBoundary"):
                offset_ticks = int(chunk.get("offset", 0))
                duration_ticks = int(chunk.get("duration", 0))
                start_ms = round(offset_ticks / 10_000)
                end_ms = round((offset_ticks + duration_ticks) / 10_000)
                word_text = str(chunk.get("text", "")).strip()
                if word_text:
                    words.append(
                        {
                            "index": len(words),
                            "word": word_text,
                            "start_ms": start_ms,
                            "end_ms": max(end_ms, start_ms + 50),
                        }
                    )
    return words


def synthesize_piper_tts(text: str, model_path: Path, out_audio: Path) -> list[dict[str, Any]]:
    """Offline fallback synthesizer using installed piper-tts package."""
    from piper import PiperVoice

    if not model_path or not model_path.exists():
        raise FileNotFoundError(
            "Piper offline engine requires --piper-model pointing to a local .onnx voice file."
        )

    out_audio.parent.mkdir(parents=True, exist_ok=True)
    voice = PiperVoice.load(str(model_path))
    wav_path = out_audio if out_audio.suffix.lower() == ".wav" else out_audio.with_suffix(".wav")
    with wave.open(str(wav_path), "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)

    if wav_path != out_audio:
        ffmpeg_bin = Path(find_ffprobe()).with_name("ffmpeg.exe")
        if not ffmpeg_bin.exists():
            ffmpeg_bin = Path("ffmpeg")
        subprocess.run(
            [str(ffmpeg_bin), "-y", "-i", str(wav_path), "-codec:a", "libmp3lame", "-b:a", "192k", str(out_audio)],
            check=True,
            capture_output=True,
        )
        wav_path.unlink(missing_ok=True)

    return []


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Generate psychology narration audio and word timings.")
    parser.add_argument("--text", default="", help="Narration text string.")
    parser.add_argument("--file", type=Path, default=None, help="Path to UTF-8 text script file.")
    parser.add_argument("--preset", default="psico-es-grave", help="Built-in voice preset name.")
    parser.add_argument("--voice", default="", help="Override Edge-TTS voice id (e.g. es-MX-JorgeNeural).")
    parser.add_argument("--rate", default="", help="Override speech rate (e.g. -4%%, +5%%).")
    parser.add_argument("--pitch", default="", help="Override pitch (e.g. -3Hz, +2Hz).")
    parser.add_argument("--out-audio", type=Path, default=None, help="Output audio path (.mp3 or .wav).")
    parser.add_argument("--out-srt", type=Path, default=None, help="Optional output SRT subtitle path.")
    parser.add_argument("--out-timings", type=Path, default=None, help="Optional output word timings JSON path.")
    parser.add_argument("--max-cue-words", type=int, default=4, help="Max words per subtitle cue.")
    parser.add_argument("--engine", choices=["edge", "piper"], default="edge", help="TTS engine.")
    parser.add_argument("--piper-model", type=Path, default=None, help="Path to local .onnx model for piper.")
    parser.add_argument("--list-presets", action="store_true", help="List available voice presets and exit.")
    args = parser.parse_args()

    if args.list_presets:
        print(json.dumps(VOICE_PRESETS, ensure_ascii=False, indent=2))
        return 0

    if not args.out_audio:
        parser.error("--out-audio is required unless --list-presets is passed.")

    if args.file:
        script_text = args.file.read_text(encoding="utf-8").strip()
    elif args.text:
        script_text = args.text.strip()
    else:
        parser.error("Either --text or --file must be provided.")

    if not script_text:
        parser.error("Input script text is empty.")

    preset_cfg = VOICE_PRESETS.get(args.preset)
    if args.preset and not preset_cfg and not args.voice:
        parser.error(f"Unknown preset '{args.preset}'. Run --list-presets to inspect available options.")

    preset_cfg = preset_cfg or VOICE_PRESETS["psico-es-grave"]
    voice = args.voice or preset_cfg["voice"]
    rate = args.rate or preset_cfg["rate"]
    pitch = args.pitch or preset_cfg["pitch"]

    if args.engine == "edge":
        words = asyncio.run(synthesize_edge_tts(script_text, voice, rate, pitch, args.out_audio))
    else:
        words = synthesize_piper_tts(script_text, args.piper_model, args.out_audio)

    duration_sec = probe_audio_duration(args.out_audio)
    cues = build_phrase_cues(words, max_words=max(1, args.max_cue_words))

    if args.out_srt:
        args.out_srt.parent.mkdir(parents=True, exist_ok=True)
        args.out_srt.write_text(cues_to_srt(cues), encoding="utf-8")

    if args.out_timings:
        args.out_timings.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "engine": args.engine,
            "preset": args.preset,
            "voice": voice,
            "rate": rate,
            "pitch": pitch,
            "duration_sec": duration_sec,
            "word_count": len(words),
            "cue_count": len(cues),
            "words": words,
            "cues": cues,
        }
        args.out_timings.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    result = {
        "ok": True,
        "engine": args.engine,
        "voice": voice,
        "audio": str(args.out_audio).replace("\\", "/"),
        "srt": str(args.out_srt).replace("\\", "/") if args.out_srt else None,
        "timings": str(args.out_timings).replace("\\", "/") if args.out_timings else None,
        "duration_sec": duration_sec,
        "word_count": len(words),
        "cue_count": len(cues),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
