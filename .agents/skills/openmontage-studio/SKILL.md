---
name: openmontage-studio
description: >-
  Orchestrate multi-stage documentary montages, archival videos, and explainers using the local OpenMontage framework on CPU.
  Use when producing documentary-style psychology videos with real archive footage (Archive.org, NASA, Wikimedia, Openverse) or structured multi-stage pipelines.
---

# OpenMontage Studio (Local CPU Mode)

OpenMontage is installed locally at `vendor/OpenMontage/` with its Python dependencies inside `.venv/`.

## Core Entry Points

- **Operating contract:** Read `vendor/OpenMontage/AGENT_GUIDE.md` and `vendor/OpenMontage/PROJECT_CONTEXT.md` before starting a pipeline run.
- **Available pipelines (`vendor/OpenMontage/pipeline_defs/`):**
  - `documentary-montage.yaml` — Retrieval-first thematic archival documentary (`Archive.org`, `NASA`, `Wikimedia Commons`, `Openverse`, `Pexels`). Ideal for `16:9` psychology case studies and historical experiments.
  - `animated-explainer.yaml` — Structured explanatory video composed via HyperFrames + narration.
  - `clip-factory.yaml` — Repurpose long-form concepts into vertical `9:16` Shorts/Reels.

## Local CPU / Zero-Cost Configuration

This workstation runs on CPU + integrated graphics (no CUDA GPU):

1. **Voiceover:** Use `.venv\Scripts\python.exe studio/tts.py` (Edge-TTS neural voices + `timings.json`) instead of paid cloud TTS unless API keys are configured in `vendor/OpenMontage/.env`.
2. **Visuals & B-Roll:** Prefer public-domain archive search (`Archive.org`, `Wikimedia`, `NASA`, `Openverse`) and programmatic HTML/Canvas/SVG scenes rendered via **HyperFrames** (`npx hyperframes render`). Skip `VIDEO_GEN_LOCAL_ENABLED=true` (requires CUDA GPU).
3. **Composition Runtime:** Prefer `hyperframes` (installed locally in `node_modules`) for motion graphics and kinetic captions, or FFmpeg assembly for archival clip montages.
4. **Quality Gate:** Validate final outputs in `renders/` with `.venv\Scripts\python.exe studio/qa_check.py`.
