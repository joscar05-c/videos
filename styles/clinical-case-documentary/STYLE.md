# Clinical Case Documentary — Style Prompt

**Categoría:** Archival Documentary & Investigation
**Formatos soportados:** `16:9` (1920×1080 @ 30 fps) y `9:16` (1080×1920 @ 30 fps)

> Estilo documental de investigación clínica e histórica (inspirado en expedientes desclasificados y ensayos tipo *Visual Investigation*). Combina fondos pizarra oscuros, tarjetas de papel de archivo, líneas de tiempo cronológicas, resaltadores ámbar sobre citas reales de experimentos (Stanford 1971, Milgram 1961, Asch 1951) y barras de censura animadas.

## 1. Paleta de Color

| Token | Hex | Uso |
| :--- | :--- | :--- |
| `--bg-slate` | `#111418` | Mesa de investigación oscura |
| `--dossier-paper` | `#EAE4D3` | Ficha clínica / documento de archivo |
| `--dossier-ink` | `#16181D` | Texto sobre papel de archivo |
| `--text-light` | `#F4F1EA` | Texto sobre fondo oscuro |
| `--signal-amber` | `#E09F3E` | Resaltador de frase clave y línea temporal |
| `--clinical-red` | `#B83A3A` | Sellos `[CLASIFICADO]`, alerta ética, datos críticos |

## 2. Tipografía (Bundled HyperFrames)

- **Títulos de capítulo / Citas históricas:** `EB Garamond` (weights 600, 700).
- **Metadatos, años, número de expediente:** `IBM Plex Mono` (weights 400, 600).
- **Subtítulos y análisis moderno:** `Inter` (weights 500, 700).

## 3. Motivos Visuales y Motion Grammar

- **Barras de censura / Redacted reveal:** Rectángulos negros `#111418` que deslizan su `scaleX: 1 -> 0` para revelar la variable clave del experimento.
- **Línea temporal de capítulo:** Regla horizontal superior o inferior con ticks por década/año (`1927`, `1951`, `1961`, `1971`) y marcador deslizante sincronizado.
- **Integración con OpenMontage:** Compatible con metraje real de dominio público (`Archive.org` / `Wikimedia Commons`) recortado en ventanas con borde técnico `1px solid rgba(234,228,211,0.3)`.

## 4. Reglas Dual-Format (`16:9` vs `9:16`)

### Largo (`16:9` — 1920×1080)
- **Layout:** Tarjeta de expediente flotante (`1480×740`) centrada con barra superior `EXPEDIENTE #01 // ARCHIVO HISTÓRICO` y regla temporal inferior. Ideal para intros de capítulo y pantallas de evidencia.
- **Subtítulos:** Franja limpia centrada a `85px` del borde inferior (`rgba(17, 20, 24, 0.86)`).

### Short / Reel (`9:16` — 1080×1920)
- **Zona segura obligatoria:** `x: 120..780px`, `y: 288..1248px`.
- **Layout:** Ficha vertical tipo recorte de caso clínico + sello rojo animado + subtítulos cinéticos debajo de la ficha dentro del límite `y <= 1248px`.

## 5. Audio y Ritmo

- **Voz:** Preset `psico-es-narrador` (`es-ES-AlvaroNeural`) o `psico-es-grave` (`es-MX-JorgeNeural`).
- **Ritmo:** En largo `16:9`, entradas sobrias de `0.45s–0.65s` con retenciones de lectura cómodas (`2.5s–4s` por dato).
