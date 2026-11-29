#!/usr/bin/env python3
"""Unified voiceover and word-level timing generator (Gemini 3.8 TTS, Edge-TTS, Piper)."""

from __future__ import annotations

import argparse
import array
import asyncio
import base64
import difflib
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Any

# Allow running either as `python studio/tts.py` or `python -m studio.tts`
_STUDIO_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _STUDIO_DIR.parent
if str(_STUDIO_DIR) not in sys.path:
    sys.path.insert(0, str(_STUDIO_DIR))

from qa_check import find_ffprobe  # noqa: E402

DEFAULT_LEXICON_PATH = _STUDIO_DIR / "pronunciation.json"
GEMINI_INTERACTIONS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"

VOICE_PRESETS: dict[str, dict[str, str]] = {
    "psico-es-grave": {
        "voice": "es-MX-JorgeNeural",
        "gemini_voice": "Orus",
        "gemini_style": (
            "Deep, calm, authoritative documentary narrator in neutral Latin American Spanish. "
            "Speak smoothly and continuously without unnatural pauses mid-sentence, keep sentence "
            "transitions crisp, and pronounce English names naturally."
        ),
        "rate": "+2%",
        "pitch": "-2Hz",
        "description": "Deep, calm Spanish documentary & dark psychology narration",
    },
    "psico-es-narrador": {
        "voice": "es-ES-AlvaroNeural",
        "gemini_voice": "Charon",
        "gemini_style": (
            "Calm, authoritative investigative documentary narrator in neutral pan-Hispanic Spanish. "
            "Deliver phrases in a smooth, connected flow without robotic pauses between words, keep "
            "period pauses concise (~0.28s), and pronounce English names and places naturally."
        ),
        "rate": "+4%",
        "pitch": "-2Hz",
        "description": "Authoritative Spanish psychology documentary narrator",
    },
    "psico-es-femenina": {
        "voice": "es-MX-DaliaNeural",
        "gemini_voice": "Sulafat",
        "gemini_style": (
            "Warm, clear, empathetic behavioral psychology explainer in neutral Latin American Spanish, "
            "with fluid conversational pacing and natural English name pronunciation."
        ),
        "rate": "+2%",
        "pitch": "+0Hz",
        "description": "Clear, empathetic Latin American behavioral psychology voice",
    },
    "psico-es-col": {
        "voice": "es-CO-GonzaloNeural",
        "gemini_voice": "Iapetus",
        "gemini_style": (
            "Clear, engaging neutral Latin American Spanish narrator with continuous phrasing "
            "and natural English proper noun pronunciation."
        ),
        "rate": "+2%",
        "pitch": "-1Hz",
        "description": "Warm neutral Latin American Spanish narration",
    },
    "psico-en-doc": {
        "voice": "en-US-AndrewNeural",
        "gemini_voice": "Charon",
        "gemini_style": "Calm, authoritative documentary narrator in American English with smooth, crisp pacing.",
        "rate": "-2%",
        "pitch": "-2Hz",
        "description": "English faceless psychology documentary voice",
    },
    "psico-en-deep": {
        "voice": "en-US-ChristopherNeural",
        "gemini_voice": "Algenib",
        "gemini_style": "Deep, atmospheric dark psychology narrator in American English with measured tension.",
        "rate": "-4%",
        "pitch": "-3Hz",
        "description": "Deep English dark psychology & storytelling voice",
    },
}


def find_ffmpeg() -> str:
    """Resolve ffmpeg executable sibling to ffprobe or from PATH."""
    ffprobe_bin = Path(find_ffprobe())
    sibling = ffprobe_bin.with_name("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if sibling.exists():
        return str(sibling)
    return "ffmpeg"


def load_secret_from_env(var_name: str) -> str:
    """Load an API key from environment or .env files without printing or leaking its value."""
    direct = os.environ.get(var_name, "").strip()
    if direct:
        return direct

    candidates = [_REPO_ROOT / ".env", Path.cwd() / ".env", Path.home() / ".env"]
    for env_path in candidates:
        if not env_path.is_file():
            continue
        for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            if key.strip() == var_name:
                cleaned = val.strip().strip('"').strip("'")
                if cleaned:
                    return cleaned
    raise RuntimeError(
        f"{var_name} not found in environment or .env. Save {var_name}=... into .env before using --engine gemini."
    )


def load_lexicon(lexicon_path: Path | None) -> dict[str, str]:
    """Load display->phonetic word map for monolingual TTS engines (Edge/Piper)."""
    path = lexicon_path or DEFAULT_LEXICON_PATH
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {str(k): str(v) for k, v in data.items() if k and v}


def apply_pronunciation_lexicon(text: str, lexicon: dict[str, str]) -> tuple[str, dict[str, str]]:
    """Replace foreign proper nouns with Spanish phonetic spellings and return reverse map."""
    if not lexicon:
        return text, {}

    reverse_norm: dict[str, str] = {}
    spoken_text = text
    for original, phonetic in sorted(lexicon.items(), key=lambda kv: -len(kv[0])):
        pattern = re.compile(rf"\b{re.escape(original)}\b")
        if pattern.search(spoken_text):
            spoken_text = pattern.sub(phonetic, spoken_text)
            norm_key = re.sub(r"[^\wáéíóúüñÁÉÍÓÚÜÑ]", "", phonetic).lower()
            if norm_key:
                reverse_norm[norm_key] = original
    return spoken_text, reverse_norm


def restore_display_words(words: list[dict[str, Any]], reverse_norm: dict[str, str]) -> list[dict[str, Any]]:
    """Restore original display spelling (e.g. Uólas -> Wallace) while preserving punctuation."""
    if not reverse_norm:
        return words

    for entry in words:
        token = str(entry["word"])
        m = re.match(r"^([^\wáéíóúüñÁÉÍÓÚÜÑ]*)([\wáéíóúüñÁÉÍÓÚÜÑ]+)([^\wáéíóúüñÁÉÍÓÚÜÑ]*)$", token)
        if not m:
            continue
        prefix, core, suffix = m.groups()
        replacement = reverse_norm.get(core.lower())
        if replacement:
            entry["word"] = f"{prefix}{replacement}{suffix}"
    return words


def format_srt_timestamp(ms: int) -> str:
    """Convert milliseconds into HH:MM:SS,mmm SRT timestamp."""
    clamped = max(0, int(ms))
    hours, rem = divmod(clamped, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    seconds, millis = divmod(rem, 1_000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def build_phrase_cues(words: list[dict[str, Any]], max_words: int = 4) -> list[dict[str, Any]]:
    """Group word timings into readable subtitle cues for Shorts and Long-form."""
    cues: list[dict[str, Any]] = []
    if not words:
        return cues

    bucket: list[dict[str, Any]] = []
    for idx, word_entry in enumerate(words):
        bucket.append(word_entry)
        token = str(word_entry["word"])
        ends_clause = token.endswith((".", "?", "!", ",", ";", ":", "—", "…", "..."))
        next_gap_ms = 0
        if idx + 1 < len(words):
            next_gap_ms = words[idx + 1]["start_ms"] - word_entry["end_ms"]

        if ends_clause or len(bucket) >= max_words or next_gap_ms >= 220 or idx == len(words) - 1:
            cues.append(
                {
                    "index": len(cues) + 1,
                    "text": " ".join(str(item["word"]) for item in bucket),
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


def convert_audio_with_ffmpeg(src_path: Path, dst_path: Path) -> None:
    """Convert WAV/MP3 audio cleanly using FFmpeg."""
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    if src_path.resolve() == dst_path.resolve():
        return
    ffmpeg_bin = find_ffmpeg()
    ext = dst_path.suffix.lower()
    if ext == ".wav":
        cmd = [ffmpeg_bin, "-y", "-i", str(src_path), "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(dst_path)]
    else:
        cmd = [ffmpeg_bin, "-y", "-i", str(src_path), "-codec:a", "libmp3lame", "-b:a", "192k", str(dst_path)]
    subprocess.run(cmd, check=True, capture_output=True)


def trim_wav_pauses_and_sync_words(
    wav_path: Path,
    words: list[dict[str, Any]],
    max_word_gap_ms: int = 75,
    max_comma_gap_ms: int = 190,
    max_sentence_gap_ms: int = 310,
) -> list[dict[str, Any]]:
    """Trim dead silent gaps in 16-bit mono WAV while shifting word timestamps in exact lockstep."""
    if not words or len(words) < 2:
        return words

    with wave.open(str(wav_path), "rb") as wf:
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        raw_frames = wf.readframes(wf.getnframes())

    if n_channels != 1 or sampwidth != 2:
        return words

    samples = array.array("h")
    samples.frombytes(raw_frames)
    total_samples = len(samples)

    def ms_to_idx(ms_val: int) -> int:
        return max(0, min(total_samples, int(round(ms_val * framerate / 1000.0))))

    def rms_slice(a: int, b: int) -> float:
        if b <= a:
            return 0.0
        seg = samples[a:b]
        acc = sum(int(x) * int(x) for x in seg)
        return math.sqrt(acc / len(seg))

    # Identify quiet spans inside inter-word gaps that exceed natural pacing thresholds
    cuts: list[tuple[int, int]] = []
    guard_ms = 35
    silence_rms_ceiling = 380.0

    for i in range(len(words) - 1):
        curr_w = words[i]
        next_w = words[i + 1]
        gap_ms = next_w["start_ms"] - curr_w["end_ms"]
        token = str(curr_w["word"])

        if token.endswith((".", "?", "!", ":", ";")):
            target_gap = max_sentence_gap_ms
        elif token.endswith((",", "—", "…", "...")):
            target_gap = max_comma_gap_ms
        else:
            target_gap = max_word_gap_ms

        if gap_ms <= target_gap + 25:
            continue

        win_start = ms_to_idx(curr_w["end_ms"] + guard_ms)
        win_end = ms_to_idx(next_w["start_ms"] - guard_ms)
        if win_end <= win_start:
            continue

        # Scan 10ms frames inside [win_start, win_end] to find contiguous true silence
        step = max(1, framerate // 100)
        quiet_runs: list[tuple[int, int]] = []
        run_s: int | None = None
        pos = win_start
        while pos + step <= win_end:
            if rms_slice(pos, pos + step) <= silence_rms_ceiling:
                if run_s is None:
                    run_s = pos
            else:
                if run_s is not None:
                    quiet_runs.append((run_s, pos))
                    run_s = None
            pos += step
        if run_s is not None:
            quiet_runs.append((run_s, pos))

        if not quiet_runs:
            continue

        best_s, best_e = max(quiet_runs, key=lambda r: r[1] - r[0])
        quiet_ms = (best_e - best_s) * 1000.0 / framerate
        desired_cut_ms = min(gap_ms - target_gap, quiet_ms - 20.0)
        if desired_cut_ms < 25.0:
            continue

        cut_len = int(round(desired_cut_ms * framerate / 1000.0))
        mid = (best_s + best_e) // 2
        cut_a = max(best_s, mid - cut_len // 2)
        cut_b = min(best_e, cut_a + cut_len)
        if cut_b - cut_a >= step:
            cuts.append((cut_a, cut_b))

    if not cuts:
        return words

    # Rebuild PCM with 6ms linear crossfade around each splice and shift word timings
    fade_len = max(1, int(round(0.006 * framerate)))
    out_samples = array.array("h")
    cursor = 0
    shift_records: list[tuple[float, float]] = []  # (cut_end_ms_original, cut_duration_ms)

    for cut_a, cut_b in cuts:
        if cut_a <= cursor:
            continue
        out_samples.extend(samples[cursor:cut_a])
        if len(out_samples) >= fade_len and (cut_b + fade_len) <= total_samples:
            for k in range(fade_len):
                alpha = (k + 1) / (fade_len + 1)
                tail_idx = len(out_samples) - fade_len + k
                blended = int(round((1.0 - alpha) * out_samples[tail_idx] + alpha * samples[cut_b + k]))
                out_samples[tail_idx] = max(-32768, min(32767, blended))
            cursor = cut_b + fade_len
            removed_samples = (cut_b - cut_a) + fade_len
        else:
            cursor = cut_b
            removed_samples = cut_b - cut_a

        orig_ms = cut_b * 1000.0 / framerate
        removed_ms = removed_samples * 1000.0 / framerate
        shift_records.append((orig_ms, removed_ms))

    out_samples.extend(samples[cursor:])

    with wave.open(str(wav_path), "wb") as wf_out:
        wf_out.setnchannels(1)
        wf_out.setsampwidth(2)
        wf_out.setframerate(framerate)
        wf_out.writeframes(out_samples.tobytes())

    updated_words: list[dict[str, Any]] = []
    for entry in words:
        s_ms = float(entry["start_ms"])
        e_ms = float(entry["end_ms"])
        shift_s = sum(rem for orig, rem in shift_records if orig <= s_ms + 5.0)
        shift_e = sum(rem for orig, rem in shift_records if orig <= e_ms + 5.0)
        new_s = max(0, int(round(s_ms - shift_s)))
        new_e = max(new_s + 50, int(round(e_ms - shift_e)))
        updated_words.append(
            {
                "index": entry["index"],
                "word": entry["word"],
                "start_ms": new_s,
                "end_ms": new_e,
            }
        )
    return updated_words


def _gemini_post_json(api_key: str, payload: dict[str, Any]) -> dict[str, Any]:
    """POST JSON to Gemini Interactions API with automatic backoff on 429/503."""
    backoff_schedule = [4.0, 10.0, 22.0, 45.0]
    body_bytes = json.dumps(payload).encode("utf-8")

    for attempt in range(len(backoff_schedule) + 1):
        req = urllib.request.Request(
            GEMINI_INTERACTIONS_URL,
            data=body_bytes,
            headers={
                "x-goog-api-key": api_key,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            if exc.code in (429, 500, 502, 503, 504) and attempt < len(backoff_schedule):
                wait_s = backoff_schedule[attempt]
                print(
                    f"[tts:gemini] HTTP {exc.code} (attempt {attempt + 1}), retrying in {wait_s:.0f}s...",
                    file=sys.stderr,
                )
                time.sleep(wait_s)
                continue
            raise RuntimeError(f"Gemini API HTTP {exc.code}: {err_body[:500]}") from exc


def parse_offset_ms(offset_val: Any) -> int:
    """Parse Gemini offset strings such as '1.250s' or float seconds into milliseconds."""
    if offset_val is None:
        return 0
    if isinstance(offset_val, (int, float)):
        return max(0, int(round(float(offset_val) * 1000.0)))
    s = str(offset_val).strip()
    if s.endswith("s"):
        s = s[:-1]
    return max(0, int(round(float(s) * 1000.0)))


def align_words_to_script(stt_words: list[dict[str, Any]], script_text: str) -> list[dict[str, Any]]:
    """Align STT word timestamps onto exact script tokens so subtitles never contain STT typos."""
    script_tokens = [tok for tok in script_text.split() if tok]
    if not stt_words or not script_tokens:
        return stt_words

    def norm_tok(t: str) -> str:
        return re.sub(r"[^\wáéíóúüñ]", "", t.lower())

    stt_norm = [norm_tok(str(w["word"])) for w in stt_words]
    scr_norm = [norm_tok(t) for t in script_tokens]

    matcher = difflib.SequenceMatcher(a=stt_norm, b=scr_norm, autojunk=False)
    aligned: list[dict[str, Any]] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if j1 == j2:
            continue
        scr_slice = script_tokens[j1:j2]
        if tag == "equal" and (i2 - i1) == (j2 - j1):
            for stt_item, scr_tok in zip(stt_words[i1:i2], scr_slice):
                aligned.append(
                    {
                        "index": len(aligned),
                        "word": scr_tok,
                        "start_ms": int(stt_item["start_ms"]),
                        "end_ms": int(stt_item["end_ms"]),
                    }
                )
            continue

        # Map span [span_start, span_end] proportionally across scr_slice by character length
        if i1 < i2:
            span_start = int(stt_words[i1]["start_ms"])
            span_end = int(stt_words[i2 - 1]["end_ms"])
        elif aligned:
            span_start = int(aligned[-1]["end_ms"]) + 20
            span_end = span_start + 160 * len(scr_slice)
        else:
            span_start = 40
            span_end = 40 + 160 * len(scr_slice)

        span_dur = max(60 * len(scr_slice), span_end - span_start)
        weights = [max(1, len(tok)) for tok in scr_slice]
        total_w = sum(weights)
        cursor = float(span_start)
        for idx_s, (scr_tok, w) in enumerate(zip(scr_slice, weights)):
            part = span_dur * (w / total_w)
            s_ms = int(round(cursor))
            e_ms = span_end if idx_s == len(scr_slice) - 1 else max(s_ms + 50, int(round(cursor + part - 10)))
            aligned.append(
                {
                    "index": len(aligned),
                    "word": scr_tok,
                    "start_ms": s_ms,
                    "end_ms": max(s_ms + 50, e_ms),
                }
            )
            cursor += part

    return aligned


def fallback_proportional_words(text: str, duration_ms: int) -> list[dict[str, Any]]:
    """Fallback proportional word timings if transcription returns no word annotations."""
    tokens = [tok for tok in text.split() if tok]
    if not tokens:
        return []
    weights = [max(1, len(tok)) for tok in tokens]
    total_w = sum(weights)
    usable_ms = max(200, duration_ms - 80)
    cursor = 40.0
    words: list[dict[str, Any]] = []
    for idx, (tok, w) in enumerate(zip(tokens, weights)):
        span = usable_ms * (w / total_w)
        start_ms = int(round(cursor))
        end_ms = int(round(cursor + max(55.0, span - 15.0)))
        words.append({"index": idx, "word": tok, "start_ms": start_ms, "end_ms": end_ms})
        cursor += span
    return words


def synthesize_gemini_tts(
    text: str,
    voice: str,
    style: str,
    tts_model: str,
    out_audio: Path,
    trim_pauses: bool = True,
) -> list[dict[str, Any]]:
    """Synthesize fluid studio narration with Gemini 3.8 TTS + word timestamps via Gemini 3.5 Transcribe."""
    api_key = load_secret_from_env("GEMINI_API_KEY")
    out_audio.parent.mkdir(parents=True, exist_ok=True)

    tts_payload: dict[str, Any] = {
        "model": tts_model,
        "store": False,
        "input": [
            {
                "type": "user_input",
                "content": [
                    {
                        "type": "text",
                        "text": text,
                        "annotations": [
                            {
                                "type": "speech_metadata",
                                "style": style,
                            }
                        ],
                    }
                ],
            }
        ],
        "response_format": {"type": "audio"},
        "generation_config": {
            "speech_config": [{"voice": voice}],
        },
    }

    tts_res = _gemini_post_json(api_key, tts_payload)
    audio_b64: str | None = None
    for step in tts_res.get("steps", []):
        if step.get("type") == "model_output":
            for item in step.get("content", []):
                if item.get("type") == "audio" and item.get("data"):
                    audio_b64 = item["data"]

    if not audio_b64:
        raise RuntimeError("Gemini TTS response did not contain an output audio block.")

    wav_bytes = base64.b64decode(audio_b64)
    tmp_wav = out_audio.with_name(f"{out_audio.stem}.__gemini_tmp__.wav")
    tmp_wav.write_bytes(wav_bytes)

    try:
        # Request exact word-level timestamps using Gemini 3.5 Transcribe verbatim mode
        stt_payload: dict[str, Any] = {
            "model": "gemini-3.5-transcribe",
            "store": False,
            "input": [
                {
                    "type": "user_input",
                    "content": [
                        {
                            "type": "audio",
                            "data": audio_b64,
                            "mime_type": "audio/wav",
                        }
                    ],
                }
            ],
            "generation_config": {
                "transcription_config": {
                    "mode": {
                        "type": "verbatim",
                        "timestamp_granularities": ["word"],
                    }
                }
            },
        }
        stt_res = _gemini_post_json(api_key, stt_payload)
        words: list[dict[str, Any]] = []
        for step in stt_res.get("steps", []):
            if step.get("type") != "model_output":
                continue
            for item in step.get("content", []):
                for ann in item.get("annotations", []) or []:
                    if ann.get("type") != "word_info":
                        continue
                    w_text = str(ann.get("text", "")).strip()
                    if not w_text:
                        continue
                    s_ms = parse_offset_ms(ann.get("start_offset"))
                    e_ms = max(s_ms + 50, parse_offset_ms(ann.get("end_offset")))
                    words.append(
                        {
                            "index": len(words),
                            "word": w_text,
                            "start_ms": s_ms,
                            "end_ms": e_ms,
                        }
                    )

        if not words:
            dur_ms = int(round(probe_audio_duration(tmp_wav) * 1000.0))
            words = fallback_proportional_words(text, dur_ms)
        else:
            words = align_words_to_script(words, text)
            if trim_pauses:
                words = trim_wav_pauses_and_sync_words(tmp_wav, words)

        convert_audio_with_ffmpeg(tmp_wav, out_audio)
    finally:
        if tmp_wav.exists() and tmp_wav.resolve() != out_audio.resolve():
            tmp_wav.unlink(missing_ok=True)

    return words


async def synthesize_edge_tts(
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    out_audio: Path,
    lexicon_path: Path | None = None,
    trim_pauses: bool = True,
) -> list[dict[str, Any]]:
    """Synthesize MP3 audio via Edge-TTS with invisible phonetic lexicon + pause trimming."""
    import edge_tts

    lexicon = load_lexicon(lexicon_path)
    spoken_text, reverse_norm = apply_pronunciation_lexicon(text, lexicon)

    out_audio.parent.mkdir(parents=True, exist_ok=True)
    raw_mp3 = out_audio.with_name(f"{out_audio.stem}.__edge_raw__.mp3")

    communicate = edge_tts.Communicate(
        text=spoken_text,
        voice=voice,
        rate=rate,
        pitch=pitch,
        boundary="WordBoundary",
    )

    words: list[dict[str, Any]] = []
    try:
        with raw_mp3.open("wb") as audio_file:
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

        words = restore_display_words(words, reverse_norm)

        if trim_pauses and words:
            tmp_wav = out_audio.with_name(f"{out_audio.stem}.__edge_tmp__.wav")
            try:
                convert_audio_with_ffmpeg(raw_mp3, tmp_wav)
                words = trim_wav_pauses_and_sync_words(tmp_wav, words)
                convert_audio_with_ffmpeg(tmp_wav, out_audio)
            finally:
                tmp_wav.unlink(missing_ok=True)
        else:
            convert_audio_with_ffmpeg(raw_mp3, out_audio)
    finally:
        if raw_mp3.exists() and raw_mp3.resolve() != out_audio.resolve():
            raw_mp3.unlink(missing_ok=True)

    return words


def synthesize_piper_tts(text: str, model_path: Path, out_audio: Path) -> list[dict[str, Any]]:
    """Offline fallback synthesizer using installed piper-tts package."""
    from piper import PiperVoice

    if not model_path or not model_path.exists():
        raise FileNotFoundError(
            "Piper offline engine requires --piper-model pointing to a local .onnx voice file."
        )

    lexicon = load_lexicon(None)
    spoken_text, _ = apply_pronunciation_lexicon(text, lexicon)

    out_audio.parent.mkdir(parents=True, exist_ok=True)
    voice = PiperVoice.load(str(model_path))
    wav_path = out_audio if out_audio.suffix.lower() == ".wav" else out_audio.with_suffix(".wav")
    with wave.open(str(wav_path), "wb") as wav_file:
        voice.synthesize_wav(spoken_text, wav_file)

    if wav_path != out_audio:
        convert_audio_with_ffmpeg(wav_path, out_audio)
        wav_path.unlink(missing_ok=True)

    return []


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Generate psychology narration audio and word timings.")
    parser.add_argument("--text", default="", help="Narration text string.")
    parser.add_argument("--file", type=Path, default=None, help="Path to UTF-8 text script file.")
    parser.add_argument("--preset", default="psico-es-grave", help="Built-in voice preset name.")
    parser.add_argument("--voice", default="", help="Override voice ID (e.g. Charon for gemini, es-MX-JorgeNeural for edge).")
    parser.add_argument("--style", default="", help="Override Gemini speech_metadata style instructions.")
    parser.add_argument("--gemini-model", default="gemini-3.8-flash-tts", help="Gemini TTS model ID.")
    parser.add_argument("--rate", default="", help="Override Edge speech rate (e.g. +4%%).")
    parser.add_argument("--pitch", default="", help="Override Edge pitch (e.g. -2Hz).")
    parser.add_argument("--lexicon", type=Path, default=None, help="Custom pronunciation JSON path for Edge/Piper.")
    parser.add_argument("--no-trim-pauses", action="store_true", help="Disable automatic inter-word/sentence silence trimming.")
    parser.add_argument("--out-audio", type=Path, default=None, help="Output audio path (.mp3 or .wav).")
    parser.add_argument("--out-srt", type=Path, default=None, help="Optional output SRT subtitle path.")
    parser.add_argument("--out-timings", type=Path, default=None, help="Optional output word timings JSON path.")
    parser.add_argument("--max-cue-words", type=int, default=4, help="Max words per subtitle cue.")
    parser.add_argument(
        "--engine",
        choices=["auto", "gemini", "edge", "piper"],
        default="auto",
        help="TTS engine ('auto' uses Gemini 3.8 TTS when GEMINI_API_KEY is configured, else Edge-TTS).",
    )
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

    # Resolve engine: auto-detect GEMINI_API_KEY if --engine auto
    engine = args.engine
    if engine == "auto":
        try:
            load_secret_from_env("GEMINI_API_KEY")
            engine = "gemini"
        except RuntimeError:
            engine = "edge"

    trim_pauses = not args.no_trim_pauses

    if engine == "gemini":
        used_voice = args.voice or preset_cfg.get("gemini_voice", "Charon")
        used_style = args.style or preset_cfg.get(
            "gemini_style",
            "Calm, authoritative Spanish documentary narrator with smooth continuous flow and natural English name pronunciation.",
        )
        words = synthesize_gemini_tts(
            text=script_text,
            voice=used_voice,
            style=used_style,
            tts_model=args.gemini_model,
            out_audio=args.out_audio,
            trim_pauses=trim_pauses,
        )
        rate = "gemini-natural"
        pitch = "gemini-natural"
    elif engine == "edge":
        used_voice = args.voice or preset_cfg["voice"]
        rate = args.rate or preset_cfg["rate"]
        pitch = args.pitch or preset_cfg["pitch"]
        words = asyncio.run(
            synthesize_edge_tts(
                text=script_text,
                voice=used_voice,
                rate=rate,
                pitch=pitch,
                out_audio=args.out_audio,
                lexicon_path=args.lexicon,
                trim_pauses=trim_pauses,
            )
        )
    else:
        used_voice = "piper"
        rate = "1.0"
        pitch = "0Hz"
        words = synthesize_piper_tts(script_text, args.piper_model, args.out_audio)

    duration_sec = probe_audio_duration(args.out_audio)
    cues = build_phrase_cues(words, max_words=max(1, args.max_cue_words))

    if args.out_srt:
        args.out_srt.parent.mkdir(parents=True, exist_ok=True)
        args.out_srt.write_text(cues_to_srt(cues), encoding="utf-8")

    if args.out_timings:
        args.out_timings.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "engine": engine,
            "preset": args.preset,
            "voice": used_voice,
            "rate": rate,
            "pitch": pitch,
            "trim_pauses": trim_pauses,
            "duration_sec": duration_sec,
            "word_count": len(words),
            "cue_count": len(cues),
            "words": words,
            "cues": cues,
        }
        args.out_timings.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    result = {
        "ok": True,
        "engine": engine,
        "voice": used_voice,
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
