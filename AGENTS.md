# Studio Agent Instructions (`AGENTS.md`)

Este repositorio es un **estudio local de producción de videos faceless para el nicho de Psicología** (en formatos `16:9` largo y `9:16` Shorts/Reels), optimizado para ejecutarse en **CPU sin GPU dedicada**.

## Arquitectura del Workspace

- `.agents/skills/` — Skills descubiertas automáticamente por Antigravity:
  - `faceless-production` — Flujo completo de principio a fin (guion → voz → estilo → render → QA).
  - `psychology-scriptwriter` — Estructuras de alta retención para Shorts (`9:16`) y documentales (`16:9`).
  - `faceless-style-cloner` — Ingeniería inversa de estilos de canales de referencia hacia `styles/<slug>/STYLE.md`.
  - `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `media-use`, `style-sampling`, `reverse-any-video` — Runtime oficial de composición HTML/CSS/SVG/GSAP → MP4.
  - `lemo-opuscar` — Adaptado para usar la biblioteca local en `vendor/lemo-opuscar/styles/*/STYLE.md` (100 estilos).
  - `openmontage-studio` — Adaptado para usar `vendor/OpenMontage/` en modo CPU/cero costo (metraje de archivo público + FFmpeg/HyperFrames).
- `studio/` — Utilidades Python en `.venv/` (Python 3.12):
  - `studio/tts.py` — Locución neural con `edge-tts` (`WordBoundary` real) + exportación de `.mp3`, `.srt` y `timings.json`.
  - `studio/style_catalog.py` — Buscador unificado de estilos propios (`styles/`) y estilos `lemo-opuscar`.
  - `studio/qa_check.py` — Auditoría automática vía `ffprobe` (resolución, FPS, códec, audio y duración).
- `styles/` — Estilos propios listos para usar (`dark-psychology-noir`, `mind-whiteboard-explainer`, `clinical-case-documentary`).
- `channels/psicologia/` — Perfil del canal (`channel-profile.json`) y backlog de ideas (`ideas-backlog.md`).

## Reglas Técnicas Clave (Windows / CPU)

1. **PowerShell 5.1:** Encadena comandos con `;`, nunca con `&&`.
2. **FFmpeg en PATH:** Cuando ejecutes `ffmpeg`, `ffprobe` o `npx hyperframes` en una sesión nueva, refresca primero `PATH` o usa `studio/qa_check.py` / `studio/tts.py` que auto-resuelven `ffprobe`.
3. **Contrato HyperFrames:**
   - Usa únicamente fuentes incluidas (`Inter`, `Playfair Display`, `EB Garamond`, `Outfit`, `IBM Plex Mono`, `Space Mono`, `Montserrat`, etc.) salvo que adjuntes `@font-face` en `assets/fonts/`.
   - Mantén el mismo `data-composition-id` en el host, en `#root` de la escena y en `window.__timelines[id]`.
   - Usa `gsap.fromTo` (nunca `from`), sin `transform` CSS en elementos animados por GSAP y sin animar `display`/`visibility`/`autoAlpha` en `.clip`.
   - En `9:16` (`1080x1920`), todo texto y elemento clave debe quedar dentro de la zona segura (`x: 120..780`, `y: 288..1248`) y el Frame 0 nunca debe ser negro.
   - Ejecuta `npx hyperframes check <proyecto> --json` antes de renderizar y `.venv\Scripts\python.exe studio/qa_check.py <salida.mp4> --format <short|long>` al finalizar.
