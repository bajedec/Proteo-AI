# Product Backlog (Reconstrucción Retrospectiva) — Proteo AI

**Proyecto:** Proteo AI (`v1.1.0`) — **Equipo:** Baje de C++
**Asignatura:** Construcción de Software — Universidad Continental
**Fecha de esta revisión documental:** 03/12/2026
**Estado Git verificado:** `HEAD` de `dev` = `93215a2` (= `origin/dev`); `origin/master` = `e3c7fe4`; rama local `master` = `c257bc7`. PRs #1–#4 fusionados en el historial (`bce6c66`, `68924fb`, `8e0ddc7`, `e3c7fe4`).

> **Tipos de evidencia (para no mezclar fuentes):**
> 1. **Verificado en el repositorio:** código, pruebas, workflow y commits inspeccionados en esta revisión.
> 2. **Evidencia operativa aportada por el equipo:** ejecución de Docker en el equipo de exposición (`docker compose up --build -d`, contenedor `proteo-ai-web` en estado `healthy`, `GET /health` con HTTP `200`, y funcionamiento de Planos y Anime dentro del contenedor). Es evidencia histórica del equipo de exposición; no se infiere para todas las máquinas del equipo.
> 3. **Reconstrucción retrospectiva:** identificadores (`PBI-01` a `PBI-08`), nombres, prioridades sugeridas, historias de usuario y asignación de estados (`Cumplido` / `Parcial`). En el repositorio no existían documentos previos de Product Backlog, tableros, estimaciones ni actas de Sprint Planning; las ramas observadas son `dev`, `master`, `main` y `error-intencional`.
>
> No se inventan fechas de compromiso, estimaciones, responsables individuales ni ramas por PBI. Los commits se citan por hash y mensaje, sin atribuir autoría individual.


---

## 1. Resumen del Product Backlog

| ID | Nombre del PBI | Prioridad (reconstruida retrospectivamente) | Estado actual (evaluación retrospectiva) | Respaldo principal en pruebas / verificación |
|---|---|---|---|---|
| **PBI-01** | Interfaz web y carga de imágenes | Alta | Cumplido (verificación DOM real en navegador pendiente) | `tests/test_frontend.py`, `tests/test_acceptance_atdd.py` (`CA-GENERAL-01`) |
| **PBI-02** | Procesamiento local de fachadas con SegFormer-B0 | Alta | Cumplido | `tests/test_planos_service.py`, `tests/test_acceptance_atdd.py` (`CA-PLANOS-01`, `CA-PLANOS-02`) |
| **PBI-03** | Vectorización y exportación CAD (`.DXF`, `.SVG`, `.PNG`) | Alta | Cumplido (inspección manual en AutoCAD externo no documentada) | `tests/test_planos_service.py`, `tests/test_frontend.py`, `tests/test_acceptance_atdd.py` (`CA-PLANOS-01`) |
| **PBI-04** | Transformación a ilustración Anime vía Hugging Face ZeroGPU | Alta | Cumplido con mocks en la suite automática; integración real opcional (`RUN_HF_INTEGRATION=1`) omitida por defecto. Funcionamiento en Docker confirmado por evidencia operativa del equipo de exposición | `tests/test_huggingface_client.py`, `tests/test_anime_service.py`, `tests/test_acceptance_atdd.py` (`CA-ANIME-01`), `tests/test_hf_integration_real.py` (manual) |
| **PBI-05** | Validación de entradas y manejo resiliente de errores | Alta | Cumplido | `tests/test_validadores.py`, `tests/test_acceptance_atdd.py` (`CA-PLANOS-03`, `CA-ANIME-02`, `CA-ANIME-03`) |
| **PBI-06** | Herramientas de visualización, comparación e información técnica | Media | Cumplido en HTML/JS (sin E2E automatizado en navegador real) | `tests/test_frontend.py` (`test_redesign_ui_comparator_and_zoom_controls`, `test_ui_includes_dual_mode_controls`) |
| **PBI-07** | Despliegue reproducible con Docker y Docker Compose | Media | Cumplido en el equipo de exposición; no probado en todas las máquinas del equipo | `.github/workflows/ci.yml` (`docker compose config --quiet`) y evidencia operativa del equipo de exposición (`proteo-ai-web` `healthy`, `/health` `200`, Planos y Anime) |
| **PBI-08** | Pruebas automatizadas, calidad PEP8 y CI/CD | Alta | Parcial (TDD y ATDD implementados; falta E2E de navegador y `download_model.py` al 0 % de cobertura) | `.github/workflows/ci.yml`, `tests/*.py` (86 ejecutadas: 85 OK + 1 omitida, 93 % de cobertura, 0 errores `flake8`) |

---

## 2. Detalle de elementos del Product Backlog (PBIs)

### PBI-01 — Interfaz web y carga de imágenes
- **Descripción:** Proveer una estación de trabajo web responsiva servida desde FastAPI (`GET /`) que permita seleccionar el modo de trabajo (`Planos` o `Anime`), cargar fotografías `.png`/`.jpg`/`.jpeg` mediante selector o *drag & drop*, cargar una imagen de ejemplo incluida (`/static/img/sample_input.jpg`) y disparar el procesamiento hacia `/api/process`. La interfaz actual es una evolución de dos columnas del rediseño denominado «Precision Dark Studio» en el commit `0a4ce85`; ese nombre no aparece en la UI vigente.
- **Historia de usuario:** *Como* usuario final (arquitecto, diseñador o ilustrador), *quiero* subir o arrastrar una fotografía en una interfaz web clara con validación inmediata, *para* iniciar la conversión a plano 2D o ilustración anime sin usar comandos de terminal.
- **Prioridad:** Alta (reconstruida retrospectivamente).
- **Criterios de aceptación verificables:**
  1. `GET /` responde `200 OK` con controles diferenciados para modos `planos` y `anime`, dropzone, imagen de ejemplo y botón principal de ejecución.
  2. La UI valida en cliente extensión (`.png`, `.jpg`, `.jpeg`), archivo no vacío y tamaño máximo `10 MB` mostrando alerta y *toast*.
  3. Permite quitar la imagen cargada y limpiar estado/resultados previos.
- **Estado actual (evaluación retrospectiva):** **Cumplido** en backend/plantilla/JS; **pendiente** prueba automatizada en navegador real (Playwright/Selenium) para interacciones DOM de `app.js`.
- **Evidencia técnica:** `templates/index.html`, `static/js/app.js`, `static/img/sample_input.jpg`, `src/app.py` (`index`), `tests/test_frontend.py`, `tests/test_acceptance_atdd.py` (`test_ca07_salud_y_ui_exponen_ambos_motores_sin_secretos`). Commits: `78baad6`, `0a4ce85`, `4942928`, `f484f31`.

### PBI-02 — Procesamiento local de fachadas con SegFormer-B0
- **Descripción:** Ejecutar localmente sobre CPU (o CUDA si está disponible) el modelo preentrenado `Marco333/segformer-b0-facade-cmp` (arquitectura SegFormer-B0, `model.safetensors` de 14 888 896 bytes ≈ 14.2 MiB) para segmentar fachadas en 6 clases (`background`, `facade_wall`, `window`, `door`, `balcony`, `vegetation_occluder`), combinar los límites semánticos con detección de bordes Canny (con filtrado bilateral opcional `isolate_bg`) y devolver un mapa de líneas limpio.
- **Historia de usuario:** *Como* usuario del modo Planos, *quiero* que el sistema identifique automáticamente muros, ventanas, puertas y balcones de una fachada de forma local, *para* reducir el ruido de cielo, vegetación o sombras sin depender de una GPU externa ni de internet.
- **Prioridad:** Alta (reconstruida retrospectivamente).
- **Criterios de aceptación verificables:**
  1. `procesar_plano` carga el modelo en patrón singleton thread-safe desde `src/proteo/planos/checkpoints/segformer-b0-facade-cmp` sin fallback silencioso a Canny puro si el modelo falla.
  2. `GET /health` reporta `planos_model` con `repo_id="Marco333/segformer-b0-facade-cmp"`, `task="semantic-segmentation"` y `weights_present=true`.
  3. Ante `tests/fachada_prueba.jpg`, `POST /api/process` (`mode=planos`) responde `200 OK` con `polylines > 0` y latencia reportada.
- **Estado actual (evaluación retrospectiva):** **Cumplido**.
- **Evidencia técnica:** `src/proteo/planos/service.py`, `src/proteo/planos/download_model.py`, `src/proteo/planos/checkpoints/segformer-b0-facade-cmp/`, `tests/test_planos_service.py`, `tests/test_acceptance_atdd.py` (`test_ca01_planos_fachada_real_genera_png_dxf_svg`, `test_ca02_planos_sin_aislamiento_y_rdp_personalizado`). Commits: `98b7b10`, `b85029d`, `c257bc7`.

### PBI-03 — Vectorización y exportación CAD (`.DXF`, `.SVG`, `.PNG`)
- **Descripción:** Convertir los contornos detectados en polilíneas cerradas simplificadas con Ramer-Douglas-Peucker (`cv2.approxPolyDP` con `rdp_tolerance`), exportar plano AutoCAD `R2010` (`AC1024`) en capa `PROTEO_TRAZOS` (`LWPOLYLINE`), gráfico vectorial `.SVG` con `line_weight` configurable e imagen raster `.PNG`, exponiendo su descarga segura vía `GET /api/download/{filename}`.
- **Historia de usuario:** *Como* modelador 3D o usuario de CAD, *quiero* descargar simultáneamente el resultado en formatos `.DXF`, `.SVG` y `.PNG`, *para* importarlo directamente en AutoCAD, Blender o Illustrator.
- **Prioridad:** Alta (reconstruida retrospectivamente).
- **Criterios de aceptación verificables:**
  1. El archivo `.DXF` descargado abre sin errores con `ezdxf.readfile`, corresponde a versión `AC1024`, contiene la capa `PROTEO_TRAZOS` y al menos una entidad `LWPOLYLINE`.
  2. El `.SVG` contiene `<svg`, `<polygon` y el atributo `stroke-width` solicitado; el `.PNG` posee firma binaria válida y es legible por Pillow.
  3. `GET /api/download/{filename}` sanitiza rutas con `os.path.basename` y devuelve `404` si el archivo no existe.
- **Estado actual (evaluación retrospectiva):** **Cumplido** a nivel de pruebas automatizadas (`ezdxf`, Pillow y FastAPI); **no hay evidencia documental** de pruebas de apertura visual en AutoCAD comercial dentro del repo.
- **Evidencia técnica:** `generar_dxf`, `generar_svg` en `src/proteo/planos/service.py`, `download_file` en `src/app.py`, `tests/test_planos_service.py`, `tests/test_frontend.py`, `tests/test_acceptance_atdd.py` (`CA-PLANOS-01`, `CA-PLANOS-02`).

### PBI-04 — Transformación a ilustración Anime vía Hugging Face ZeroGPU
- **Descripción:** Preprocesar fotografías en local (corrección de orientación EXIF, conversión a RGB y escalado proporcional hasta `832×1152`), construir prompts positivos/negativos desde plantillas externas (`prompts/anime/*.txt`) según perfil (`general`, `portrait`, `character`, `background`) y ejecutar la llamada al Space `per58t/proteo-anime-api` (`/generar_anime` con 8 argumentos oficiales) mediante `gradio_client` en el entorno aislado `.venv_anime` / `/opt/anime-venv`, entregando una imagen `.PNG` descargable. El Space es público por defecto y admite `HF_TOKEN` opcional; el modo de autenticación se reporta en `/health`.
- **Historia de usuario:** *Como* creador o artista digital, *quiero* transformar una fotografía en ilustración de estilo anime eligiendo un perfil y parámetros de generación sin instalar modelos pesados en mi equipo, *para* obtener una imagen `.PNG` estilizada en pocos clics.
- **Prioridad:** Alta (reconstruida retrospectivamente).
- **Criterios de aceptación verificables:**
  1. `prepare_image_for_remote` corrige rotación EXIF (`Orientation=6`), convierte a `RGB` y preserva relación de aspecto.
  2. `HuggingFaceAnimeClient` envía los 8 parámetros oficiales a `/generar_anime` (`input_img`, `prompt`, `negative_prompt`, `strength`, `controlnet_scale`, `guidance_scale`, `steps`, `seed`) y valida firma PNG del resultado.
  3. `POST /api/process` (`mode=anime`) retorna `dxf_url=null`, `svg_url=null` y `png_url` descargable con `200 OK`.
- **Estado actual (evaluación retrospectiva):** **Cumplido con mocks en pruebas automatizadas** (`tests/test_huggingface_client.py`, `tests/test_anime_service.py`, `tests/test_acceptance_atdd.py` `CA-ANIME-01`). La prueba directa contra ZeroGPU (`tests/test_hf_integration_real.py`) permanece omitida por defecto (`RUN_HF_INTEGRATION=1`) para no consumir cuota en CI. El funcionamiento de Anime dentro de Docker fue confirmado por **evidencia operativa del equipo de exposición** (ver `PBI-07`); no lo demuestra la suite automática ni se generaliza a otras máquinas.
- **Evidencia técnica:** `src/proteo/anime/` (`config.py`, `prompt_manager.py`, `service.py`, `worker.py`), `src/proteo/clients/huggingface_client.py`, `src/proteo/image/preprocessor.py`, `prompts/anime/*.txt`, `requirements-anime.txt`, `src/app.py` (`ejecutar_worker_anime`). Commits: `4942928`, `98b7b10`, `f484f31`, `c257bc7`, PR #4 (`e3c7fe4`).

### PBI-05 — Validación de entradas y manejo resiliente de errores
- **Descripción:** Centralizar validadores de dominio para extensiones, tamaño máximo (`10 MB`, no vacío), modos (`planos`, `anime`), parámetros CAD (`line_weight`, `rdp_tolerance`) e hiperparámetros Anime (`anime_profile`, `seed`, `steps`, `strength`, `guidance_scale`, `controlnet_scale`), además de mapear fallos externos/worker a códigos HTTP claros (`400`, `404`, `500`, `502`, `503`, `504`) sin filtrar `HF_TOKEN`.
- **Historia de usuario:** *Como* desarrollador y operador de Proteo AI, *quiero* validar estrictamente toda entrada y encapsular errores de red, timeouts o secretos, *para* proteger la estabilidad del servidor y ofrecer mensajes claros al usuario.
- **Prioridad:** Alta (reconstruida retrospectivamente).
- **Criterios de aceptación verificables:**
  1. Extensiones inválidas, archivos vacíos, > 10 MB, imágenes corruptas o parámetros fuera de rango responden HTTP `400`.
  2. Errores remotos/Space responden `502`, entorno ausente `503`, timeout de worker `504` y salida corrupta `500`, enmascarando cualquier `HF_TOKEN` (`***`).
- **Estado actual (evaluación retrospectiva):** **Cumplido** (`src/validadores.py` al 99 % de cobertura). *Nota QA:* `steps`, `strength`, `guidance_scale` y `controlnet_scale` se validan dentro de `AnimeService` (subproceso) en lugar de validarse antes de lanzar `subprocess.run` en `src/app.py`, devolviendo igualmente `400`.
- **Evidencia técnica:** `src/validadores.py`, `src/app.py`, `src/proteo/clients/huggingface_client.py` (`_redact_secret`), `tests/test_validadores.py`, `tests/test_huggingface_client.py`, `tests/test_acceptance_atdd.py` (`CA-PLANOS-03`, `CA-ANIME-02`, `CA-ANIME-03`). Commits TDD: `1b4269b`→`73aa1cc`→`10db2ec`, `01a973a`→`0455c8f`→`30ab603`, `1c942db`→`bce6c66`→`320f701`.

### PBI-06 — Herramientas de visualización, comparación e información técnica
- **Descripción:** Incorporar en el visor de resultados tres modos de inspección (*Comparar* con cortina deslizable por puntero y teclado, *Lado a lado* y *Solo boceto/ilustración*), controles de Zoom (`−`, `100%`, `+`, `Ajustar`, rueda del ratón), desplazamiento (*Mover* / `Espacio`), grilla CAD alternable, inversión de polaridad, panel colapsable *Información técnica* (versión, Space y autenticación desde `GET /health`; modo, motor, zoom y estado desde el cliente), diálogo modal *Acerca de* y notificaciones toast.
- **Historia de usuario:** *Como* usuario que inspecciona un boceto o ilustración generada, *quiero* comparar el antes/después, hacer zoom, activar grilla o invertir colores directamente en pantalla, *para* evaluar la calidad del resultado antes de descargarlo.
- **Prioridad:** Media (reconstruida retrospectivamente).
- **Criterios de aceptación verificables:**
  1. `GET /` incluye todos los elementos de comparador, zoom/pan, grilla, inversión, ficha técnica y modal `aboutDialog`.
  2. `GET /health` expone versión, motores, metadatos de SegFormer y configuración pública del Space sin secretos; `loadServiceInfo()` en `static/js/app.js` consume versión, Space, endpoint y modo de autenticación.
- **Estado actual (evaluación retrospectiva):** **Cumplido** en HTML/JS y verificado a nivel de presencia de IDs y contrato `/health`; **pendiente** verificación automatizada de interacción visual en navegador real.
- **Evidencia técnica:** `templates/index.html`, `static/js/app.js`, `tests/test_frontend.py` (`test_redesign_ui_comparator_and_zoom_controls`, `test_health_check_endpoint`, `test_ui_includes_dual_mode_controls`), `tests/test_acceptance_atdd.py` (`CA-GENERAL-01`). Commits: `0a4ce85`, `ea9b6a0`, `9d18326`, `b85029d`.

### PBI-07 — Despliegue reproducible con Docker y Docker Compose
- **Descripción:** Empaquetar Proteo AI en una imagen `python:3.11-slim` con PyTorch CPU, dependencias de Planos, entorno aislado `/opt/anime-venv` (`requirements-anime.txt`), precarga opcional de `SegFormer-B0` en build (`PRELOAD_MODEL=true`), usuario no-root `appuser`, `HEALTHCHECK` sobre `/health` y volumen persistente `./outputs:/app/outputs` en `docker-compose.yml`.
- **Historia de usuario:** *Como* encargado de DevOps o evaluador del sistema, *quiero* construir y ejecutar todo el sistema mediante `docker compose up --build`, *para* garantizar portabilidad sin instalar manualmente dos entornos Python locales.
- **Prioridad:** Media (reconstruida retrospectivamente).
- **Criterios de aceptación verificables:**
  1. `docker compose up --build -d` construye y levanta el contenedor `proteo-ai-web` en estado `healthy`.
  2. `GET /health` responde HTTP `200` desde el contenedor y ambos modos (**Planos** y **Anime**) operan correctamente sin instalar PyTorch CUDA ni pesos SDXL/ControlNet/MiDaS.
  3. `docker compose config --quiet` valida sin errores en CI y `./outputs:/app/outputs` conserva persistencia.
- **Estado actual (evaluación retrospectiva):** **Cumplido en el equipo de exposición (evidencia operativa aportada por el equipo).** Se ejecutó `docker compose up --build -d`; el contenedor `proteo-ai-web` quedó en estado `healthy`; `GET /health` respondió HTTP `200`; y se confirmó el funcionamiento de **Planos** y **Anime** dentro del contenedor. Esta auditoría documental no ejecutó Docker ni encontró un log de esa ejecución archivado en el repositorio, por lo que la evidencia se clasifica como **operativa/histórica del equipo de exposición**, no como reproducción automática. *Límite de alcance:* no se ha probado en todas las computadoras del equipo.
- **Evidencia técnica:** `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `.env.example`, `.github/workflows/ci.yml` (`docker compose config --quiet`) y evidencia operativa del equipo de exposición (`docker compose up --build -d`, `proteo-ai-web` `healthy`, `/health` `200`, Planos y Anime dentro del contenedor). Commits: `2ebf946`, `c257bc7`, `b612466`.

### PBI-08 — Pruebas automatizadas, calidad PEP8 y CI/CD
- **Descripción:** Mantener suite de pruebas unitarias, de integración y aceptación ATDD con `unittest`, medir cobertura sobre `src/` con mínimo `60 %` (`.coveragerc`), validar estilo PEP8 con `flake8 --max-line-length=120` y ejecutar el flujo automático en GitHub Actions sobre `dev` y `master`.
- **Historia de usuario:** *Como* equipo de desarrollo y QA, *quiero* ejecutar pruebas automatizadas, cobertura y linter en local y en CI, *para* detectar regresiones antes de integrar cambios en `dev` y `master`.
- **Prioridad:** Alta (reconstruida retrospectivamente).
- **Criterios de aceptación verificables:**
  1. `flake8 src/ tests/ --max-line-length=120` finaliza con 0 errores.
  2. `coverage run -m unittest discover -s tests -v` supera el `60 %` mínimo sin fallos (con la prueba real `RUN_HF_INTEGRATION` excluida del CI).
  3. `.github/workflows/ci.yml` se ejecuta en `push` y `pull_request` sobre `dev` y `master`.
- **Estado actual (evaluación retrospectiva):** **Parcial** — en la revisión actual con `.venv` se ejecutaron **86 pruebas: 85 OK + 1 omitida** (`tests/test_hf_integration_real.py`, condicionada a `RUN_HF_INTEGRATION=1`), cobertura **93 %** y `flake8` **0 errores**. Sigue pendiente cubrir `src/proteo/planos/download_model.py` (`0 %`) y automatizar pruebas E2E en navegador real.
- **Evidencia técnica:** `.github/workflows/ci.yml`, `.coveragerc`, `tests/*.py` (9 archivos de pruebas), `docs/INFORME_EJECUCION_ATDD.md`. Commits: `b1a2a3a`, `b612466`, PR #2 (`68924fb` / `d062709`), PR #4 (`e3c7fe4` / `93215a2`).

---

## 3. Trazabilidad y criterios con evidencia insuficiente

### 3.1 Trazabilidad comprobada
- Los ocho PBIs tienen al menos un archivo fuente real, una prueba automatizada y commits existentes en el historial (verificados con `git cat-file -e`).
- La suite completa se reproduce en esta revisión: **86 pruebas ejecutadas, 85 correctas y 1 omitida**; cobertura **93 %**; `flake8` **0 errores**.
- Las pruebas ATDD son **7/7 correctas** (`test_ca01` a `test_ca07`) y cubren el flujo Planos, el flujo Anime mockeado, validaciones, errores operativos y el contrato `/health` sin secretos.
- `GET /health` devuelve `version`, `engines`, `planos_model`, `anime_space_id`, `anime_api_name` y `anime_auth_mode`; no devuelve `HF_TOKEN`.

### 3.2 Criterios que aún no tienen prueba suficiente
| PBI | Criterio / aspecto | Evidencia disponible | Vacío identificado |
|---|---|---|---|
| PBI-01 | Validación de cliente (extensión, 10 MB, archivo vacío), quitar imagen y *drag & drop* | Pruebas de backend en `tests/test_frontend.py`; IDs presentes en el HTML | No hay E2E real de navegador que ejercite `app.js` |
| PBI-02 | Carga singleton thread-safe y metadata expuesta en `/health` | `test_planos_service.py` valida metadata; `test_ca07` verifica `planos_model.weights_present` | No hay prueba de concurrencia sobre la carga única del modelo |
| PBI-03 | Apertura visual de DXF/SVG en software CAD/vectorial comercial | `ezdxf`, Pillow y FastAPI validan estructura y descarga | No hay evidencia documentada de apertura en AutoCAD, Blender o Illustrator |
| PBI-04 | Integración directa con Hugging Face ZeroGPU | Mock de `gradio_client` en suite; `test_hf_integration_real.py` existe | La prueba real está omitida por defecto (`RUN_HF_INTEGRATION=1`); no se ejecutó en esta revisión |
| PBI-06 | Interacciones de comparador, zoom/pan, grilla e inversión | Pruebas de presencia de IDs y contrato `/health` | No hay E2E de navegador que verifique el comportamiento visual |
| PBI-07 | Ejecución real del contenedor | `docker compose config --quiet` en CI; evidencia operativa del equipo de exposición | No hay prueba automatizada de `up --build`, `healthy`, `/health` ni de ambos modos dentro de Docker |
| PBI-08 | Cobertura de `download_model.py` y E2E | 93 % global; `download_model.py` al 0 % | Falta prueba unitaria del descargador y E2E de navegador |

> **Nota:** La evidencia de Docker del PBI-07 fue aportada por el equipo de exposición y se conserva como hecho operativo histórico. No se deduce del repositorio y no se generaliza a todas las máquinas del equipo.

## 4. Documentación complementaria

La Definition of Done (DoD) establece las condiciones generales y específicas utilizadas para evaluar retrospectivamente el cumplimiento de los PBIs.

Consultar [`DEFINITION_OF_DONE.md`](DEFINITION_OF_DONE.md) para revisar las condiciones de terminado, las evidencias y las limitaciones identificadas.
