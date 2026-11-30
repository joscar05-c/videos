# Estudio Faceless de Psicología (IA Local sin GPU)

Productora automatizada de videos **faceless** para **YouTube largo (`16:9` · 1920×1080)** y **Shorts / Reels / TikTok (`9:16` · 1080×1920)** enfocada en **Psicología**, ejecutándose 100% en CPU con herramientas open-source gratuitas.

## Stack Integrado

| Componente | Función | Ubicación |
| :--- | :--- | :--- |
| **FFmpeg 9.1** | Codificación MP4, mezcla de audio (`-14 LUFS`) y validación `ffprobe` | Sistema (`winget Gyan.FFmpeg`) |
| **HyperFrames** | Motor de motion graphics HTML/CSS/SVG/GSAP → MP4 frame-a-frame | `node_modules/` + `.agents/skills/hyperframes/` |
| **Lemo-Opuscar** | Biblioteca con **100 estilos visuales** listos (`STYLE.md`) | `vendor/lemo-opuscar/styles/` |
| **OpenMontage** | Orquestador documental con metraje de archivo (Archive.org, NASA, Wikimedia) | `vendor/OpenMontage/` + `.agents/skills/openmontage-studio/` |
| **Edge-TTS (`studio/tts.py`)** | Locución neural gratuita (ES/EN) con tiempos exactos palabra por palabra | `.venv/` + [studio/tts.py](studio/tts.py) |
| **Estilos propios de Psicología** | 3 paquetes listos (`dark-psychology-noir`, `mind-whiteboard-explainer`, `clinical-case-documentary`) | `styles/` |

---

## Cómo Pedir Videos al Agente (Prompts Listos)

Puedes escribirle directamente a Antigravity en español desde este workspace:

1. **Crear un Short / Reel (`9:16`):**
   > *"Usa `faceless-production` para producir un Short 9:16 de unos 35 segundos en estilo `dark-psychology-noir` sobre por qué el silencio de 3 segundos desarma a alguien que intenta manipularte. Usa voz `psico-es-grave`."*

2. **Crear un Video Largo (`16:9`):**
   > *"Usa `psychology-scriptwriter` y `faceless-production` para preparar el guion y el primer bloque animado 16:9 en estilo `clinical-case-documentary` sobre el Experimento de Asch (1951)."*

3. **Usar cualquiera de los 100 estilos de Lemo-Opuscar:**
   > *"Busca un estilo en el catálogo relacionado con 'blueprint' o 'investigation' y crea un Short de psicología explicando el Sesgo de Confirmación en ese estilo."*

4. **Documental con material real de archivo (`OpenMontage`):**
   > *"Usa `openmontage-studio` con el pipeline `documentary-montage` para crear un ensayo 16:9 sobre la historia de la psicología de masas usando clips de dominio público de Archive.org."*

5. **Clonar un estilo de otro canal (sin pagar packs externos):**
   > *"Usa `faceless-style-cloner` con esta referencia [link o captura] y guarda el nuevo estilo reutilizable dentro de `styles/` para `16:9` y `9:16`."*

---

## Comandos Útiles del Estudio

### Explorar los 103+ estilos disponibles (propios + Lemo-Opuscar)
```powershell
.venv\Scripts\python.exe studio/style_catalog.py --custom-only
.venv\Scripts\python.exe studio/style_catalog.py --search documentary
```

### Generar locución + subtítulos `.srt` + `timings.json`
```powershell
.venv\Scripts\python.exe studio/tts.py --list-presets
.venv\Scripts\python.exe studio/tts.py `
  --file projects/mi-video/script.txt `
  --preset psico-es-grave `
  --out-audio projects/mi-video/assets/voice.mp3 `
  --out-srt projects/mi-video/subtitles.srt `
  --out-timings projects/mi-video/timings.json
```

### Validar entorno, composición y video renderizado
```powershell
npm run doctor
npx hyperframes check projects/mi-video --json
.venv\Scripts\python.exe studio/qa_check.py renders/mi-video.mp4 --format short
```

### Calendario y Subida Automática a YouTube
```powershell
npm run cal:scan      # Detecta proyectos/renders y actualiza channels/psicologia/calendario.html
npm run cal:plan      # Asigna fechas disponibles a los videos listos
npm run yt:check      # Verifica conexión OAuth2 con tu canal de YouTube
npm run yt:dry        # Simula la subida sin enviar nada ni consumir cuota
npm run yt:upload     # Sube videos agendados como Programados (con miniatura, SEO, tags y .srt)
npm run yt:sync       # Actualiza estados reales (programado -> publicado) y vistas desde YouTube
```
