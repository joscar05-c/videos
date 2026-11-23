# Mind Whiteboard Explainer — Style Prompt

**Categoría:** Cognitive Explainers & Diagrams
**Formatos soportados:** `16:9` (1920×1080 @ 30 fps) y `9:16` (1080×1920 @ 30 fps)

> Estética limpia tipo pizarra editorial cálida: papel marfil con cuadrícula tenue de cuaderno científico, trazos de tinta negra dibujados en tiempo real mediante `stroke-dashoffset` SVG, y acentos en azul cobalto y terracota para contrastar "lo que crees que decides" vs. "el atajo cognitivo real". Ideal para explicar sesgos, modelos mentales y hábitos.

## 1. Paleta de Color

| Token | Hex | Uso |
| :--- | :--- | :--- |
| `--bg-paper` | `#F7F4EC` | Fondo cálido papel/pizarra |
| `--grid-line` | `rgba(28, 30, 33, 0.06)` | Cuadrícula técnica sutil |
| `--ink-primary` | `#1C1E21` | Trazos principales y texto |
| `--ink-muted` | `#5C626B` | Anotaciones secundarias |
| `--accent-cobalt` | `#2B59C3` | Mecanismo cerebral / solución |
| `--accent-terracotta` | `#D95D39` | Error cognitivo / trampa mental |

## 2. Tipografía (Bundled HyperFrames)

- **Titulares y conceptos:** `Outfit` (weights 700, 800).
- **Subtítulos / Etiquetas:** `Inter` (weights 500, 700).
- **Fórmulas / Porcentajes / Referencias:** `Space Mono` (weights 400, 700).

## 3. Motivos Visuales y Motion Grammar

- **Trazos SVG progresivos:** Flechas curvas, círculos subrayados, cajas de flujo cognitivo (`Estímulo → Sesgo → Decisión`) dibujándose al ritmo exacto de cada palabra clave (`0.35s–0.7s`, `power2.out`).
- **Tarjetas tipo post-it / ficha:** Borde sólido `2px solid #1C1E21` con sombra desplazada dura (`4px 4px 0 #1C1E21`).
- **Pattern Interrupt:** Cambio puntual a tarjeta invertida (`#1C1E21` fondo con texto `#F7F4EC`) para destacar una estadística o verdad incómoda.

## 4. Reglas Dual-Format (`16:9` vs `9:16`)

### Largo (`16:9` — 1920×1080)
- **Layout:** Diagramas horizontales en 2 o 3 columnas (`Antes` / `Mecanismo` / `Resultado`), aprovechando `1600px` de ancho útil.
- **Subtítulos:** Opcionales en largo o franja limpia inferior `rgba(28, 30, 33, 0.90)` con texto `#F7F4EC`.

### Short / Reel (`9:16` — 1080×1920)
- **Zona segura obligatoria:** Contenido dentro de `x: 120..780px`, `y: 288..1248px`.
- **Layout:** Flujo vertical top-to-bottom (máximo 3 nodos conectados por escena) + palabra clave resaltada en `#2B59C3` o `#D95D39`.

## 5. Audio y Ritmo

- **Voz:** Preset `psico-es-femenina` (`es-MX-DaliaNeural`) o `psico-es-narrador` (`es-ES-AlvaroNeural`).
- **Ritmo:** Cortes claros cada 2–4 segundos en Shorts; cada 15–25 segundos cambio de esquema completo en videos largos.
