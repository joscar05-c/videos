---
name: faceless-style-cloner
description: >-
  Reverse-engineer any reference video, channel aesthetic, or screenshot into a reusable STYLE.md + style.json pack for both 16:9 and 9:16 formats.
  Use when the user shares a YouTube/TikTok reference, asks to clone a channel's visual style, or wants a custom psychology style preset.
---

# Faceless Style Cloner

Convert any reference aesthetic into an editable, reusable `styles/<slug>/STYLE.md` + `style.json` pack—eliminating the need for paid external style packs.

## Workflow

1. **Deconstruct the Reference:**
   Inspect the reference link, local clip (using `ffmpeg` frame grabs or `/reverse-any-video`), or description across 7 axes:
   - **Color Palette:** Background, surface/cards, primary ink, muted text, and 1–2 signal accent hex tokens.
   - **Typography Pairing:** Choose exclusively from **HyperFrames bundled fonts** (`Inter`, `Playfair Display`, `EB Garamond`, `Outfit`, `Montserrat`, `Oswald`, `Archivo Black`, `IBM Plex Mono`, `JetBrains Mono`, `Space Mono`, `Roboto`, `Lato`, `Poppins`) unless shipping `@font-face` files in `assets/fonts/`.
   - **Visual Motifs:** Grain/noise, radial spotlights, redaction bars, hand-drawn SVG strokes, halftone dots, split-screen cards, or archival framing.
   - **Motion Grammar:** Entrance/exit durations (s), easing curves (`power3.out`, `power4.out`), hold durations, and continuous ambient drift.
   - **Dual-Format Layout (`16:9` & `9:16`):** Define exact positioning for `1920x1080` AND `1080x1920` (respecting the `9:16` cross-platform safe zone: `y: 288..1248`, `x: 120..780`).
   - **Caption Treatment:** Word count per cue (2–4 words), active-word highlight style, position, and shadow/scrim contrast.
   - **Sound Palette:** Voice register, ambient bed character (`-24 dB` to `-28 dB`), and sparse SFX triggers.

2. **Save the Style Pack:**
   Create `styles/<slug>/STYLE.md` and `styles/<slug>/style.json` (with `slug`, `name`, `category_en`, `uses`, `palette`, `fonts`).

3. **Verify Discoverability:**
   Run `.venv\Scripts\python.exe studio/style_catalog.py --custom-only` and confirm the new style appears cleanly.
