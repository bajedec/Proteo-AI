# Proteo AI — Estudio Híbrido de Planos CAD 2D e Ilustración Anime

**Asignatura:** Construcción de Software — Universidad Continental (Evaluación por Competencias / Sprint Review Final)  
**Equipo:** **Baje de C++**
- **Diego Isaías Gutiérrez Ruiz** — DevOps / CI-CD
- **Saul Adain Huillca Rodriguez** — Desarrollador Frontend
- **Oscar Josué Pastor Quispe** — Desarrollador Fullstack
- **Flor Camila Huallpa Cobos** — QA / Testing
- **Humberto Zamora Moscoso** — Desarrollador Backend

---

## Índice de Documentación y Evidencias del Sprint Review

Toda la documentación solicitada por la consigna de trabajo (competencias de **Experimentación**, **Gestión de Proyectos** y **Uso de Herramientas Modernas**) está versionada y enlazada directamente en el repositorio:

| Criterio de Consigna | Documento / Evidencia en el Repositorio | Resumen |
|---|---|---|
| **Matriz consolidada (4.a–4.k)** | [`docs/MATRIZ_EVIDENCIAS_SPRINT_REVIEW.md`](docs/MATRIZ_EVIDENCIAS_SPRINT_REVIEW.md) | Trazabilidad completa de evidencias y PBIs frente a la rúbrica. |
| **4.a — Backlog, Historias y Wireframes** | [`docs/PRODUCT_BACKLOG.md`](docs/PRODUCT_BACKLOG.md) · [`docs/HISTORIAS_USUARIO_Y_CRITERIOS.md`](docs/HISTORIAS_USUARIO_Y_CRITERIOS.md) · [`docs/WIREFRAMES.md`](docs/WIREFRAMES.md) | 8 PBIs (`PBI-01` a `PBI-08`), historias de usuario, criterios de aceptación y wireframes. |
| **4.b — Pruebas TDD y ATDD** | [`docs/ATDD_ESCENARIOS_Y_CRITERIOS.md`](docs/ATDD_ESCENARIOS_Y_CRITERIOS.md) · [`docs/INFORME_EJECUCION_ATDD.md`](docs/INFORME_EJECUCION_ATDD.md) · [`tests/test_acceptance_atdd.py`](tests/test_acceptance_atdd.py) | Ciclos TDD Red–Green–Refactor + **7/7 escenarios ATDD** automatizados. |
| **4.c — Definition of Done (DoD)** | [`docs/DEFINITION_OF_DONE.md`](docs/DEFINITION_OF_DONE.md) | Checklist formal (`DOD-01` a `DOD-07`) y evaluación por PBI. |
| **4.d / 4.e — Flujo Git `dev` y `master`** | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) + Pull Requests `#2–#6` | Integración vía PRs en `dev` y `master` con CI estricto. |
| **4.f — Experimentación e IA** | [`docs/INFORME_EXPERIMENTAL_IA.md`](docs/INFORME_EXPERIMENTAL_IA.md) · [`herramientas/evaluar_fachadas.py`](herramientas/evaluar_fachadas.py) · [`tests/experimentos/resultados_lote/resultados.csv`](tests/experimentos/resultados_lote/resultados.csv) | Lote reproducible de **168 fachadas** (`100 %` éxito funcional, `504` salidas válidas, `3,978` polilíneas, mediana `0.088 s` en GTX 1650) + métricas del modelo preentrenado (`mIoU = 0.4856`). |
| **4.g / 4.h — GUI, Código Limpio y Pruebas** | [`docs/DOCUMENTACION_TECNICA.md`](docs/DOCUMENTACION_TECNICA.md) · [`src/`](src/) · [`tests/`](tests/) | **85/86 pruebas OK** (1 real omitida), **93 % cobertura**, **0 errores `flake8`**. |
| **4.i — Docker y Portabilidad** | [`Dockerfile`](Dockerfile) · [`docker-compose.yml`](docker-compose.yml) · [`docs/GUIA_SUSTENTACION_SEMANA15.md`](docs/GUIA_SUSTENTACION_SEMANA15.md) | Doble entorno Python (PyTorch CPU + `/opt/anime-venv`), usuario `appuser`, `HEALTHCHECK` y volumen `./outputs`. |
| **4.j — Justificación Tecnológica** | [`docs/JUSTIFICACION_TECNOLOGICA.md`](docs/JUSTIFICACION_TECNOLOGICA.md) | Comparativa formal de técnicas, metodologías y herramientas frente a alternativas. |
| **4.k — Mejoras por Retroalimentación** | [`docs/MEJORAS_RETROALIMENTACION_DOCENTE.md`](docs/MEJORAS_RETROALIMENTACION_DOCENTE.md) | Matriz de 8 mejoras (`M-01` a `M-08`), commits de respaldo y evolución inicial → `v1.1.0`. |

---

## 1. Presentación General del Proyecto

- **Nombre del sistema:** **Proteo AI — Technical Sketch, CAD & Anime Studio** (`v1.1.0`)
- **Problemática identificada:** Estudiantes y profesionales de arquitectura, diseño industrial, modelado 3D y desarrollo de videojuegos indie invierten horas delineando o calcando manualmente fotografías de fachadas para obtener planos vectoriales limpios (`.DXF` / `.SVG`), o transformando referencias fotográficas en arte estilizado 2D sin disponer de estaciones con GPU dedicada de alto costo.
- **Objetivo del proyecto:** Implementar y desplegar una aplicación web integral y portable mediante **Docker** que combine una interfaz intuitiva, lógica de negocio validada y dos motores de Inteligencia Artificial: segmentación semántica local para vectorización CAD 2D (**Modo Planos**) y síntesis de ilustración anime en nube gratuita (**Modo Anime**).
- **Público objetivo:** Arquitectos, ingenieros civiles, diseñadores gráficos, modeladores 3D (AutoCAD, Blender, Illustrator) y creadores de videojuegos indie.
- **Tecnologías utilizadas:**
  - **Backend & Web UI:** Python 3.11+, FastAPI, Uvicorn, Jinja2, Tailwind CSS, JavaScript ES6.
  - **IA Local (Planos):** PyTorch (CPU), Hugging Face Transformers (`SegFormer-B0`), OpenCV Headless, Pillow, NumPy, `ezdxf`.
  - **IA Remota (Anime):** `gradio_client` conectado a Hugging Face Spaces ZeroGPU (`per58t/proteo-anime-api`).
  - **Calidad, CI/CD & Despliegue:** `unittest` (85/86 OK + 7/7 ATDD), `coverage` (**93 %**, mínimo 60 %), `flake8` (0 errores PEP8), GitHub Actions (`dev` y `master`), **Docker** (doble entorno) y **Docker Compose**.

---

## 2. Arquitectura del Sistema

Proteo AI opera bajo una arquitectura **híbrida y modular**: el frontend, las validaciones de dominio y la segmentación semántica de fachadas (**SegFormer-B0**) se ejecutan localmente en CPU dentro del contenedor Docker; mientras que la generación de ilustraciones anime pesadas se delega mediante cliente Gradio a un Space público con GPU A10G (**ZeroGPU**).

```text
Navegador (templates/index.html + static/js/app.js)
        │  POST /api/process (multipart/form-data)
        ▼
FastAPI Controller (src/app.py) ──► Validadores de Dominio (src/validadores.py)
        │
        ├── mode=planos ──► src/proteo/planos/service.py
        │                        │ 1. SegFormer-B0 local (Marco333/segformer-b0-facade-cmp)
        │                        │ 2. Combinación semántica + Canny + Ramer-Douglas-Peucker
        │                        └── outputs/{boceto.png, plano.dxf, vector.svg}
        │
        └── mode=anime ───► src/proteo/anime/service.py
                                 │ 1. Preprocesamiento EXIF/RGB (src/proteo/image/preprocessor.py)
                                 │ 2. Prompts desde prompts/anime/*.txt
                                 │ 3. Cliente Gradio (src/proteo/clients/huggingface_client.py)
                                 ▼
                        Hugging Face Space: per58t/proteo-anime-api (ZeroGPU)
                                 │ Animagine XL 3.1 + ControlNet Depth + MiDaS
                                 └── outputs/anime_{job_id}.png
```

### Estructura del Repositorio

```text
ia-proteo/
├── .github/workflows/ci.yml      # Pipeline estricto CI en dev y master (PyTorch CPU, SegFormer, flake8, coverage)
├── docs/
│   ├── MATRIZ_EVIDENCIAS_SPRINT_REVIEW.md  # Trazabilidad completa contra la rúbrica (4.a–4.k)
│   ├── PRODUCT_BACKLOG.md                  # 8 PBIs con prioridades y trazabilidad
│   ├── HISTORIAS_USUARIO_Y_CRITERIOS.md    # Historias detalladas y criterios de aceptación
│   ├── WIREFRAMES.md                       # Wireframes y estructura visual de la GUI
│   ├── DEFINITION_OF_DONE.md               # Definition of Done (DOD-01 a DOD-07)
│   ├── ATDD_ESCENARIOS_Y_CRITERIOS.md      # 7 escenarios ATDD (Dado/Cuando/Entonces)
│   ├── INFORME_EJECUCION_ATDD.md           # Resultados ATDD y cobertura (93 %)
│   ├── INFORME_EXPERIMENTAL_IA.md          # Experimento reproducible sobre 168 fachadas
│   ├── JUSTIFICACION_TECNOLOGICA.md        # Comparativa de técnicas, metodologías y herramientas
│   ├── MEJORAS_RETROALIMENTACION_DOCENTE.md # Acciones correctivas y evolución hacia v1.1.0
│   ├── DOCUMENTACION_TECNICA.md            # Documentación técnica integral (18 secciones)
│   └── GUIA_SUSTENTACION_SEMANA15.md       # Guion de demostración en vivo y banco de preguntas
├── herramientas/
│   └── evaluar_fachadas.py       # Evaluador experimental por lotes (PNG, DXF, SVG, latencias)
├── prompts/anime/                # Plantillas de prompts positivos y negativos
├── src/
│   ├── app.py                    # Servidor FastAPI y controlador HTTP
│   ├── validadores.py            # Validación de archivos, modos, parámetros CAD y Anime (99 % cob.)
│   └── proteo/
│       ├── anime/                # Configuración, gestor de prompts, servicio y worker aislado
│       ├── clients/              # Cliente resiliente para Hugging Face Spaces
│       ├── image/                # Preprocesamiento de imágenes (EXIF, RGB, escalado)
│       └── planos/
│           ├── checkpoints/segformer-b0-facade-cmp/  # Checkpoint SegFormer-B0 (Git LFS)
│           ├── download_model.py # Descarga reproducible de model.safetensors (~14.2 MB)
│           └── service.py        # Inferencia SegFormer-B0 + vectorización DXF/SVG/PNG
├── static/                       # JavaScript (app.js) y muestras de prueba
├── templates/index.html          # Interfaz Precision Dark Studio (Comparador, Zoom/Pan, Grilla)
├── tests/                        # Suite de 86 pruebas (unitarias, integración, 7 ATDD y resultados experimentales)
├── Dockerfile                    # Imagen portable Python 3.11-slim + PyTorch CPU + /opt/anime-venv + SegFormer-B0
├── docker-compose.yml            # Orquestación con puerto 8000, volumen outputs y healthcheck
├── .dockerignore
├── .env.example
├── requirements.txt              # Dependencias principales (FastAPI, Planos, QA)
└── requirements-anime.txt        # Dependencias aisladas del worker Anime (gradio_client)
```

---

## 3. Componente de Inteligencia Artificial

### A. Modo Planos — `SegFormer-B0` (`Marco333/segformer-b0-facade-cmp`)
- **Identificación:** Modelo de segmentación semántica **SegFormer-B0** (NVIDIA, ~3.7M parámetros, pesos `model.safetensors` de ~14.2 MB) afinado sobre el **CMP Facade Dataset**.
- **Justificación:** A diferencia de filtros clásicos (Canny puro) que generan ruido en texturas, cielo o sombras, SegFormer-B0 identifica 6 clases arquitectónicas (`background`, `facade_wall`, `window`, `door`, `balcony`, `vegetation_occluder`). Su tamaño compacto permite inferencia rápida en CPU (< 1 s tras carga inicial) sin requerir GPU.
- **Entrada y salida:**
  - *Entrada:* Imagen RGB `.png`, `.jpg` o `.jpeg` (≤ 10 MB), reescalada proporcionalmente a lado máximo 768 px y normalizada a `512×512` por `SegformerImageProcessor`.
  - *Salida:* Mapa de segmentación combinado con bordes de detalle, exportado en **3 formatos simultáneos**: boceto `.PNG`, plano AutoCAD `.DXF` (`R2010`, capa `PROTEO_TRAZOS`, entidades `LWPOLYLINE`) y gráfico vectorial `.SVG`.
- **Limitaciones identificadas:**
  - Entrenado con fachadas rectificadas (378 imágenes de entrenamiento en CMP): fotografías con perspectiva muy inclinada o baja iluminación reducen la precisión de ventanas/balcones.
  - La clase `vegetation_occluder` se clasifica como fondo por ausencia de vegetación etiquetada en el dataset base.
  - La vectorización aproxima contornos con polilíneas Ramer-Douglas-Peucker (`approxPolyDP`), no mediante curvas Bézier/NURBS nativas.

### B. Modo Anime — `Animagine XL 3.1 + ControlNet Depth + MiDaS` (`per58t/proteo-anime-api`)
- **Identificación:** Pipeline generativo remoto alojado en Hugging Face Spaces (`per58t/proteo-anime-api`, endpoint `/generar_anime`, hardware ZeroGPU A10G).
- **Justificación:** Ofrece estilización anime de alta calidad conservando la composición original gracias al mapa de profundidad MiDaS + ControlNet, sin sobrecargar la imagen Docker local con pesos de difusión de varios gigabytes.
- **Entrada y salida:**
  - *Entrada:* Fotografía RGB preprocesada + perfil (`general`, `portrait`, `character`, `background`) + parámetros (`strength`, `controlnet_scale`, `guidance_scale`, `steps`, `seed`).
  - *Salida:* Ilustración `.PNG` validada mediante firma binaria y guardada en `outputs/anime_{job_id}.png`.
- **Limitaciones identificadas:**
  - Depende de conectividad a internet hacia Hugging Face Spaces y disponibilidad de cola ZeroGPU (puede presentar *cold start* en la primera petición).
  - La cuota gratuita ZeroGPU es compartida; por ello el cliente implementa timeouts configurables y mapeo limpio de errores HTTP `502`/`503`.
  - Solo exporta imagen `.PNG` (no genera planos `.DXF`/`.SVG`).

---

## 4. Despliegue con Docker y Docker Compose (Recomendado)

El `Dockerfile` construye una imagen portable sobre `python:3.11-slim`, instala PyTorch CPU + dependencias de Planos en el entorno principal, crea un entorno aislado `/opt/anime-venv` (`requirements-anime.txt`) para el worker Anime, precarga `model.safetensors` (~14.2 MB) en tiempo de build para funcionamiento offline del Modo Planos, ejecuta la aplicación bajo un usuario sin privilegios (`appuser`) y define un `HEALTHCHECK` automático sobre `/health`.

### Con Docker Compose
```bash
cp .env.example .env
docker compose up --build -d
docker compose ps
```

### Con Docker CLI directo
```bash
docker build -t proteo-ai:latest .
docker run -d --name proteo-ai-web -p 8000:8000 -v "${PWD}/outputs:/app/outputs" proteo-ai:latest
```

### Verificación del contenedor en ejecución
- **Interfaz Web:** `http://localhost:8000/`
- **Estado y metadatos IA:** `http://localhost:8000/health`
- **Documentación OpenAPI / Swagger:** `http://localhost:8000/docs`
- **Logs del contenedor:** `docker compose logs -f proteo-ai`
- **Detener y limpiar:** `docker compose down`

---

## 5. Instalación y Ejecución Local (Sin Docker)

Requisitos: Python 3.11+ y `pip`.

```bash
git clone https://github.com/bajedec/Proteo-AI.git
cd Proteo-AI

python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

# 1. Instalar PyTorch CPU y dependencias del proyecto
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt

# 2. Descargar pesos locales de SegFormer-B0 (~14.2 MB)
python -m src.proteo.planos.download_model

# 3. Configurar entorno (opcional; los valores por defecto ya funcionan)
cp .env.example .env

# 4. Iniciar servidor FastAPI
uvicorn src.app:app --host 0.0.0.0 --port 8000 --reload
```

### Variables de Entorno (`.env.example`)

| Variable | Obligatoria | Valor por defecto | Descripción |
|---|---|---|---|
| `HF_SPACE_ID` | No | `per58t/proteo-anime-api` | Space Gradio remoto para el modo Anime. |
| `HF_API_NAME` | No | `/generar_anime` | Endpoint Gradio del Space. |
| `HF_TIMEOUT_SECONDS` | No | `300` | Tiempo máximo de espera (cola ZeroGPU + cold start). |
| `HF_TOKEN` | No | vacío | Token de Hugging Face opcional (solo si el Space es privado). |
| `APP_PORT` | No | `8000` | Puerto expuesto por Docker Compose. |

---

## 6. Pruebas Automatizadas, Cobertura y Linter

```bash
# Suite completa (86 pruebas: 85 aprobadas, 1 real omitida; incluye 7/7 ATDD) + cobertura (>= 60%, actual 93%)
python -m coverage run -m unittest discover -s tests -v
python -m coverage report --fail-under=60

# Suite ATDD aislada (7 escenarios Dado/Cuando/Entonces)
python -m unittest tests.test_acceptance_atdd -v

# Verificación estricta de estilo PEP8 (0 errores)
python -m flake8 src/ tests/ --max-line-length=120
```

### Prueba manual opcional contra ZeroGPU real (consume cuota GPU)
```powershell
$env:RUN_HF_INTEGRATION="1"; python -m unittest tests.test_hf_integration_real -v
```

---

## 7. Endpoints Principales

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/` | Interfaz web *Precision Dark Studio* con comparador Antes/Después, Zoom/Pan y grilla CAD. |
| `GET` | `/health` | Estado del servicio, versión, metadatos de `SegFormer-B0` y configuración remota de Anime. |
| `POST` | `/api/process` | Procesa una imagen en modo `planos` (local) o `anime` (remoto) con validación estricta. |
| `GET` | `/api/download/{filename}` | Descarga segura de los archivos generados (`.dxf`, `.svg`, `.png`). |
