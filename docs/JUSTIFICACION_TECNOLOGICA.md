# Justificación Tecnológica y Comparativa con Alternativas — Proteo AI

**Proyecto:** Proteo AI (`v1.1.0`) — **Equipo:** Baje de C++  
**Asignatura:** Construcción de Software — Universidad Continental (Sprint Review Final)  
**Criterio de rúbrica atendido:** `4.j` (Justificación de técnicas, metodologías y herramientas comparándolas con otras alternativas)

---

## 1. Técnicas y Metodologías de Ingeniería de Software

| Área | Selección en Proteo AI | Alternativas evaluadas | Justificación técnica de la elección |
|---|---|---|---|
| **Desarrollo iterativo y trazabilidad** | Enfoque iterativo basado en **Product Backlog (8 PBIs)**, **Historias de Usuario**, **Definition of Done (`DOD-01..07`)** e integración vía **Pull Requests (`dev → master`)**. | Desarrollo en cascada o commits directos sin revisión sobre una sola rama. | Permite entregar incrementos verificables (Planos → UI CAD → Anime → Docker → ATDD → Experimentación), aislar regresiones y validar calidad en CI antes de integrar en `master`. |
| **Calidad guiada por pruebas** | **TDD** (ciclos Red–Green–Refactor en validadores) + **ATDD** (7 escenarios *Dado/Cuando/Entonces* en `test_acceptance_atdd.py`) + **`unittest` / `coverage` (93 %)** + **`flake8`**. | Pruebas únicamente manuales o pruebas escritas al final sin criterio de aceptación. | TDD garantiza reglas de dominio sin regresiones (`src/validadores.py` al `99 %`); ATDD valida contratos completos HTTP + archivos `.PNG`/`.DXF`/`.SVG` desde la perspectiva del usuario; `unittest` viene en la biblioteca estándar sin dependencias extra. |
| **Arquitectura de software** | **Arquitectura híbrida y en capas** (Presentación, Controlador HTTP, Validadores, Servicios IA local/remoto y Clientes externos) con doble validación (cliente + servidor). | Arquitectura monolítica acoplada (todo en un script) o ejecución 100 % en nube. | Separa responsabilidades, permite testear el Frontend sin descargar pesos pesados, mantiene **Modo Planos operativo offline** y aísla fallos de red del Modo Anime (`502/503`) sin afectar el servidor principal. |

---

## 2. Stack de Backend, Frontend e Interfaz Gráfica

| Componente | Tecnología elegida | Alternativas comparadas | Por qué es superior para Proteo AI |
|---|---|---|---|
| **Backend Web y API** | **FastAPI + Uvicorn (ASGI)** | Flask (WSGI), Django | FastAPI ofrece validación de tipos nativa, documentación interactiva automática (`/docs` OpenAPI/Swagger) y soporte asíncrono (`asyncio.to_thread`) indispensable para no bloquear el servidor durante inferencias remotas de 15–45 s. Django resultaba sobredimensionado (no requerimos ORM/base de datos relacional). |
| **Frontend / GUI** | **HTML5 semántico + Jinja2 + Tailwind CSS + JavaScript ES6** | React / Next.js (Node.js), Gradio embebido | Frente a React/Next.js: elimina la necesidad de Node.js y `node_modules` dentro de Docker (ahorra cientos de MB y tiempo de build). Frente a Gradio: permite construir un visor CAD a medida (*Precision Dark Studio*) con comparador Antes/Después (`clip-path`), Zoom/Pan, grilla e inversión de polaridad. |
| **Validación y Seguridad** | **Validadores puros (`src/validadores.py`) + `os.path.basename()` + `_redact_secret()`** | Validar solo en HTML/JS o confiar en rutas directas | La validación doble mejora la UX en el navegador y blinda la API ante peticiones directas (`curl`/Postman); `basename` mitiga *path traversal* y `_redact_secret` evita fuga de `HF_TOKEN` en logs o respuestas HTTP. |

---

## 3. Modelos de Inteligencia Artificial y Visión Computacional

| Componente | Tecnología elegida | Alternativas comparadas | Por qué es superior para Proteo AI |
|---|---|---|---|
| **IA Local — Modo Planos** | **SegFormer-B0** (`Marco333/segformer-b0-facade-cmp`, ~3.7M params, 14.2 MB `safetensors`) + **OpenCV Headless** + **Ramer-Douglas-Peucker (`approxPolyDP`)** + **`ezdxf`** | Solo OpenCV Canny / Sobel; modelos pesados de segmentación (SAM, Mask2Former) | **Frente a Canny puro:** Canny no distingue contexto y satura el plano `.DXF` con ruido de cielo, sombras y ladrillos; SegFormer-B0 segmenta 6 clases arquitectónicas (`facade_wall IoU = 0.867`). **Frente a SAM/Mask2Former:** pesan cientos de MB o GB y requieren GPU; SegFormer-B0 pesa 14.2 MB, usa formato seguro `safetensors` y corre en CPU en `< 1 s` (y `0.088 s` mediana en GTX 1650). |
| **Vectorización y Exportación CAD** | **`ezdxf` (`R2010` / `LWPOLYLINE`) + SVG XML nativo** | Exportar únicamente imagen raster (`.PNG`) | Los usuarios de arquitectura y modelado 3D necesitan entidades vectoriales editables por capas (`PROTEO_TRAZOS`) compatibles con AutoCAD, LibreCAD, Blender e Illustrator. |
| **IA Remota — Modo Anime** | **Hugging Face Spaces ZeroGPU (`per58t/proteo-anime-api`)** con **Animagine XL 3.1 + ControlNet Depth + MiDaS** vía `gradio_client` | Ejecutar SDXL localmente en Docker; APIs comerciales de pago (OpenAI/Midjourney) | **Frente a SDXL local:** exigiría > 6–8 GB de VRAM y dispararía el tamaño de Docker a más de 10 GB. **Frente a APIs comerciales:** tienen costo por imagen y menor control geométrico; ControlNet Depth + MiDaS preserva la composición de la foto en GPU A10G gratuita. |
| **Preprocesamiento de Imágenes** | **Pillow (`exif_transpose`, conversión `RGBA → RGB`, filtro `LANCZOS`)** | Enviar bytes crudos al Space remoto | Corrige fotos rotadas desde móviles (EXIF), evita artefactos en transparencias y controla resolución máxima (`832×1152`) reduciendo ancho de banda y errores remotos. |

---

## 4. Despliegue, Contenerización y CI/CD

| Componente | Herramienta elegida | Alternativas comparadas | Por qué es superior para Proteo AI |
|---|---|---|---|
| **Imagen base y PyTorch** | **`python:3.11-slim` + PyTorch CPU (`whl/cpu`)** | `python:3.11` completo, imágenes base NVIDIA CUDA | Evita > 2 GB de binarios CUDA innecesarios para despliegue portable, logrando una imagen comprimida de ~521 MB compatible con cualquier PC Windows, Linux o macOS. |
| **Aislamiento de dependencias** | **Doble entorno Python** (principal + `/opt/anime-venv` con `requirements-anime.txt`) | Un solo `requirements.txt` compartido | Resuelve incompatibilidades entre rangos de `huggingface-hub` requeridos por `transformers` y los de `gradio_client`, garantizando estabilidad reproducible tanto en local como en Docker. |
| **Orquestación y Persistencia** | **Docker Compose** (puerto `8000:8000`, volumen `./outputs:/app/outputs`, `HEALTHCHECK`, usuario `appuser`) | Instalación manual en cada PC; Kubernetes | Despliegue en un solo comando (`docker compose up --build -d`), persistencia de planos en el host, seguridad *non-root* y monitoreo de salud (`healthy`). Kubernetes sería sobreingeniería para una aplicación de servicio único. |
| **CI/CD** | **GitHub Actions** (`.github/workflows/ci.yml` en `dev` y `master`) | Jenkins autohospedado o sin CI | Integración nativa con GitHub sin infraestructura externa: valida `flake8`, `unittest`, `coverage >= 60 %` y `docker compose config --quiet` en cada PR. |
