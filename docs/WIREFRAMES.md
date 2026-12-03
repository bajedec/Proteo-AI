# Wireframes y Arquitectura Visual Real — Proteo AI

**Proyecto:** Proteo AI (`v1.1.0`) — **Equipo:** Baje de C++
**Fecha de esta revisión documental:** 03/12/2026
**Fuentes reales inspeccionadas:** [`templates/index.html`](../templates/index.html), [`static/js/app.js`](../static/js/app.js) y [`src/app.py`](../src/app.py) (`GET /health`)

> **Aclaración importante:** El historial Git menciona Figma en el commit `0a4ce85` (*"rediseñar frontend con sistema Precision Dark Studio desde Figma"*), pero no existen archivos fuente ni exportaciones de Figma archivados en el repositorio. Por ello, los wireframes siguientes se documentan **exclusivamente a partir de las pantallas, modales y estados reales implementados** en `templates/index.html` y `static/js/app.js`, sin inventar pantallas inexistentes ni atribuirlos como bocetos previos al desarrollo.

> **Evidencia operativa (Docker):** la ejecución de `docker compose up --build -d`, el contenedor `proteo-ai-web` en estado `healthy`, `GET /health` con HTTP `200` y el funcionamiento de Planos y Anime dentro del contenedor fueron verificados por el equipo de exposición. Es evidencia histórica del equipo de exposición; no se generaliza a todas las máquinas ni se deduce de los archivos del repositorio.

---

## 1. Mapa de pantallas y estados reales implementados

La aplicación web es una **Single Page Application** servida en `GET /` con las siguientes vistas y capas modales reales:

1. **Vista Principal — Estación de Trabajo (Estado Planos / por defecto)**
2. **Estado Alternativo de Configuración — Modo Anime**
3. **Estados del Visor de Resultados (`Comparar`, `Lado a lado`, `Solo boceto / Solo ilustración`, `Procesando`)**
4. **Diálogo Modal `Acerca de PROTEO AI` (`<dialog id="aboutDialog">`) y notificaciones flotantes (`#toastContainer`)**

---

## 2. Wireframe 1 — Pantalla Principal: Estación de Trabajo (Modo Planos)

Layout de dos columnas en escritorio (`grid-template-columns: 390px minmax(0, 1fr)`, apilado en pantallas `≤ 920px`):

```text
+---------------------------------------------------------------------------------------------------+
| [P] PROTEO AI        [Archivo: #activeProjectLabel]   (*) Activo (#statusPill)   [GitHub] [(i)]   |
+-----------------------------------+---------------------------------------------------------------+
| PANEL DE CONFIGURACION (390px)    | COLUMNA DE RESULTADO                                          |
|                                   |                                                               |
| [00] Modo de trabajo              | +-----------------------------------------------------------+ |
| +---------------+---------------+ | | RESULTADO / Boceto tecnico        [Listo]  [--- s]      | |
| | (v) Planos    | ( ) Anime     | | | [Comparar | Lado a lado | Solo boceto] [-][100%][+][Ajustar]| |
| | Lineas 2D     | Ilustracion   | | |                             [Grilla][Invertir][Mover]       | |
| +---------------+---------------+ | | +-------------------------------------------------------+ | |
| * Motor local · OpenCV             | | |                   [ Estado vacio #viewportEmpty ]     | | |
|                                   | | |   Tu resultado aparecera aqui                         | | |
| [01] Imagen de entrada            | | |   [ Cargar imagen de ejemplo (#emptySampleBtn) ]      | | |
| +-------------------------------+ | | +-------------------------------------------------------+ | |
| |  Arrastra tu imagen aqui      | | | Sin resultado todavia (#resultName)          [ --- ]    | |
| |  PNG o JPG · max 10 MB        | | +-----------------------------------------------------------+ |
| |  [ Probar con un ejemplo ]    | |                                                               |
| +-------------------------------+ | +-----------------------------------------------------------+ |
| (#fileError si invalido)          | | DESCARGAS / Archivos generados          DXF R2010·SVG·PNG | |
|                                   | | +----------------+ +----------------+ +-----------------+ | |
| [02] Configuracion (#planos...)   | | | [DXF] AutoCAD  | | [SVG] Vector   | | [PNG] Boceto    | | |
| Estilo: [Plano CAD|Minimo|Manga]  | | | [Desc. .DXF]   | | [Desc. .SVG]   | | [Desc. .PNG]    | | |
| Grosor del trazo        [1.50 pt] | | +----------------+ +----------------+ +-----------------+ | |
| o-------------------------------  | +-----------------------------------------------------------+ |
| Simplificacion CAD      [e 1.20]  |                                                               |
| o-------------------------------  | +-----------------------------------------------------------+ |
| [Aislar el sujeto]          [ON]  | | (i) Informacion tecnica (#techInfo - colapsable)       [v]| |
|                                   | +-----------------------------------------------------------+ |
| [ * Generar boceto tecnico ]      |                                                               |
|       Ctrl + Enter para generar   |                                                               |
+-----------------------------------+---------------------------------------------------------------+
| [P] PROTEO AI · Baje de C++   Del pixel al plano...                     [v1.1.0] [Acerca de]      |
+---------------------------------------------------------------------------------------------------+
```

### Componentes reales verificados en esta vista
- **Header (`header.app-header`):** marca `PROTEO AI`, `#activeProjectLabel`, `#statusPill` (`Activo` / `Procesando` / `Error`), enlace a GitHub y `#aboutBtn`.
- **Paso 00 (`data-engine-mode`):** selector tipo radio entre `planos` y `anime`, más `#engineModeBadge` (valor inicial en HTML: `Motor local · OpenCV`; actualizado al inicializar `app.js` a `Motor local · SegFormer-B0 + OpenCV`).
- **Paso 01 (`#dropzone`):** alterna `#dropzoneEmpty` (con `#loadSampleBtn`) y `#dropzonePreview` (miniatura `#uploadPreviewImg`, `#fileNameLabel`, `#fileSpecsLabel`, `#removeFileBtn`), más alerta `#fileError`.
- **Paso 02 (`#planosControlsGroup`):** botones `.style-preset-btn` (`blueprint`, `minimal`, `manga`), sliders `#lineWeightInput` (`0.5–4.0`) y `#rdpInput` (`0.4–3.0`), y switch `#toggleBg`.
- **Descargas (`#downloadsGrid`):** tarjetas `#downloadCardDxf`, `#downloadCardSvg` y `#downloadCardPng` con botones `#downloadDxf`, `#downloadSvg` y `#downloadPng` (deshabilitados hasta generar resultado).
- **Información técnica (`details#techInfo`):** 8 campos. `#techVersion`, `#techSpace`, `#techApi` y `#techAuth` se llenan desde `GET /health`; `#techMode` y `#techEngine` dependen del modo activo; `#footerZoomStatus` refleja el zoom; `#techStatus` refleja el estado de procesamiento.

---

## 3. Wireframe 2 — Estado Alternativo: Modo Anime (`#animeControlsGroup`)

Al seleccionar la tarjeta `Anime` (`data-engine-mode="anime"`), `updateModeControls()` en `static/js/app.js` oculta `#planosControlsGroup`, muestra `#animeControlsGroup` y adapta tanto el visor como la sección de descargas:

```text
+-----------------------------------+---------------------------------------------------------------+
| [00] Modo de trabajo              | RESULTADO / Ilustracion anime          [Listo]  [--- s]       |
| [ ] Planos      (v) Anime         | [Comparar | Lado a lado | Solo ilustracion]                   |
| * Motor remoto · ZeroGPU          | ...                                                           |
|                                   +---------------------------------------------------------------+
| [02] Configuracion (#anime...)    | DESCARGAS / Archivos generados                PNG · ilustr. |
| Perfil de ilustracion             | +-----------------------------------------------------------+ |
| +---------------+---------------+ | | [PNG] Ilustracion final                                   | |
| | (v) General   | ( ) Retrato   | | |       Imagen PNG en alta calidad                          | |
| | ( ) Personaje | ( ) Paisaje   | | |                       [ Descargar .PNG (#downloadPng) ]   | |
| +---------------+---------------+ | +-----------------------------------------------------------+ |
| #profileHint                      | Nota (#exportNote): El modo Anime entrega una unica PNG.      |
|                                   |                                                               |
| [v] Configuracion avanzada        |                                                               |
|   Semilla (#animeSeedInput)       |                                                               |
|   Pasos (10-50)      [35]         |                                                               |
|   Guidance (1-15)    [7.0]        |                                                               |
|   Strength (0.1-1.0) [0.75]       |                                                               |
|   ControlNet (0-1.5) [0.65]       |                                                               |
| [ * Generar ilustracion anime ]   |                                                               |
+-----------------------------------+---------------------------------------------------------------+
```

---

## 4. Wireframe 3 — Modos de Visor y Overlay de Procesamiento

Dentro de `#viewportCanvas`, cuando existe una imagen cargada (`#canvasTransformLayer` visible):

```text
MODO 1: COMPARAR (#compareModeView)       MODO 2: LADO A LADO (#splitGridView)
+-----------------------------------+     +----------------+ +----------------+
| [ORIGINAL]  |       [RESULTADO]   |     | [ORIGINAL]     | | [RESULTADO]    |
|             |                     |     |                | |                |
|   Foto     <|>   Boceto / Anime   |     |   #previewInput| | #previewOutput |
|             |  (#compareDivider)  |     |                | |                |
+-----------------------------------+     +----------------+ +----------------+

MODO 3: SOLO RESULTADO (#splitGridView.is-single)  OVERLAY PROCESANDO (#processingOverlay)
+-----------------------------------+     +-----------------------------------+
| [RESULTADO]                       |     | ========== scan-line ============ |
|          #previewOutput           |     |   (O) Procesando tu imagen...     |
|                                   |     |   #processingText / Subtext       |
+-----------------------------------+     +-----------------------------------+
```

- **Controles de lienzo:** `#zoomOutBtn`, `#zoomResetPill`, `#zoomInBtn`, `#zoomFitBtn`, `#toggleGridBtn` (alterna la opacidad de `#cadGridOverlay`, cuyo fondo usa `.cad-grid-bg`), `#toggleInvertBtn` (aplica `.sketch-inverted` a las imágenes de resultado) y `#togglePanBtn` (o barra espaciadora).
- **Notificaciones (`#toastContainer`):** esquina inferior derecha para mensajes `success`, `error`, `warning` e `info`.

---

## 5. Wireframe 4 — Modal "Acerca de PROTEO AI" (`<dialog id="aboutDialog">`) y Fallback `<noscript>`

```text
+-------------------------------------------------------+
| [P] PROTEO AI                                    [ X ]|
|     Producto de Baje de C++                           |
|                                                       |
| PROTEO AI convierte fotografias en dos resultados...  |
|                                                       |
| +------------------------+ +------------------------+ |
| | EQUIPO                 | | ENFOQUE                | |
| | Baje de C++            | | Procesamiento visual.. | |
| +------------------------+ +------------------------+ |
| | MODO PLANOS             | | MODO ANIME              | |
| | SegFormer-B0 · OpenCV · DXF/SVG | | Gradio · Hugging Face ZeroGPU | |
| +------------------------+ +------------------------+ |
| Proyecto academico de la Universidad Continental...   |
+-------------------------------------------------------+
```

- **Estado `<noscript>`:** si el navegador tiene JavaScript deshabilitado, muestra el aviso centrado: *"PROTEO AI necesita JavaScript para procesar imágenes."*
- **Nota de auditoría sobre `aboutDialog`:** la nota final del diálogo (línea 1977 de `templates/index.html` en esta revisión) menciona `CREDITS.md`, archivo que actualmente no existe en la raíz del repositorio. Es una inconsistencia de la UI detectada en la auditoría; no se modificó `templates/index.html` por el alcance de esta revisión documental.

---

## 6. Trazabilidad UI ↔ Pruebas automatizadas

| Elemento / Pantalla real | Selectores / IDs verificados | Pruebas que los comprueban |
|---|---|---|
| Selector de modos y controles Planos/Anime | `#engineModeBadge`, `#planosControlsGroup`, `#animeControlsGroup`, `#animeSeedInput`, `#animeStepsInput`, `#animeGuidanceInput`, `#animeStrengthInput`, `#animeControlnetInput`, `#animeAdvanced` | `tests/test_frontend.py` (`test_redesign_ui_comparator_and_zoom_controls`, `test_ui_includes_dual_mode_controls`) |
| Comparador, Zoom/Pan y herramientas de lienzo | `#compareModeView`, `#compareDivider`, `#compareBeforeImg`, `#compareAfterImg`, `#zoomInBtn`, `#zoomOutBtn`, `#zoomFitBtn`, `#toggleGridBtn`, `#toggleInvertBtn`, `#togglePanBtn` | `tests/test_frontend.py` (`test_redesign_ui_comparator_and_zoom_controls`) |
| Descargas, ficha técnica, modal y toasts | `#downloadDxf`, `#downloadSvg`, `#downloadPng`, `#techInfo`, `#aboutDialog`, `#toastContainer`, `#loadSampleBtn` | `tests/test_frontend.py` (`test_redesign_ui_comparator_and_zoom_controls`) |
| Integración de estado `/health` hacia `#techInfo` | `GET /health` (`engines`, `planos_model`, `anime_space_id`, `anime_api_name`, `anime_auth_mode`) | `tests/test_frontend.py` (`test_health_check_endpoint`), `tests/test_acceptance_atdd.py` (`CA-GENERAL-01`) |

> **Nota de trazabilidad con el Product Backlog:** Las vistas documentadas cubren retrospectivamente `PBI-01`, `PBI-03`, `PBI-04` y `PBI-06`. El despliegue en el contenedor `proteo-ai-web` (`healthy`, `/health` `200`) con ambos modos operativos fue verificado por el **equipo de exposición** y se conserva como evidencia operativa histórica (`PBI-07`); no se afirma cobertura sobre todas las máquinas del equipo ni se deduce de los archivos del repositorio.

> **Límite de verificación UI:** las pruebas automatizadas de `tests/test_frontend.py` comprueban presencia de IDs y contrato de `/health`, no la interacción real de comparador, zoom/pan, grilla, inversión o descargas en un navegador. No existe E2E de navegador en la suite actual.
