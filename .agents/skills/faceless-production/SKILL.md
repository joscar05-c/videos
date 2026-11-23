---
name: faceless-production
description: >-
  End-to-end production pipeline for faceless psychology videos in both 16:9 long-form and 9:16 Shorts/Reels on CPU.
  Use when the user asks to produce, script, voice, animate, render, or package a complete psychology video from idea to QA-verified MP4.
---

# Faceless Psychology Production Pipeline

Follow this 7-stage deterministic workflow for every new video in `projects/<project-slug>/`.

## 1. Brief & Format Lock
- Confirm **format**: `short` (`1080x1920`, 30 fps, 20–55 s) or `long` (`1920x1080`, 30 fps, 3–15 min).
- Check `channels/psicologia/channel-profile.json` for safe zones and default voice presets.

## 2. Script (`psychology-scriptwriter`)
- Write `projects/<slug>/storyboard.md` (with visual cues + title/thumbnail ideas) and `projects/<slug>/script.txt` (clean spoken text only).

## 3. Narration & Timings (`studio/tts.py`)
```powershell
.venv\Scripts\python.exe studio/tts.py `
  --file projects/<slug>/script.txt `
  --preset psico-es-grave `
  --out-audio projects/<slug>/assets/voice.mp3 `
  --out-srt projects/<slug>/subtitles.srt `
  --out-timings projects/<slug>/timings.json
```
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
npx hyperframes render projects/<slug> --quality standard -o projects/<slug>/raw.mp4
```
- Master final MP4 into `renders/<slug>.mp4` with FFmpeg: normalize voiceover (`loudnorm=I=-14:TP=-1.5:LRA=11`) and mix optional ambient bed at `-26 dB` so narration remains crystal clear.

## 7. Automated Quality Gate (`studio/qa_check.py`)
```powershell
.venv\Scripts\python.exe studio/qa_check.py renders/<slug>.mp4 --format short
```
(Use `--format long` for `1920x1080`.) Deliver only after `qa_check.py` prints `PASS`.
