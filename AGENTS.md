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
  - `studio/tts.py` — Locución de estudio (`gemini-3.8-flash-tts` + alineación palabra a palabra con `gemini-3.5-transcribe` cuando existe `GEMINI_API_KEY` en `.env`, con respaldo `edge-tts` + léxico fonético `studio/pronunciation.json` y recorte automático de pausas muertas) + exportación de `.mp3`, `.srt` y `timings.json`.
  - `studio/build_captions.py` — Generador de pistas de subtítulos palabra a palabra (`captions.html`) sincronizadas con `timings.json`.
  - `studio/style_catalog.py` — Buscador unificado de estilos propios (`styles/`) y estilos `lemo-opuscar`.
  - `studio/qa_check.py` — Auditoría automática vía `ffprobe` (resolución, FPS, códec, audio y duración).
  - `studio/render_thumbnail.mjs` — Renderizador CPU local (Puppeteer + Sharp) de miniaturas HTML/CSS/SVG a `1280×720` (`16:9`) y `1080×1920` (`9:16`) en PNG y JPG `< 2 MB`, con guías de zona segura.
  - `studio/publishing_calendar.py` + `studio/dashboard.py` — Escáner de proyectos/renders, extractor de `publishing-kit.md`, planificador automático de fechas y generador del panel visual `channels/psicologia/calendario.html` respaldado en `channels/psicologia/publishing-calendar.json`.
  - `studio/youtube_upload.py` — Subida automatizada a YouTube (YouTube Data API v3, OAuth2 gratis) como `Programado` (`publishAt`) o `Privado`, con miniatura, descripción SEO, etiquetas, subtítulos `.srt` y sincronización de vistas/estados (`--sync`).
- `styles/` — Estilos propios listos para usar (`dark-psychology-noir`, `mind-whiteboard-explainer`, `clinical-case-documentary`).
- `channels/psicologia/` — Perfil del canal (`channel-profile.json`), backlog (`ideas-backlog.md`), calendario de publicaciones (`publishing-calendar.json`) y tablero visual (`calendario.html`).

## Reglas Técnicas Clave (Windows / CPU)

1. **PowerShell 5.1:** Encadena comandos con `;`, nunca con `&&`.
2. **FFmpeg en PATH:** Cuando ejecutes `ffmpeg`, `ffprobe` o `npx hyperframes` en una sesión nueva, refresca primero `PATH` o usa `studio/qa_check.py` / `studio/tts.py` que auto-resuelven `ffprobe`.
3. **Contrato HyperFrames:**
   - Usa únicamente fuentes incluidas (`Inter`, `Playfair Display`, `EB Garamond`, `Outfit`, `IBM Plex Mono`, `Space Mono`, `Montserrat`, etc.) salvo que adjuntes `@font-face` en `assets/fonts/`.
   - Mantén el mismo `data-composition-id` en el host, en `#root` de la escena y en `window.__timelines[id]`.
   - Usa `gsap.fromTo` (nunca `from`), sin `transform` CSS en elementos animados por GSAP y sin animar `display`/`visibility`/`autoAlpha` en `.clip`.
   - En `9:16` (`1080x1920`), todo texto y elemento clave debe quedar dentro de la zona segura (`x: 120..780`, `y: 288..1248`) y el Frame 0 nunca debe ser negro.
   - Ejecuta `npx hyperframes check <proyecto> --json` antes de renderizar y `.venv\Scripts\python.exe studio/qa_check.py <salida.mp4> --format <short|long>` al finalizar.
4. **Organización Jerárquica Obligatoria (`projects/` y `renders/`):**
   - **Prohibido dejar archivos sueltos en la raíz de `renders/`** o mezclar un video largo y sus Shorts/Reels como carpetas hermanas sueltas en `projects/`.
   - **Cada tema principal vive en una sola carpeta `projects/<tema-slug>/`**, conteniendo el proyecto principal (guion, escenas, `index.html`, `thumbnails/`, `publishing-kit.md`) y **todos sus Reels/Shorts puente dentro de `projects/<tema-slug>/reels/<reel-slug>/`** (donde cada Reel conserva su propio subproyecto independiente con `index.html`, `assets/`, `thumbnails/`, `publishing-kit.md`, etc.). Los Shorts autónomos que no pertenezcan a un documental largo usan `projects/<short-slug>/`.
   - **Todo archivo renderizado debe guardarse dentro de su carpeta espejo en `renders/`:**
     - Video largo principal y sus portadas: `renders/<tema-slug>/<archivo>.mp4`, `renders/<tema-slug>/thumb-16x9.{png,jpg}` y `renders/<tema-slug>/thumb-9x16.{png,jpg}`.
     - Reels/Shorts vinculados y sus portadas: `renders/<tema-slug>/reels/<reel-slug>/<reel-slug>.mp4`, `renders/<tema-slug>/reels/<reel-slug>/thumb-16x9.{png,jpg}` y `thumb-9x16.{png,jpg}`.
     - Shorts autónomos: `renders/<short-slug>/<short-slug>.mp4` y sus portadas dentro de `renders/<short-slug>/`.
5. **Empaquetado Obligatorio de Publicación, Miniaturas Duales y Estrategia de Vistas:**
   Cada video producido (largo `16:9` o Short/Reel `9:16`) se considera incompleto hasta entregar también:
   1. **Miniatura Horizontal YouTube (`16:9` · `1280×720`):** Archivo fuente `thumbnails/thumb-16x9.html` dentro de la carpeta del proyecto (o subproyecto `reels/<reel-slug>/`) y exportados `thumb-16x9.png` + `.jpg` (`< 2 MB`) dentro de su carpeta correspondiente en `renders/<tema-slug>/` (o `renders/<tema-slug>/reels/<reel-slug>/`). Máximo 2–4 palabras de alto impacto (sin repetir el título completo), visual focal inequívoco (preferir arte base sin texto vía `image-generator` compuesto bajo tipografía HTML/CSS con `studio/render_thumbnail.mjs`) y esquina inferior derecha libre para la insignia de duración de YouTube (`x: 1090..1280, y: 635..720`).
   2. **Miniatura / Portada Vertical Reels/Shorts (`9:16` · `1080×1920`):** Archivo fuente `thumbnails/thumb-9x16.html` y exportados `thumb-9x16.png` + `.jpg` dentro de la misma carpeta de `renders/`. Composición vertical dedicada (nunca un recorte ciego de `16:9`) con el titular clave y elemento focal centrados dentro del cuadrado del perfil de Instagram `1:1` (`y: 420..1500`, `x: 110..970`) y la zona segura de Reels/Shorts (`y: 288..1480`).
   3. **Kit de Publicación y Estrategia para Conseguir Vistas (`publishing-kit.md` dentro de la carpeta de cada proyecto o Reel):**
      - **Títulos de alto CTR y retención:** Título principal (`<= 65` caracteres) + 2 variantes A/B (*YouTube Test & Compare*) + título/caption corto para Reels/Shorts, asegurando brecha de curiosidad (*Curiosity Gap*) entre título y miniatura sin duplicar palabras.
      - **Descripción SEO lista para copiar y pegar:** Gancho de 2 líneas visibles antes de *"Mostrar más"*, párrafo con palabras clave, capítulos exactos (`00:00`, etc.), fuentes académicas, CTA de comentario/suscripción, hashtags y bloque de etiquetas (*tags* `<= 500` caracteres).
      - **Estrategia de Retención, Tráfico Cruzado e Iteración:** Comentario fijado (*Pinned Comment*) para activar debate, ingeniería de retención en los primeros 30 s, tarjetas (*Cards*) y pantalla final (*End Screen*), 2–3 cortes puente Short/Reel → video largo y protocolo de ajuste a las 24–48 h según CTR y retención media (AVD).
