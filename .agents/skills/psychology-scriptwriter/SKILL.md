---
name: psychology-scriptwriter
description: >-
  Write high-retention YouTube long-form (16:9) and Shorts/Reels (9:16) faceless scripts tailored for the psychology niche in Spanish or English.
  Use when creating a video script, hook, title/thumbnail curiosity-gap concept, or visual cue breakdown for psychology content.
---

# Psychology Scriptwriter

Produce spoken-first, high-retention faceless psychology scripts ready for neural TTS (`studio/tts.py`) and visual composition in HyperFrames or OpenMontage.

## 1. Format Structures

### A. Shorts / Reels (`9:16`, 25–55 s, ~65–135 words)
1. **0–2 s · Pattern-Interrupt Hook:** Open mid-tension with a counter-intuitive psychological truth or direct second-person callout (`"Si sobrepiensas conversaciones pasadas, no es ansiedad..."`). Zero intros, zero logos.
2. **2–12 s · Relatable Micro-Scenario:** Concrete everyday behavior the viewer recognizes immediately.
3. **12–40 s · Named Phenomenon + Mechanism:** Name the exact effect/bias and cite researcher + year (e.g., *Bluma Zeigarnik, 1927*), then explain the cognitive mechanism in plain visual metaphors.
4. **40–52 s · Practical Twist + Seamless Loop CTA:** One 10-second actionable technique, ending on a line that loops naturally back to the opening hook or triggers saves/comments.

### B. Long-Form Documentary / Essay (`16:9`, 8–15 min, ~1,200–2,200 words)
1. **0:00–0:30 · Cold Open Hook:** Cognitive dissonance or moral paradox; tease the core psychological question without giving away the conclusion.
2. **0:30–1:30 · Relatable Mirror & Stakes:** Why this invisible bias silently shapes decisions, relationships, or habits today.
3. **1:30–4:00 · Historical Case / Clinical Experiment:** Anchor the story in a documented study (Milgram, Asch, Festinger, Kahneman, Zeigarnik) with exact dates and numbers.
4. **4:00–9:30 · 3–5 Mechanisms (Pattern Interrupt every 45–60 s):** Break the thesis into numbered chapters. Alternate visual modes every beat (dossier card → SVG diagram → archival clip → quote pull).
5. **9:30–11:30 · Practical Reframe & Next Open Loop:** Concrete mental model to detect/counter the bias, plus an open-loop bridge to the next video.

## 2. TTS & Visual Cue Rules

- Write **fluid, ear-first spoken sentences** without unnecessary commas before `y`/`o`, parenthetical em-dashes (`—...—`), or long staccato chains of 2-word periods; connect related short clauses with semicolons or natural conjunctions so `studio/tts.py` reads continuously without mid-phrase stalls.
- Keep **two outputs** per project:
  1. `script.txt` — **pure spoken narration only** (no brackets or stage directions, ready for `studio/tts.py`).
  2. `storyboard.md` — full annotated script with `[SCENE]`, `[DIAGRAM]`, `[ARCHIVE]`, `[SFX]`, and `[CAPTION]` cues plus 3 YouTube title + thumbnail curiosity-gap variants.
- Avoid clinical misinformation: frame insights as behavioral/cognitive psychology and historical research, not medical diagnosis.
- Match voice preset from `channels/psicologia/channel-profile.json` (`psico-es-grave`, `psico-es-narrador`, `psico-es-femenina`, or `psico-en-doc`).

## 3. Packaging de Alto CTR, Descripción SEO y Estrategia de Vistas (`publishing-kit.md`)

Every completed project MUST generate `projects/<slug>/publishing-kit.md` alongside its dual thumbnails (`16:9` + `9:16`):
- **Título principal (`<= 65` chars) + 2 variantes A/B (*YouTube Test & Compare*) + título/caption corto para Reels/Shorts:** Use proven psychology title patterns (Curiosity Gap, Specific Numbers/Paradox, Second-Person Mirror).
- **Regla de No-Duplicación Título ↔ Miniatura:** Never repeat the exact full title inside the thumbnail. The title triggers the *cognitive question*; the thumbnail (`2–4` words max) reveals the visceral contrast, shock number, or emotional tension.
- **Descripción SEO estructurada (lista para copiar y pegar):**
  - **2 primeras líneas (sobre el pliegue / before "Mostrar más"):** High-stakes hook reinforcing the curiosity gap + main keyword.
  - **Cuerpo SEO y capítulos exactos:** Natural Spanish/English keyword weaving + exact timestamps (`00:00`, etc.) matching the final render + academic citations.
  - **Cierre de conversión:** Debate question + End-Screen open-loop tease + `3–5` hashtags + `<= 500` character tags block.
- **Palancas de Crecimiento y Retención:** Include a ready-to-paste **comentario fijado**, 0–30s click-confirmation check, mid-roll **Cards** and **End Screen** placement, **2–3 bridge Shorts/Reels** cut from key moments pointing to the long video (*Related Video*), and concrete **24–48 h CTR / AVD** pivot thresholds.
