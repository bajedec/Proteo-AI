# Documentación Técnica — Proteo AI

## 1. Portada e identificación académica

| Campo | Detalle |
|---|---|
| **Institución** | Universidad Continental — Facultad de Ingeniería — Ingeniería de Sistemas e Informática |
| **Asignatura** | Construcción de Software |
| **Docente** | Ing. Henderson Nozart Gibaja Reyes |
| **Unidad / Consolidado** | Unidad IV – Implementación y despliegue ágil / Consolidado 2 – Semana 15 |
| **Proyecto** | Proteo AI — Technical Sketch, CAD & Anime Studio (`v1.1.0`) |
| **Equipo** | Baje de C++ |
| **Integrantes y roles declarados** | Diego Isaías Gutiérrez Ruiz (DevOps / CI-CD), Saul Adain Huillca Rodriguez (Frontend), Oscar Josué Pastor Quispe (Fullstack), Flor Camila Huallpa Cobos (QA / Testing), Humberto Zamora Moscoso (Backend) |
| **Repositorio** | <https://github.com/bajedec/Proteo-AI> |
| **Commit base de revisión** | `c257bc7` (`dev`, `origin/dev`, `master`, `origin/master`) |
| **Fecha de revisión** | 03/12/2026 |

---

## 2. Resumen ejecutivo

**Proteo AI** (`v1.1.0`) es una aplicación web híbrida construida sobre **FastAPI** que integra dos flujos independientes de procesamiento de imágenes desde una misma interfaz (*Precision Dark Studio*):

1. **Modo Planos (procesamiento local en CPU/GPU opcional):** segmenta semánticamente fotografías de fachadas mediante el modelo preentrenado **SegFormer-B0** (`Marco333/segformer-b0-facade-cmp`, ~14.2 MB), combina los límites arquitectónicos con detección de bordes **Canny**, simplifica contornos mediante el algoritmo **Ramer-Douglas-Peucker** (`cv2.approxPolyDP`) y exporta simultáneamente **`.PNG`**, **`.DXF`** (AutoCAD `R2010` con `LWPOLYLINE`) y **`.SVG`**.
2. **Modo Anime (inferencia remota):** preprocesa localmente la fotografía (corrección EXIF, conversión RGB y escalado proporcional) y la envía mediante **`gradio_client`** en un subproceso aislado (`.venv_anime` / `/opt/anime-venv`) al Space público **`per58t/proteo-anime-api`** en Hugging Face ZeroGPU (endpoint `/generar_anime`), donde se ejecuta **Animagine XL 3.1 + ControlNet Depth + MiDaS** para devolver una ilustración **`.PNG`**.

A fecha **03/12/2026**, la verificación local actualizada en `.venv` arrojó **85 pruebas aprobadas y 1 prueba de integración real omitida (`RUN_HF_INTEGRATION`)** (86 pruebas descubiertas incluyendo la nueva suite ATDD en `tests/test_acceptance_atdd.py`), una **cobertura global del 93 %** (658/711 instrucciones cubiertas) y **0 infracciones de `flake8`** (`--max-line-length=120`). Asimismo, se ejecutó una evaluación experimental por lotes sobre **168 fotografías de fachadas** (`168/168` éxitos funcionales y `504` archivos `.PNG`/`.DXF`/`.SVG` válidos; ver `docs/INFORME_EXPERIMENTAL_IA.md`). Los detalles de brechas (cobertura 0 % en `download_model.py`, ausencia de métricas cuantitativas propias de calidad semántica tipo IoU/SSIM y ausencia de pruebas E2E en navegador real) se documentan con transparencia en las secciones correspondientes.

---

## 3. Problemática y objetivos

### 3.1 Problemática
El levantamiento manual de planos 2D a partir de fotografías de fachadas para software CAD/3D (AutoCAD, Blender, Illustrator) exige horas de calco manual, mientras que los filtros clásicos de detección de bordes (Canny o Sobel sin contexto semántico) saturan el trazado con ruido de cielo, sombras y texturas. Por otro lado, la transformación estilizada de fotografías hacia ilustración anime con modelos de difusión SDXL requiere GPUs con varios gigabytes de VRAM, fuera del alcance de equipos estudiantiles o estaciones convencionales.

### 3.2 Objetivos verificados en la implementación
- Proveer una interfaz web unificada (`templates/index.html`, `static/js/app.js`) con validación temprana y herramientas de inspección visual (comparador Antes/Después, Zoom/Pan, grilla CAD e inversión de polaridad).
- Ejecutar el **Modo Planos** de forma local y reproducible con SegFormer-B0 + OpenCV + `ezdxf`, sin depender de servicios externos en tiempo de ejecución cuando los pesos están precargados.
- Delegar el **Modo Anime** a un servicio remoto en Hugging Face Spaces (`per58t/proteo-anime-api`) mediante `gradio_client` en un entorno Python separado, evitando instalar PyTorch GPU, Diffusers o pesos SDXL dentro del contenedor local.
- Empaquetar el sistema con **Docker** y **Docker Compose** manteniendo persistencia en `outputs/` y validación automática en **GitHub Actions**.

---

## 4. Requisitos y alcance

### 4.1 Alcance implementado
- Carga de imágenes `.png`, `.jpg` y `.jpeg` de hasta **10 MB** (validación tanto en cliente como en servidor).
- Procesamiento local de fachadas con salida triple (`.png`, `.dxf`, `.svg`) en modo `planos`.
- Procesamiento remoto de fotografías en modo `anime` con cuatro perfiles (`general`, `portrait`, `character`, `background`) e hiperparámetros configurables (`seed`, `steps`, `guidance_scale`, `strength`, `controlnet_scale`).
- Descarga segura de resultados desde `/api/download/{filename}` y telemetría básica en UI y `/health`.

### 4.2 Fuera de alcance / no implementado
- Entrenamiento o *fine-tuning* propio de redes neuronales por parte del equipo (se integran modelos preentrenados de terceros).
- Vectorización mediante curvas Bézier/NURBS nativas (se generan polilíneas cerradas `LWPOLYLINE` aproximadas con Ramer-Douglas-Peucker).
- Autenticación de usuarios, gestión de cuentas o persistencia en base de datos relacional.
- Ejecución local de Animagine XL 3.1 / ControlNet / MiDaS dentro del contenedor Docker.

---

## 5. Arquitectura del sistema

Proteo AI implementa una arquitectura **híbrida y modular en capas**, donde el backend FastAPI coordina dos flujos desacoplados: inferencia local para **Planos** e inferencia remota vía subproceso aislado para **Anime**.

```mermaid
flowchart LR
    UI["Navegador\n(templates/index.html + static/js/app.js)"] -->|"GET / , /health\nPOST /api/process"| API["FastAPI Controller\n(src/app.py)"]
    API --> VAL["Validadores de Dominio\n(src/validadores.py)"]

    API -->|"mode = planos"| PLANOS["Planos Service\n(src/proteo/planos/service.py)"]
    PLANOS -->|"Inferencia local CPU/CUDA"| SF["SegFormer-B0\n(Marco333/segformer-b0-facade-cmp)"]
    PLANOS -->|"Canny + RDP + ezdxf"| OUTP["outputs/\n(boceto.png, plano.dxf, vector.svg)"]

    API -->|"mode = anime\n(subproceso ANIME_PYTHON)"| WORKER["Anime Worker\n(src/proteo/anime/worker.py)"]
    WORKER --> ANIME["Anime Service\n(src/proteo/anime/service.py)"]
    ANIME --> PREP["Image Preprocessor\n(src/proteo/image/preprocessor.py)"]
    ANIME --> PM["Prompt Manager\n(prompts/anime/*.txt)"]
    ANIME --> HFC["HuggingFaceAnimeClient\n(src/proteo/clients/huggingface_client.py)"]
    HFC -->|"gradio_client\n/generar_anime"| SPACE["HF Space ZeroGPU\n(per58t/proteo-anime-api)"]
    SPACE -->|"PNG remoto"| ANIME
    ANIME --> OUTA["outputs/anime_{job_id}.png"]
```

### 5.1 Flujo de ejecución por capas
1. **Presentación (`templates/index.html`, `static/js/app.js`):** envía formularios `multipart/form-data` a `POST /api/process`, consulta `GET /health` al cargar la página y descarga archivos desde `GET /api/download/{filename}`.
2. **Controlador HTTP (`src/app.py`):** valida entrada con `src/validadores.py`, enruta según `mode` (`planos` por defecto o `anime`) y traduce excepciones de dominio a códigos HTTP (`400`, `404`, `500`, `502`, `503`, `504`).
3. **Servicios de aplicación (`src/proteo/planos/service.py` y `src/proteo/anime/service.py`):** ejecutan la lógica de cada dominio sin acoplarse a FastAPI. En producción/desarrollo sin inyección de `app.state.anime_service`, `src/app.py` invoca `src.proteo.anime.worker` en el intérprete `ANIME_PYTHON` usando `asyncio.to_thread` y `subprocess.run`.

---

## 6. Tecnologías y justificación

| Componente | Tecnología adoptada | Justificación técnica frente a alternativas |
|---|---|---|
| **Backend HTTP** | FastAPI + Uvicorn + Jinja2 | Contratos explícitos con `UploadFile`/`Form`, documentación OpenAPI (`/docs`), alto rendimiento ASGI y separación limpia respecto a la UI HTML/JS (a diferencia de acoplar el sistema a una UI estándar de Gradio). |
| **Interfaz Web** | HTML5 + Tailwind CSS (CDN) + JS ES6 | Permite controles especializados (cortina comparadora Antes/Después, Zoom/Pan, grilla CAD e inversión de polaridad) sin depender de empaquetadores Node.js. |
| **IA Local (Planos)** | PyTorch CPU + Transformers + SegFormer-B0 | ~3.7M parámetros (~14.2 MB en `model.safetensors`), ejecutable en CPU estándar tras su descarga; supera a Canny puro al distinguir elementos arquitectónicos de cielo/sombras y evita el peso de redes pesadas de segmentación. |
| **Vectorización CAD** | OpenCV Headless + `ezdxf` | `opencv-python-headless` evita dependencias gráficas X11 en Linux/Docker; `ezdxf` genera archivos AutoCAD `R2010` con entidades `LWPOLYLINE` nativas en capa `PROTEO_TRAZOS`. |
| **IA Remota (Anime)** | `gradio_client==2.7.2` + HF ZeroGPU | Consume `per58t/proteo-anime-api` (`/generar_anime`) sin instalar Diffusers, Accelerate, Animagine XL 3.1 ni MiDaS en el servidor local ni exigir GPU dedicada. |
| **Calidad y Despliegue** | `unittest`, `coverage`, `flake8`, Docker, GitHub Actions | `unittest` viene en la biblioteca estándar; `coverage` y `flake8` verifican umbrales objetivos; Docker garantiza portabilidad entre Windows y Linux. |

---

## 7. Separación de entornos

Para evitar conflictos entre las dependencias de PyTorch/Transformers (`huggingface-hub>=0.34.0,<1.0.0`, pila de SegFormer) y las dependencias de `gradio_client==2.7.2` (que exige versiones propias de `httpx` y cliente Hugging Face), el proyecto separa explícitamente los entornos de ejecución:

| Entorno | Ubicación / Origen | Responsabilidad |
|---|---|---|
| **Entorno principal (`.venv`)** | `requirements.txt` + PyTorch CPU | Ejecuta FastAPI, Uvicorn, OpenCV, `ezdxf`, inferencia local SegFormer-B0 (`Planos`), `unittest`, `coverage` y `flake8`. |
| **Entorno Anime (`.venv_anime`)** | `requirements-anime.txt` | Ejecuta únicamente el subproceso `python -m src.proteo.anime.worker` con `gradio_client==2.7.2`, `Pillow>=10.0.0` y `httpx>=0.27.0`. |
| **Contenedor Docker** | `Dockerfile` | Instala el stack principal en el Python del sistema (`/usr/local/bin/python`) y crea `/opt/anime-venv` con `requirements-anime.txt`, asignando `ANIME_PYTHON=/opt/anime-venv/bin/python`. |

---

## 8. Descripción de módulos

| Archivo / Módulo | Responsabilidad verificada en el código |
|---|---|
| `src/app.py` | Controlador FastAPI (`GET /`, `GET /health`, `POST /api/process`, `GET /api/download/{filename}`). Ejecuta `procesar_plano` directamente y delega `mode=anime` a `ejecutar_worker_anime` (o a `app.state.anime_service` cuando se inyecta en pruebas). |
| `src/validadores.py` | Valida texto de prompt, extensiones (`.png`, `.jpg`, `.jpeg`), tamaño (> 0 y ≤ 10 MB), tolerancia RDP (`0.1–10.0`), grosor de línea (`0.25–10.0`), modo (`planos`, `anime`), perfil anime, semilla (`-1` o `0..2^32-1`), `steps` (`10–50`), `strength` (`0.10–1.00`), `guidance_scale` (`1.00–15.00`) y `controlnet_scale` (`0.00–1.50`). |
| `src/proteo/planos/service.py` | Carga thread-safe singleton (`_MODEL_LOCK`) de SegFormer-B0 en `checkpoints/segformer-b0-facade-cmp`, ejecuta `segmentar_fachada`, combina con Canny (`combinar_bordes_semanticos`), vectoriza contornos en `.DXF` y `.SVG` y guarda `.PNG`. |
| `src/proteo/planos/download_model.py` | Descarga reproducible de `model.safetensors` desde `Marco333/segformer-b0-facade-cmp` validando tamaño mínimo (`MIN_WEIGHTS_BYTES = 1_000_000`). |
| `src/proteo/image/preprocessor.py` | Corrige orientación EXIF (`ImageOps.exif_transpose`), compone transparencias sobre blanco hacia RGB y escala proporcionalmente hasta `832×1152` sin deformar. |
| `src/proteo/anime/config.py` | Centraliza `AnimeGenerationConfig` (`steps=35`, `guidance_scale=7.0`, `strength=0.75`, `controlnet_scale=0.65`, `seed=42`, `832×1152`), el orden oficial `API_PARAM_NAMES` y `load_hf_space_config()` (`HF_SPACE_ID`, `HF_API_NAME`, `HF_TOKEN`, `HF_TIMEOUT_SECONDS`). |
| `src/proteo/anime/prompt_manager.py` | Lee plantillas desde `prompts/anime/` (`base.txt`, `portrait.txt`, `character.txt`, `background.txt`, `negative.txt`) y combina `base.txt` + plantilla específica del perfil. |
| `src/proteo/anime/service.py` | Orquesta validación de parámetros anime, preprocesamiento de imagen, generación de prompts, archivo temporal PNG limpio en bloque `finally` e invocación a `HuggingFaceAnimeClient`. |
| `src/proteo/anime/worker.py` | Punto de entrada CLI para ejecutar `AnimeService.procesar_anime` en el entorno `.venv_anime` leyendo JSON por `stdin` y devolviendo resultado JSON por `stdout`. |
| `src/proteo/clients/huggingface_client.py` | Encapsula `gradio_client.Client` y `handle_file`, llama `/generar_anime` con argumentos nombrados en orden oficial, descarga URLs si aplica, valida la firma binaria PNG (`\x89PNG\r\n\x1a\n`), copia a `outputs/` y enmascara `hf_token` ante errores. |
| `templates/index.html` y `static/js/app.js` | Interfaz web *Precision Dark Studio* con selector de modo, controles CAD y Anime, visor comparativo/lado a lado/único, zoom/pan, grilla, inversión y descargas. |

---

## 9. Modelos de IA, pipelines y experimentación

> **Nota de rigor académico:** El equipo **no entrenó** ninguno de los modelos de IA desde cero ni ejecutó procesos de *fine-tuning*. El trabajo del equipo consistió en la **integración, preprocesamiento, posprocesamiento vectorial, encapsulación en servicios y pruebas funcionales** de modelos preentrenados existentes.

### 9.1 Modelo local (Modo Planos): `SegFormer-B0`
- **Referencia:** `Marco333/segformer-b0-facade-cmp` (SegFormer-B0 de NVIDIA preentrenado en ADE20K y afinado por Marco Corbetta sobre el *CMP Facade Database* — 378 imágenes de entrenamiento y 114 de validación).
- **Arquitectura:** `SegformerForSemanticSegmentation`, ~3.7M parámetros, pesos `model.safetensors` (~14.2 MB), entrada de procesador `512×512`, 6 clases (`background`, `facade_wall`, `window`, `door`, `balcony`, `vegetation_occluder`).
- **Métricas reportadas por el autor del modelo (no medidas por el equipo):** mIoU global `0.4856` (`facade_wall`: `0.867`, `window`: `0.410`, `door`: `0.460`, `balcony`: `0.230`, `background`: `0.467`).
- **Pipeline implementado en `src/proteo/planos/service.py`:**
  1. Decodificación BGR con OpenCV y reducción proporcional si excede `MAX_DIMENSION = 768`.
  2. Segmentación semántica obligatoria con `SegFormer-B0` (`segmentar_fachada` usando CUDA si está disponible y retornando el modelo a CPU en `finally`, sin respaldo silencioso con Canny puro si el modelo falla).
  3. Detección complementaria de bordes fotográficos (`extraer_bordes`, con `bilateralFilter` opcional cuando `isolate_bg=True` + Canny `50/150`).
  4. Fusión de bordes semánticos (clases `1, 2, 3, 4` y transiciones entre clases) con bordes fotográficos y cierre morfológico `2×2` (`combinar_bordes_semanticos`).
  5. Extracción de contornos (`cv2.findContours`), filtrado `< 5.0` px, simplificación poligonal Ramer-Douglas-Peucker (`approxPolyDP`) y generación de `.PNG`, `.DXF` y `.SVG`.

### 9.2 Modelo remoto (Modo Anime): `Animagine XL 3.1 + ControlNet Depth + MiDaS`
- **Servicio:** Hugging Face Space público `per58t/proteo-anime-api` (Gradio, ZeroGPU Free), endpoint `/generar_anime`.
- **Arquitectura reportada del Space:** `cagliostrolab/animagine-xl-3.1` + `StableDiffusionXLControlNetImg2ImgPipeline` + `diffusers/controlnet-depth-sdxl-1.0` + `Intel/dpt-hybrid-midas` en FP16.
- **Contrato de 8 parámetros en orden exacto:** `input_img` (`handle_file`), `prompt`, `negative_prompt`, `strength` (`0.75`), `controlnet_scale` (`0.65`), `guidance_scale` (`7.0`), `steps` (`35`), `seed` (`42`; `-1` aleatoria).

### 9.3 Antecedentes funcionales y evaluación experimental por lotes
Además de las pruebas funcionales individuales previas (`tests/fachada_prueba.jpg` de `415 × 739` px procesada en ~5.55 s con `160` polilíneas, y prueba de Anime vía `TestClient` en ~29.4 s generando un PNG de `704 × 1280`), el equipo ejecutó una **evaluación experimental por lotes sobre 168 fotografías de fachadas** mediante `herramientas/evaluar_fachadas.py` (ver detalle completo en [`docs/INFORME_EXPERIMENTAL_IA.md`](INFORME_EXPERIMENTAL_IA.md)):

- **Lote evaluado (`tests/experimentos/fachadas/`):** `168` fotografías (`138` `.png` de `64 × 64` px y `30` `.jpg` de `640 × 640` px).
- **Éxito funcional y estructural:** `168/168` (`100 %`), generando `504` archivos válidos (`168` `.PNG`, `168` `.DXF` y `168` `.SVG`).
- **Rendimiento observado en estación con GTX 1650:** `20.876 s` acumulados, promedio `0.124 s`, mediana `0.088 s`, mínimo `0.078 s`, máximo `5.3 s` (primera imagen con carga en frío del modelo; promedio en régimen caliente de `0.093 s`).
- **Polilíneas:** `3,978` totales (`23.68` promedio por imagen).

**Limitación experimental explícita:** Tanto el lote de 168 imágenes como las pruebas individuales miden **estabilidad funcional, rendimiento y validez estructural de formatos**; **no existen experimentos cuantitativos propios del equipo** que midan precisión semántica o geométrica frente a anotaciones de referencia (como IoU, F1-score, SSIM o FID).

---

## 10. API y manejo de errores

| Ruta | Método | Parámetros principales | Respuestas HTTP |
|---|---|---|---|
| `/` | `GET` | — | `200 HTML` (interfaz web) |
| `/health` | `GET` | — | `200 JSON` (versión, motores, metadatos de SegFormer-B0 y configuración pública del Space sin exponer tokens) |
| `/api/process` | `POST` | `file`, `mode` (`planos`\|`anime`), `preset`, `line_weight`, `rdp_tolerance`, `isolate_bg`, `anime_profile`, `seed`, `steps`, `guidance_scale`, `strength`, `controlnet_scale` | `200 JSON` con URLs de descarga; `400` validación/decodificación; `500` fallo inesperado o de worker; `502` error de red/respuesta inválida en HF; `503` entorno anime o `HF_SPACE_ID` no disponible; `504` timeout de subproceso |
| `/api/download/{filename}` | `GET` | `filename` | `200 FileResponse` (`.dxf`, `.svg`, `.png`); `404` si no existe |

---

## 11. Validaciones y seguridad

- **Validación centralizada (`src/validadores.py`):** rechaza archivos vacíos, mayores a **10 MB**, extensiones fuera de `(.png, .jpg, .jpeg)`, nombres sin prefijo (como `.png`), modos o perfiles inválidos y parámetros numéricos fuera de rango.
- **Protección contra *Path Traversal*:** `download_file` normaliza el nombre solicitado con `os.path.basename(filename)` antes de resolver la ruta dentro de `OUTPUTS_DIR`.
- **Gestión de secretos:** `.env` está excluido en `.gitignore`; `.env.example` documenta las variables sin credenciales reales; `HuggingFaceSpaceConfig.__repr__` y `_redact_secret()` reemplazan cualquier aparición de `HF_TOKEN` por `***`; el HTML/JS y `/health` nunca exponen tokens (solo el indicador `"public"` o `"hf_token"`).
- **Riesgo documentado del Space público:** dado que `per58t/proteo-anime-api` es público y sin autenticación obligatoria por defecto, su cuota ZeroGPU compartida puede agotarse o recibir solicitudes externas directas si se difunde el identificador sin protección adicional en el propio Space.

---

## 12. Pruebas automatizadas

La suite de pruebas está organizada en 9 archivos bajo `tests/` y distingue cuatro niveles:

1. **Pruebas locales deterministas (sin red ni mocks complejos):**
   - `tests/test_validadores.py`: validaciones de prompt, extensión, tamaño, tolerancia RDP, grosor de línea, modo, perfil, semilla y archivo binario.
   - `tests/test_preprocessor.py`: corrección EXIF, composición RGBA→RGB, escala proporcional y rechazo de bytes corruptos.
   - `tests/test_prompt_manager.py`: carga y combinación de plantillas en `prompts/anime/` y manejo de plantillas faltantes/vacías.
   - `tests/test_planos_service.py`: inferencia real local con `SegFormer-B0` + OpenCV + validación de `.PNG`, `.DXF` (`AC1024`) y `.SVG`, además de metadatos de modelo.
2. **Pruebas unitarias e integración HTTP con mocks (no consumen ZeroGPU):**
   - `tests/test_huggingface_client.py`: orden exacto de 8 parámetros en `predict`, timeouts Python/`httpx`, `AppError`, respuestas no-PNG, descarga por URL, ausencia de `gradio_client` y enmascaramiento de `HF_TOKEN`.
   - `tests/test_anime_service.py`: coordinación del flujo anime, semilla por defecto (`42`), parámetros personalizados, limpieza del temporal de entrada y validación de rangos.
   - `tests/test_frontend.py`: endpoints `/`, `/health`, `/api/process` (`planos` real local y `anime` con servicio inyectado en `app.state.anime_service`), `/api/download/` y presencia de controles de la UI.
3. **Pruebas de aceptación automatizadas (ATDD):**
   - `tests/test_acceptance_atdd.py`: 7 escenarios verificables (`CA-PLANOS-01..03`, `CA-ANIME-01..03`, `CA-GENERAL-01`) sobre el contrato HTTP completo (incluyendo `tests/fachada_prueba.jpg` y flujo `ejecutar_worker_anime` → `worker.main` con `gradio_client` mockeado). Ver [`docs/ATDD_ESCENARIOS_Y_CRITERIOS.md`](ATDD_ESCENARIOS_Y_CRITERIOS.md) y [`docs/INFORME_EJECUCION_ATDD.md`](INFORME_EJECUCION_ATDD.md).
4. **Prueba de integración real contra Hugging Face (manual, omitida por defecto):**
   - `tests/test_hf_integration_real.py`: decorada con `@unittest.skipUnless(os.getenv("RUN_HF_INTEGRATION") == "1", ...)`; envía una imagen real de `512×512` a `per58t/proteo-anime-api` (`/generar_anime`) y verifica la firma PNG de la respuesta.

---

## 13. Resultados de Coverage y Flake8

Resultados verificados directamente en `.venv` el **03/12/2026** tras incorporar la suite ATDD:

### 13.1 Ejecución de pruebas y Flake8
- **`python -m unittest discover -s tests -v`:** **86 pruebas descubiertas** en `9.711s` → **`OK (skipped=1)`** (85 aprobadas; 1 omitida correspondiente a `test_generar_anime_en_space_real`).
- **`python -m flake8 src/ tests/ --max-line-length=120`:** ejecución limpia sin salida (**0 infracciones reportadas** bajo las reglas aplicadas sobre `src/` y `tests/`).

### 13.2 Cobertura por módulo (`coverage.py`)

| Módulo | Instrucciones | Sin cubrir | Cobertura | Observación |
|---|---:|---:|---:|---|
| `src/app.py` | 126 | 6 | **95 %** | Cobertura elevada al ejercitarse `ejecutar_worker_anime` en ATDD; sin cubrir solo fallback `ImportError` (`42-43`) y ramas puntuales de `OSError`/retorno inesperado (`139-140, 186, 194`). |
| `src/proteo/anime/config.py` | 52 | 3 | **94 %** | Sin cubrir manejo de `HF_TIMEOUT_SECONDS` no numérico o `<= 0` (`112-113, 116`). |
| `src/proteo/anime/prompt_manager.py` | 27 | 0 | **100 %** | Cobertura total en la suite medida. |
| `src/proteo/anime/service.py` | 34 | 0 | **100 %** | Cobertura total en la suite medida. |
| `src/proteo/anime/worker.py` | 13 | 1 | **92 %** | Ejercitado en flujo ATDD; sin cubrir únicamente el bloque `if __name__ == "__main__":` (`40`). |
| `src/proteo/clients/huggingface_client.py` | 125 | 5 | **96 %** | Sin cubrir ramas puntuales en `_extraer_ruta_resultado` (`52, 60`), `TypeError` (`126-127`) y descarga vacía (`160`). |
| `src/proteo/image/preprocessor.py` | 44 | 2 | **95 %** | Sin cubrir fallback de `Image.LANCZOS` antiguo y conversión de modos distintos de `RGB`/`RGBA` (`15, 28`). |
| `src/proteo/planos/download_model.py` | 27 | 27 | **0 %** | Script CLI de descarga de pesos; no se ejecuta en tests unitarios para evitar descargas de red durante la suite. |
| `src/proteo/planos/service.py` | 161 | 8 | **95 %** | Sin cubrir manejo de error de carga de modelo y ramas de redimensionamiento/fallo (`66, 83-84, 140-144, 273-274`). |
| `src/validadores.py` | 102 | 1 | **99 %** | Sin cubrir la línea `115` (`_validar_rango_numerico` con valor no numérico/bool directamente). |
| **TOTAL** | **711** | **53** | **93 %** | Supera ampliamente el mínimo del **60 %** configurado en `.coveragerc` y CI. |

> **Nota interpretativa:** Un 0 % de cobertura en `download_model.py` indica que sus instrucciones no fueron ejercitadas durante la corrida medida de `unittest`; no implica por sí mismo que esté defectuoso, pero sí representa una brecha pendiente de prueba unitaria con mocks sobre `hf_hub_download`.

---

## 14. Evidencias TDD y ATDD

### 14.1 Evidencia verificada de TDD en Git y pruebas
El historial Git conserva dos ciclos completos **Red → Green → Refactor** y una demostración adicional de prueba fallida intencional corregida por PR:

1. **Ciclo TDD — `validar_tamano_archivo` (05/11/2026):**
   - `1b4269b`: `test: [RED] ciclo TDD - agregar pruebas unitarias para validar_tamano_archivo` (añade pruebas en `tests/test_validadores.py`).
   - `73aa1cc`: `feat: [GREEN] ciclo TDD - implementar validar_tamano_archivo para superar las pruebas` (implementa la función en `src/validadores.py`).
   - `10db2ec`: `refactor: [REFACTOR] ciclo TDD - parametrizar validacion de tamano de archivo con subTest`.
2. **Ciclo TDD — `validar_tolerancia_rdp` (05/11/2026):**
   - `01a973a`: `test: [RED] ciclo TDD - pruebas para validar_tolerancia_rdp`.
   - `0455c8f`: `feat: [GREEN] ciclo TDD - implementar validar_tolerancia_rdp`.
   - `30ab603`: `refactor: [REFACTOR] ciclo TDD - extraer constantes de tolerancia RDP`.
3. **Flujo de detección de defecto en validación (29/10/2026):**
   - `1c942db` / `bce6c66` (`error-intencional`) → `320f701` (`arregla validadores`).

### 14.2 Estado de ATDD
A partir del **03/12/2026** se incorporó una suite de pruebas de aceptación automatizadas en `tests/test_acceptance_atdd.py` (7 escenarios verificables sobre `TestClient` cubriendo `CA-PLANOS-01..03`, `CA-ANIME-01..03` y `CA-GENERAL-01`) junto con `docs/ATDD_ESCENARIOS_Y_CRITERIOS.md` y `docs/INFORME_EJECUCION_ATDD.md`. Se aclara explícitamente que **no existía evidencia histórica de ATDD** previa a dicha fecha ni existen aún pruebas E2E ejecutadas sobre un navegador real (Playwright/Selenium).

---

## 15. Docker y despliegue

El proyecto cuenta con [`Dockerfile`](../Dockerfile) y [`docker-compose.yml`](../docker-compose.yml) operativos sobre `python:3.11-slim`:

- **Doble entorno dentro de la imagen:** instala PyTorch CPU (`--index-url https://download.pytorch.org/whl/cpu`) y `requirements.txt` en el Python principal, y crea `/opt/anime-venv` con `requirements-anime.txt` (`ANIME_PYTHON=/opt/anime-venv/bin/python`).
- **Precarga offline de Planos:** con `ARG PRELOAD_MODEL=true` ejecuta `python -m src.proteo.planos.download_model` durante el build para incluir `model.safetensors` (~14.2 MB) en la imagen sin depender de descarga en arranque.
- **Seguridad y salud:** ejecuta Uvicorn bajo usuario sin privilegios (`appuser`) y define `HEALTHCHECK` cada 30 s contra `http://localhost:8000/health`.
- **Persistencia:** `docker-compose.yml` monta `./outputs:/app/outputs` y expone `${APP_PORT:-8000}:8000`.
- **Estado de verificación:** en CI se valida sintaxis (`docker compose config --quiet`). Adicionalmente, existe evidencia operativa previa de ejecución exitosa de `docker compose up --build -d`, contenedor `proteo-ai-web` en estado `healthy`, endpoint `/health` con respuesta HTTP `200` y funcionamiento confirmado de ambos modos (**Planos** y **Anime**) desde Docker en el equipo donde se realizó dicha verificación (no probado en todas las máquinas del equipo ni reejecutado en la sesión del 03/12/2026 por encontrarse detenido Docker Desktop).

---

## 16. CI/CD y Git

- **Ramas verificadas el 03/12/2026:** `dev` y `origin/dev` avanzaron tras los merges PR #2 (`68924fb`), PR #3 (`8e0ddc7`) y PR #4 (`e3c7fe4` en `origin/master`), manteniendo limpio el árbol respecto a archivos versionados.
- **Pipeline [`.github/workflows/ci.yml`](../.github/workflows/ci.yml):** actualizado en PR #2 (`d062709`/`68924fb`) para ejecutarse en cada `push` y `pull_request` sobre **`dev` y `master`**; instala Python 3.11, PyTorch CPU + `requirements.txt`, descarga `SegFormer-B0`, ejecuta `flake8 src/ tests/ --max-line-length=120`, corre `coverage run -m unittest discover -s tests -v`, exige `--fail-under=60` y valida `docker compose config --quiet`.

---

## 17. Limitaciones técnicas

1. **Dependencia externa en Modo Anime:** requiere conexión a internet, disponibilidad del Space `per58t/proteo-anime-api`, colas de ZeroGPU Free y ausencia de saturación de cuota pública.
2. **Limitaciones de SegFormer-B0 en Modo Planos:** entrenado con 378 fachadas rectificadas del CMP Dataset; fotografías con fuerte perspectiva, baja iluminación o abundante vegetación reducen la precisión de ventanas/balcones (`vegetation_occluder` se comporta como fondo).
3. **Geometría CAD:** `generar_dxf` exporta polilíneas cerradas (`approxPolyDP`), sin reconstrucción de arcos ni curvas NURBS, y usa unidades en 0 (`$INSUNITS = 0`, sin escala métrica calibrada del mundo real).
4. **Cobertura parcial en descarga de pesos y ausencia de E2E en navegador:** `download_model.py` (`0 %`) carece de pruebas unitarias con mocks de `hf_hub_download` y no existen pruebas E2E automatizadas en navegador real sobre `static/js/app.js`.
5. **Ausencia de métricas cuantitativas de precisión IA y artefactos ágiles previos:** la evaluación de 168 fachadas comprueba éxito funcional y validez estructural (`100 %`), no exactitud semántica (IoU/SSIM); el backlog, historias y wireframes fueron reconstruidos retrospectivamente.

---

## 18. Conclusiones y trabajo pendiente

Proteo AI demuestra una arquitectura funcional y mantenible que separa interfaz, control HTTP, validaciones, inferencia local (`SegFormer-B0` + OpenCV/DXF/SVG) e inferencia remota (`gradio_client` en entorno aislado), respaldada por **85 pruebas automatizadas aprobadas** (1 real omitida por defecto), **93 % de cobertura**, **0 infracciones de Flake8** y una evaluación experimental sobre **168 fotografías de fachadas** (`168/168` válidas).

**Acciones pendientes recomendadas:**
1. Añadir pruebas unitarias con `mock.patch` sobre `hf_hub_download` para `download_model.py` (actualmente al `0 %`).
2. Incorporar pruebas E2E en navegador real (Playwright/Selenium) y, si se continúa el proyecto, mediciones cuantitativas de segmentación/calidad sobre fachadas anotadas.
3. Registrar una captura o bitácora controlada de la prueba real opcional `RUN_HF_INTEGRATION=1` cuando corresponda verificar cuota en vivo.
