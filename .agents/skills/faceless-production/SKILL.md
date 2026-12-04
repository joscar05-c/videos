---
name: faceless-production
description: >-
  End-to-end production pipeline for faceless psychology videos in both 16:9 long-form and 9:16 Shorts/Reels on CPU.
  Use when the user asks to produce, script, voice, animate, render, or package a complete psychology video from idea to QA-verified MP4.
---

# Faceless Psychology Production Pipeline

Follow this 8-stage deterministic workflow with strict per-topic folder organization:
- Long-form video + assets live in `projects/<tema-slug>/` and its renders in `renders/<tema-slug>/`.
- Any bridge Reel/Short linked to that video lives as an independent subproject inside `projects/<tema-slug>/reels/<reel-slug>/` and its renders in `renders/<tema-slug>/reels/<reel-slug>/`.
- Standalone Shorts live in `projects/<short-slug>/` and render into `renders/<short-slug>/`.
Never dump `.mp4`, `.png`, or `.jpg` files directly in the root of `renders/`.

Let `<proj>` be `projects/<tema-slug>` (or `projects/<tema-slug>/reels/<reel-slug>`) and `<out>` be the mirrored `renders/` subfolder: `renders/<tema-slug>` (or `renders/<tema-slug>/reels/<reel-slug>`).

## 1. Brief & Format Lock
- Confirm **format**: `short` (`1080x1920`, 30 fps, 20–55 s) or `long` (`1920x1080`, 30 fps, 3–15 min).
- Check `channels/psicologia/channel-profile.json` for safe zones and default voice presets.

## 2. Script (`psychology-scriptwriter`)
- Write `projects/<slug>/storyboard.md` (with visual cues + title/thumbnail ideas) and `projects/<slug>/script.txt` (clean spoken text only).

## 3. Narration & Timings (`studio/tts.py`)
```powershell
.venv\Scripts\python.exe studio/tts.py `
  --engine auto `
  --file projects/<slug>/script.txt `
  --preset psico-es-grave `
  --out-audio projects/<slug>/assets/voice.mp3 `
  --out-srt projects/<slug>/subtitles.srt `
  --out-timings projects/<slug>/timings.json
```
(`--engine auto` uses `gemini-3.8-flash-tts` + `gemini-3.5-transcribe` word alignment when `GEMINI_API_KEY` is in `.env`, or falls back to `edge-tts` with `studio/pronunciation.json` + automatic pause trimming.)
Read `timings.json` (`duration_sec`, `cues`, `words`) so every scene cut and caption cue locks directly to the spoken audio.

## 4. Style Selection (`studio/style_catalog.py`)
- Run `.venv\Scripts\python.exe studio/style_catalog.py` to choose from `styles/*/STYLE.md` (`dark-psychology-noir`, `mind-whiteboard-explainer`, `clinical-case-documentary`) or the 100 `vendor/lemo-opuscar/styles/*/STYLE.md` presets.
- For real archival documentary montages, consult `.agents/skills/openmontage-studio/SKILL.md`.

## 5. HyperFrames Authoring & Lint Gate
- Scaffold cleanly: `npx hyperframes init projects/<slug> --skip-skills`.
- Follow `.agents/skills/hyperframes/SKILL.md` and `references/format.md`:
  - Matching `data-composition-id` across host div, scene `#root`, and `window.__timelines[id]`.
  - Root `data-duration` = `duration_sec + 0.6`.
  - Dedicated `compositions/captions.html` host with `data-track-kind="captions"` using `cues` from `timings.json`.
  - For `9:16` Shorts, keep all readable text and key graphics inside `x: 120..780`, `y: 288..1248`.
- Run check BEFORE rendering:
```powershell
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User"); npx hyperframes check projects/<slug> --json
```
Fix every error before rendering.

## 6. Render & FFmpeg Audio Mastering
- Render video frames with HyperFrames:
```powershell
npx hyperframes render <proj> --quality standard -o <proj>/raw.mp4
```
- Master final MP4 into `<out>/<slug>.mp4` with FFmpeg: normalize voiceover (`loudnorm=I=-14:TP=-1.5:LRA=11`) and mix optional ambient bed at `-26 dB` so narration remains crystal clear.

## 7. Automated Quality Gate (`studio/qa_check.py`)
```powershell
.venv\Scripts\python.exe studio/qa_check.py <out>/<slug>.mp4 --format short
```
(Use `--format long` for `1920x1080`.) Verify `qa_check.py` prints `PASS` before moving to the publishing stage.

## 8. Dual Thumbnails & Publishing Growth Kit (`studio/render_thumbnail.mjs` + `publishing-kit.md`)
Every produced video MUST include both a `16:9` YouTube thumbnail and a dedicated `9:16` Reel/Short cover, plus a complete views/retention strategy:
1. Generate text-free cinematic base artwork via `image-generator` in both `16:9` and `9:16`, save them to `<proj>/thumbnails/bg-16x9.png` and `bg-9x16.png`, and visually inspect both via `read_file` to verify zero unwanted AI text.
2. Author HTML/CSS/SVG overlays in `<proj>/thumbnails/thumb-16x9.html` (`1280x720`, crisp 2–4 word hook, bottom-right YouTube timestamp corner `x: 1090..1280, y: 635..720` kept clear) and `<proj>/thumbnails/thumb-9x16.html` (`1080x1920`, key headline + focal visual inside Instagram `1:1` profile grid `y: 420..1500` and `x: 110..970`).
3. Render both formats locally on CPU into `<out>/` and export safe-zone QA overlays:
```powershell
node studio/render_thumbnail.mjs --html <proj>/thumbnails/thumb-16x9.html --format youtube --out-png <out>/thumb-16x9.png --out-jpg <out>/thumb-16x9.jpg --safe-guide <proj>/thumbnails/qa-safe-16x9.png; node studio/render_thumbnail.mjs --html <proj>/thumbnails/thumb-9x16.html --format reel --out-png <out>/thumb-9x16.png --out-jpg <out>/thumb-9x16.jpg --safe-guide <proj>/thumbnails/qa-safe-9x16.png
```
4. Inspect both final PNGs and `qa-safe-*.png` overlays with `read_file` and verify each `.jpg` is strictly under `2 MB`.
5. Author `<proj>/publishing-kit.md` following Section 3 of `psychology-scriptwriter` (high-retention primary title + 2 A/B variants + Reel caption, SEO description + exact chapters + tags `<= 500` chars + hashtags, pinned comment, first-30s retention/Cards/End Screen plan, 2–3 Reel/Short bridge clips, and 24–48 h CTR/AVD optimization triggers).
6. Deliver only after `qa_check.py` prints `PASS`, both `16:9` and `9:16` thumbnails pass visual QA (`JPG < 2 MB`), and `publishing-kit.md` is complete.
7. Register the finished video into the publishing calendar (`npm run cal:scan` / `npm run cal:plan`) so `channels/psicologia/publishing-calendar.json` and the interactive calendar (`npm run cal` / `channels/psicologia/calendario.html`) stay up to date for manual uploading.
