# Dark Psychology Noir — Style Prompt

**Categoría:** Dark Psychology & Behavioral Essays
**Formatos soportados:** `16:9` (1920×1080 @ 30 fps) y `9:16` (1080×1920 @ 30 fps)

> Un estudio editorial nocturno sobre la mente humana: fondo negro obsidiana con viñeta radial tenue, tipografía serif editorial de alto contraste, diagramas vectoriales finos en oro cálido y rojo clínico para señalar sesgos o manipulaciones. La cámara respira despacio; las frases clave entran con nitidez quirúrgica y subtítulos cinéticos resaltan palabra por palabra.

## 1. Paleta de Color

| Token | Hex | Uso |
| :--- | :--- | :--- |
| `--bg-obsidian` | `#0A0B0E` | Fondo principal |
| `--surface-card` | `#12141B` | Tarjetas de caso y citas |
| `--border-hairline` | `rgba(212, 163, 89, 0.28)` | Líneas divisorias y marcos |
| `--text-bone` | `#F2EFE9` | Títulos y subtítulos principales |
| `--text-muted` | `#9CA3AF` | Etiquetas de expediente y fuentes |
| `--accent-gold` | `#D4A359` | Palabra clave activa, énfasis principal |
| `--accent-crimson` | `#C93B3B` | Alerta psicológica, sesgo, punto de ruptura |

## 2. Tipografía (Bundled HyperFrames)

- **Titulares / Frases de impacto:** `Playfair Display` (weights 700, 900; italic para énfasis psicológico).
- **Subtítulos / Cuerpo:** `Inter` (weights 500, 700, 900; `letter-spacing: -0.02em`).
- **Metadatos / Casos / Años:** `IBM Plex Mono` (weights 400, 600; uppercase con `letter-spacing: 0.14em`).

## 3. Motivos Visuales y Motion Grammar

- **Iluminación:** Viñeta radial sutil (`radial-gradient(circle at 50% 42%, #181B24 0%, #0A0B0E 75%)`) + textura de ruido sutil SVG/CSS (`opacity: 0.04`).
- **Diagramas SVG:** Anillos concéntricos, bucles abiertos, flechas de causa-efecto con `stroke-dasharray` animado desde `dashoffset` hacia `0` (`power3.out`, `0.55s–0.9s`).
- **Entradas:** `opacity: 0 -> 1` + `y: 26 -> 0` + `filter: blur(6px) -> blur(0px)` en `0.28s–0.42s` con `power4.out`.
- **Frame 0 (crítico en Shorts):** Nunca abrir en negro. Desde `t = 0.0` debe haber presencia visual del gancho + título o diagrama inicial.

## 4. Reglas Dual-Format (`16:9` vs `9:16`)

### Largo (`16:9` — 1920×1080)
- **Layout:** Composición asimétrica 60/40 (diagrama o ficha clínica a la izquierda/centro, titular y evidencia a la derecha), o tarjeta centrada con `max-width: 1440px`.
- **Subtítulos:** Franja inferior centrada a `90px` del borde inferior (`font-size: 46px–54px`), fondo `rgba(10, 11, 14, 0.72)` con borde superior dorado sutil.

### Short / Reel (`9:16` — 1080×1920)
- **Zona segura obligatoria:** Todo texto legible y diagrama clave vive dentro de `x: 120..780px` (ancho útil ~660px, dejando margen derecho para iconos de TikTok/Reels/Shorts) y `y: 288..1248px`.
- **Apilamiento vertical:** Tag monoespaciado arriba (`y ~ 310px`), diagrama o tarjeta central (`y ~ 450..940px`), subtítulos cinéticos abajo dentro de zona segura (`bottom >= 690px` / `y <= 1230px`).
- **Subtítulos cinéticos:** 2–4 palabras por bloque, `font-size: 52px–64px`, palabra activa iluminada en `#D4A359` o `#C93B3B`.

## 5. Audio y Ritmo

- **Voz:** Preset `psico-es-grave` (`es-MX-JorgeNeural`, `-4%`, `-3Hz`) o `psico-en-deep`, normalizada a `-14 LUFS`.
- **Cama sonora:** Drone ambiental grave de baja frecuencia (`65 Hz` + quinta `97.5 Hz` filtrada en paso bajo a `180 Hz`) entre `-26 dB` y `-28 dB` para mantener la voz protagonista.
