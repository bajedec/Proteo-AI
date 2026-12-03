# Historias de Usuario, Criterios de Aceptación y Trazabilidad — Proteo AI

**Proyecto:** Proteo AI (`v1.1.0`) — **Equipo:** Baje de C++
**Fecha de esta revisión documental:** 03/12/2026
**Alcance:** Reconstrucción retrospectiva basada en el código fuente, tests existentes, suite ATDD y commits en `dev` (`93215a2`) / `origin/master` (`e3c7fe4`).

> **Tipos de evidencia:**
> - **Verificado en el repositorio:** código, pruebas, workflow y commits inspeccionados en esta revisión.
> - **Evidencia operativa del equipo de exposición:** `docker compose up --build -d`, contenedor `proteo-ai-web` `healthy`, `GET /health` HTTP `200` y funcionamiento de Planos y Anime dentro del contenedor. No se generaliza a todas las máquinas del equipo.
> - **Reconstrucción retrospectiva:** historias (`HU-01` a `HU-08`), prioridades y estados. No se inventan fechas de compromiso, estimaciones, responsables individuales ni ramas por PBI.

> **Nota sobre evidencia:** Este documento no pretende haber sido redactado antes del desarrollo inicial. Las historias de usuario (`HU-01` a `HU-08`), sus prioridades asociadas en el backlog y la evaluación de estados (`Cumplido` / `Parcial`) reconstruyen retrospectivamente las capacidades realmente implementadas, separando los hechos verificados de los aspectos sin verificación ejecutada.

---

## 1. Historias de usuario y criterios de aceptación

### HU-01 (PBI-01) — Carga de imágenes y selección de modo en interfaz web
- **Historia:** *Como* usuario de Proteo AI, *quiero* elegir entre modo Planos y modo Anime y cargar una imagen `.png`/`.jpg`/`.jpeg` (hasta 10 MB) por clic, arrastre o imagen de ejemplo, *para* preparar mi trabajo visual desde el navegador.
- **Reglas verificadas en código (`templates/index.html`, `static/js/app.js`):**
  - Extensiones permitidas: `.png`, `.jpg`, `.jpeg`; límite máximo `10 MB`; archivo no vacío.
  - Botón de ejemplo carga `/static/img/sample_input.jpg`.
- **Criterios de aceptación (Dado / Cuando / Entonces):**
  - **CA-01.1:** *Dado* que accedo a `GET /`, *cuando* carga la página, *entonces* retorna HTTP `200`, muestra tarjetas `Planos` (activa por defecto) y `Anime`, dropzone `#dropzone` y botón `#loadSampleBtn`.
  - **CA-01.2:** *Dado* un archivo `.pdf` o vacío, *cuando* se envía directamente al backend `/api/process` (sin pasar por la validación del cliente), *entonces* retorna HTTP `400`.
- **Estado (evaluación retrospectiva):** Cumplido en servidor y markup; verificación interactiva del navegador pendiente de E2E.

### HU-02 (PBI-02) — Segmentación semántica local de fachadas (SegFormer-B0)
- **Historia:** *Como* usuario del modo Planos, *quiero* procesar una fotografía de fachada localmente con `SegFormer-B0` y filtrado opcional de fondo, *para* extraer muros, ventanas, puertas y balcones reduciendo ruido visual.
- **Reglas verificadas en código (`src/proteo/planos/service.py`):**
  - Redimensionamiento si lado mayor > `768 px`; segmentación obligatoria con `Marco333/segformer-b0-facade-cmp` (sin respaldo silencioso a Canny puro); fusión con bordes Canny (`50/150`) y cierre morfológico `2×2`.
- **Criterios de aceptación:**
  - **CA-02.1:** *Dado* `tests/fachada_prueba.jpg` y `mode=planos`, *cuando* se envía a `POST /api/process`, *entonces* responde HTTP `200`, `polylines > 0`, `latency >= 0` y genera boceto `.PNG`.
  - **CA-02.2:** *Dado* `isolate_bg=false`, *cuando* se procesa la fachada, *entonces* ejecuta Canny sin filtro bilateral y completa con HTTP `200`.
- **Estado (evaluación retrospectiva):** Cumplido y verificado (`test_planos_service.py`, `test_acceptance_atdd.py` `CA-PLANOS-01`/`02`).

### HU-03 (PBI-03) — Vectorización y descarga en `.DXF`, `.SVG` y `.PNG`
- **Historia:** *Como* usuario CAD, *quiero* ajustar grosor de trazo (`line_weight`) y simplificación RDP (`rdp_tolerance`) y descargar archivos `.DXF`, `.SVG` y `.PNG`, *para* continuar el dibujo en AutoCAD, Blender o Illustrator.
- **Reglas verificadas en código (`src/proteo/planos/service.py`, `src/app.py`):**
  - DXF versión `R2010` (`AC1024`), capa `PROTEO_TRAZOS`, entidades `LWPOLYLINE` cerradas; SVG con `<polygon>` y `stroke-width`; descarga vía `/api/download/{filename}` sanitizada con `os.path.basename`.
- **Criterios de aceptación:**
  - **CA-03.1:** *Dado* un procesamiento `planos` exitoso, *cuando* se descargan `png_url`, `dxf_url` y `svg_url`, *entonces* cada uno responde HTTP `200` con su `Content-Type` (`image/png`, `application/dxf`, `image/svg+xml`), DXF legible por `ezdxf.readfile` con `LWPOLYLINE` y PNG legible por Pillow.
  - **CA-03.2:** *Dado* un nombre inexistente en `/api/download/archivo_fantasma.dxf`, *cuando* se solicita por `GET`, *entonces* responde HTTP `404`.
- **Estado (evaluación retrospectiva):** Cumplido en pruebas automatizadas (apertura visual en software CAD externo no documentada).

### HU-04 (PBI-04) — Transformación fotográfica a ilustración Anime en Hugging Face ZeroGPU
- **Historia:** *Como* usuario del modo Anime, *quiero* transformar una fotografía eligiendo perfil (`general`, `portrait`, `character`, `background`) e hiperparámetros (`seed`, `steps`, `guidance_scale`, `strength`, `controlnet_scale`), *para* obtener una ilustración `.PNG` sin ejecutar modelos SDXL localmente.
- **Reglas verificadas en código (`src/proteo/image/preprocessor.py`, `src/proteo/anime/*`, `src/proteo/clients/huggingface_client.py`):**
  - Corrección EXIF (`exif_transpose`), RGB, escala proporcional max `832×1152`; combinación de plantillas en `prompts/anime/*.txt`; llamada a `per58t/proteo-anime-api` (`/generar_anime`) en subproceso `ANIME_PYTHON` con validación de firma PNG `\x89PNG\r\n\x1a\n`.
- **Criterios de aceptación:**
  - **CA-04.1:** *Dado* una foto JPEG con rotación EXIF `6` (`200×100`), `mode=anime` y `anime_profile=portrait`, *cuando* se procesa con `gradio_client` mockeado, *entonces* envía imagen corregida (`100×200` RGB) con los 8 parámetros oficiales a `/generar_anime`, retorna `dxf_url=null`, `svg_url=null` y permite descargar `.PNG` íntegro (`200 OK`).
  - **CA-04.2 (real manual):** Con `RUN_HF_INTEGRATION=1` en `.venv_anime`, conecta al Space real y valida el PNG devuelto (omitida por defecto en suite automática).
- **Estado (evaluación retrospectiva):** Cumplido con mocks en pruebas automatizadas (`test_huggingface_client.py`, `test_anime_service.py`, `test_acceptance_atdd.py` `CA-ANIME-01`). La integración real con ZeroGPU (`RUN_HF_INTEGRATION=1`) permanece omitida por defecto. El funcionamiento de Anime dentro de Docker fue confirmado por evidencia operativa del equipo de exposición (`HU-07`), no por la suite automática.

### HU-05 (PBI-05) — Validación de parámetros y manejo seguro de errores
- **Historia:** *Como* operador del sistema, *quiero* rechazar entradas/parámetros inválidos y capturar fallos de red, timeouts o ausencias de entorno sin exponer `HF_TOKEN`, *para* mantener seguridad y estabilidad del servicio.
- **Criterios de aceptación:**
  - **CA-05.1:** *Dado* bytes corruptos con extensión `.jpg`, `rdp_tolerance` o `line_weight` fuera de rango, perfil anime inválido o hiperparámetros anime fuera de rango, *cuando* se envía a `/api/process`, *entonces* retorna HTTP `400`.
  - **CA-05.2:** *Dado* entorno anime ausente, error de Space con `HF_TOKEN`, `TimeoutExpired` o salida no-JSON del worker, *cuando* se procesa en `mode=anime`, *entonces* retorna `503`, `502` (sin el token), `504` y `500` respectivamente.
- **Estado (evaluación retrospectiva):** Cumplido (`test_validadores.py`, `test_huggingface_client.py`, `test_acceptance_atdd.py` `CA-PLANOS-03`, `CA-ANIME-02`, `CA-ANIME-03`).

### HU-06 (PBI-06) — Comparador visual, herramientas de lienzo e información técnica
- **Historia:** *Como* usuario que evalúa el resultado, *quiero* alternar vistas (*Comparar*, *Lado a lado*, *Solo boceto*), usar zoom/pan, grilla e inversión de colores y consultar el estado técnico del sistema, *para* inspeccionar el detalle antes de descargar.
- **Criterios de aceptación:**
  - **CA-06.1:** *Dado* `GET /`, *cuando* se inspecciona la interfaz, *entonces* existen los controles `#compareModeView`, `#compareDivider`, `#zoomInBtn`, `#zoomOutBtn`, `#zoomFitBtn`, `#toggleGridBtn`, `#toggleInvertBtn`, `#togglePanBtn`, `#techInfo` y `#aboutDialog`.
  - **CA-06.2:** *Dado* `GET /health` con `HF_TOKEN` configurado, *cuando* se consulta, *entonces* retorna `status="ok"`, `engines=["planos", "anime"]`, metadatos de SegFormer/Space y `anime_auth_mode="hf_token"` sin filtrar el secreto.
- **Estado (evaluación retrospectiva):** Cumplido en servidor y HTML (`test_frontend.py`, `CA-GENERAL-01`); E2E en navegador real pendiente.

### HU-07 (PBI-07) — Despliegue en contenedor Docker con entornos separados
- **Historia:** *Como* integrante de DevOps o evaluador, *quiero* levantar la aplicación con `docker compose up --build -d`, *para* ejecutar Planos (con PyTorch CPU y `SegFormer-B0` precargado) y el worker Anime (`/opt/anime-venv`) de forma reproducible.
- **Criterios de aceptación:**
  - **CA-07.1:** `docker compose config --quiet` valida sin errores en CI.
  - **CA-07.2:** `docker compose up --build -d` levanta el contenedor `proteo-ai-web` en estado `healthy`, con `GET /health` respondiendo HTTP `200`, `./outputs` persistente y ambos modos (**Planos** y **Anime**) operativos dentro del contenedor.
- **Estado (evaluación retrospectiva):** **Cumplido en el equipo de exposición (evidencia operativa aportada por el equipo)** — se ejecutó `docker compose up --build -d`; el contenedor `proteo-ai-web` quedó `healthy`; `GET /health` respondió HTTP `200`; y se confirmó el funcionamiento de Planos y Anime dentro del contenedor. Esta revisión documental no ejecutó Docker ni localizó un log archivado en el repositorio, por lo que se clasifica como evidencia operativa/histórica. No se ha probado en todas las máquinas del equipo.

### HU-08 (PBI-08) — Suite de pruebas, cobertura, linter y CI
- **Historia:** *Como* equipo de ingeniería, *quiero* mantener cobertura ≥ 60 %, `flake8` en 0 errores y ejecución en GitHub Actions sobre `dev` y `master`, *para* asegurar calidad continua en cada PR.
- **Criterios de aceptación:**
  - **CA-08.1:** `flake8 src/ tests/ --max-line-length=120` sin infracciones; `coverage report --fail-under=60` superado. En esta revisión: **86 pruebas ejecutadas (85 OK + 1 omitida)**, cobertura **93 %** y `flake8` **0 errores**.
  - **CA-08.2:** `.github/workflows/ci.yml` se ejecuta en `push` y `pull_request` sobre `dev` y `master`, y valida `docker compose config --quiet`.
- **Estado (evaluación retrospectiva):** Parcial (pendiente prueba unitaria para `src/proteo/planos/download_model.py`, actualmente al 0 %, y pruebas E2E de navegador).

---

## 2. Matriz completa de trazabilidad

| PBI / HU | Archivos y módulos principales | Pruebas unitarias / integración | Pruebas ATDD (`test_acceptance_atdd.py`) | Commits / PRs relevantes en Git |
|---|---|---|---|---|
| **PBI-01 / HU-01** | `templates/index.html`, `static/js/app.js`, `static/img/sample_input.jpg`, `src/app.py` (`index`) | `tests/test_frontend.py` (`test_home_page_renders_successfully`, `test_ui_includes_dual_mode_controls`) | `CA-GENERAL-01` (`test_ca07`) | `78baad6`, `0a4ce85`, `4942928`, `f484f31` |
| **PBI-02 / HU-02** | `src/proteo/planos/service.py`, `src/proteo/planos/download_model.py`, `src/proteo/planos/checkpoints/segformer-b0-facade-cmp/` | `tests/test_planos_service.py` (`test_procesar_plano_genera_archivos_validos`, `test_get_planos_model_info_devuelve_metadatos`) | `CA-PLANOS-01` (`test_ca01`), `CA-PLANOS-02` (`test_ca02`) | `98b7b10`, `b85029d`, `c257bc7` |
| **PBI-03 / HU-03** | `src/proteo/planos/service.py` (`generar_dxf`, `generar_svg`), `src/app.py` (`download_file`) | `tests/test_planos_service.py`, `tests/test_frontend.py` (`test_process_valid_image`, `test_download_*`) | `CA-PLANOS-01` (`test_ca01`), `CA-PLANOS-02` (`test_ca02`) | `78baad6`, `420f38e`, `4942928`, `98b7b10` |
| **PBI-04 / HU-04** | `src/proteo/anime/` (`config.py`, `prompt_manager.py`, `service.py`, `worker.py`), `src/proteo/clients/huggingface_client.py`, `src/proteo/image/preprocessor.py`, `prompts/anime/*.txt`, `src/app.py` (`ejecutar_worker_anime`) | `tests/test_preprocessor.py`, `tests/test_prompt_manager.py`, `tests/test_anime_service.py`, `tests/test_huggingface_client.py`, `tests/test_hf_integration_real.py` (manual) | `CA-ANIME-01` (`test_ca04`) | `4942928`, `98b7b10`, `f484f31`, `c257bc7`, PR #4 (`e3c7fe4`) |
| **PBI-05 / HU-05** | `src/validadores.py`, `src/app.py`, `src/proteo/clients/huggingface_client.py` | `tests/test_validadores.py`, `tests/test_frontend.py` (`test_process_invalid_*`, `test_process_anime_*`), `tests/test_huggingface_client.py` | `CA-PLANOS-03` (`test_ca03`), `CA-ANIME-02` (`test_ca05`), `CA-ANIME-03` (`test_ca06`) | `1b4269b`→`73aa1cc`→`10db2ec`, `01a973a`→`0455c8f`→`30ab603`, `1c942db`→`bce6c66`→`320f701` |
| **PBI-06 / HU-06** | `templates/index.html`, `static/js/app.js`, `src/app.py` (`health_check`) | `tests/test_frontend.py` (`test_redesign_ui_comparator_and_zoom_controls`, `test_health_check_endpoint`) | `CA-GENERAL-01` (`test_ca07`) | `0a4ce85`, `ea9b6a0`, `9d18326`, `b85029d` |
| **PBI-07 / HU-07** | `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `.env.example`, `requirements.txt`, `requirements-anime.txt` | Validación sintáctica `docker compose config --quiet` en CI + evidencia operativa del equipo de exposición (`docker compose up --build -d`, `proteo-ai-web` `healthy`, `/health` `200`, Planos y Anime dentro del contenedor) | — | `2ebf946`, `c257bc7`, `b612466` |
| **PBI-08 / HU-08** | `.github/workflows/ci.yml`, `.coveragerc`, `tests/*.py` | Toda la suite `tests/` (86 ejecutadas: 85 OK + 1 omitida; 93 % cobertura; `flake8` 0 errores) | `tests/test_acceptance_atdd.py` (7/7 correctas) | `b1a2a3a`, `b612466`, PR #2 (`68924fb`), PR #3 (`8e0ddc7`), PR #4 (`e3c7fe4`), PR #1 (`bce6c66`, rama `error-intencional`) |

---

## 3. Criterios de aceptación sin prueba suficiente

| PBI / HU | Criterio o aspecto | Cobertura actual | Vacío identificado |
|---|---|---|---|
| PBI-01 / HU-01 | Validación de cliente (extensión, 10 MB, vacío), quitar imagen y *drag & drop* | Backend cubierto en `test_frontend.py`; IDs presentes en `test_redesign_ui_comparator_and_zoom_controls` | No hay E2E de navegador que ejecute `app.js` |
| PBI-02 / HU-02 | Carga singleton *thread-safe*; `/health` con `planos_model` | `test_get_planos_model_info_devuelve_metadatos` y `test_ca07` validan metadata y `weights_present` | No se prueba concurrencia de la carga única |
| PBI-03 / HU-03 | Apertura visual en AutoCAD/Blender/Illustrator | `ezdxf`, Pillow y FastAPI validan estructura y descargas | Sin evidencia documentada de apertura en software CAD/vectorial externo |
| PBI-04 / HU-04 | Integración real con ZeroGPU | Mock de `gradio_client` en `test_ca04`; `test_hf_integration_real.py` existe | La prueba real está omitida por defecto (`RUN_HF_INTEGRATION=1`); Docker aporta evidencia operativa externa |
| PBI-06 / HU-06 | Comportamiento de comparador, zoom/pan, grilla e inversión | Presencia de IDs y contrato `/health` | No hay E2E de navegador para las interacciones visuales |
| PBI-07 / HU-07 | Ejecución real del contenedor y ambos modos | `docker compose config --quiet` en CI; evidencia del equipo de exposición | No hay prueba automatizada de `up --build`, `healthy`, `/health` ni de Planos/Anime dentro de Docker |
| PBI-08 / HU-08 | Cobertura de `download_model.py` y E2E | 93 % global; 7/7 ATDD | `download_model.py` al 0 %; sin E2E de navegador |

> **Límite de la evidencia Docker:** la ejecución de `docker compose up --build -d`, el estado `healthy` de `proteo-ai-web`, el HTTP `200` de `/health` y el funcionamiento de Planos y Anime dentro del contenedor corresponden al **equipo de exposición**. No se afirma que se haya probado en todas las computadoras del equipo ni que esta revisión documental haya reejecutado Docker.
