# Documentación Técnica — Proteo AI (Consolidado 2 / Semana 15)

**Institución:** Universidad Continental — Ingeniería de Sistemas e Informática  
**Asignatura:** Construcción de Software (Unidad IV: Implementación y despliegue ágil)  
**Equipo:** Baje de C++ (Diego Gutiérrez, Saul Huillca, Oscar Pastor, Flor Huallpa, Humberto Zamora)  
**Versión del sistema:** `1.1.0`

---

## 1. Visión General y Diseño de Software

Proteo AI sigue una arquitectura en capas desacoplada que separa presentación, control HTTP, validación de dominio, inferencia de IA y persistencia de resultados:

1. **Capa de Presentación (`templates/index.html`, `static/js/app.js`):**
   - Interfaz web responsiva (*Precision Dark Studio*) con selector de modo (**Planos** / **Anime**), zona *drag-and-drop*, previsualización inmediata, comparador interactivo Antes/Después (cortina deslizable con soporte táctil y teclado), vistas *Lado a Lado* y *Solo resultado*, Zoom/Pan, grilla arquitectónica, inversión de polaridad y centro de descargas.
   - Consulta `/health` al inicializar para poblar la versión activa y la ficha técnica del sistema.
2. **Capa de Controlador (`src/app.py`):**
   - Expone los endpoints `GET /`, `GET /health`, `POST /api/process` y `GET /api/download/{filename}` sobre FastAPI + Uvicorn.
   - Aplica sanitización de nombres de archivo (`os.path.basename`) en descargas para prevenir *path traversal*.
   - Ejecuta la inferencia Anime en hilo secundario (`asyncio.to_thread`) sin bloquear el *event loop* de FastAPI, respetando tanto entornos locales como contenedores Linux Docker.
3. **Capa de Lógica de Negocio y Validación (`src/validadores.py`):**
   - Valida extensiones permitidas (`.png`, `.jpg`, `.jpeg`), tamaño máximo (10 MB, no vacío), modos (`planos`, `anime`), grosor de línea (`0.5–4.0`), tolerancia Ramer-Douglas-Peucker (`0.1–10.0`), perfiles Anime (`general`, `portrait`, `character`, `background`) y rangos de hiperparámetros (`seed`, `steps`, `guidance_scale`, `strength`, `controlnet_scale`).
4. **Capa de Inteligencia Artificial y Vectorización (`src/proteo/`):**
   - **Planos (`src/proteo/planos/service.py` + `download_model.py`):** Carga en patrón *singleton* thread-safe (`_MODEL_LOCK`) el modelo `SegFormer-B0` (`Marco333/segformer-b0-facade-cmp`), predice las clases arquitectónicas, combina bordes semánticos con detalles Canny filtrados bilateralmente y genera `.PNG`, `.DXF` (`R2010`, capa `PROTEO_TRAZOS`) y `.SVG`.
   - **Anime (`src/proteo/anime/` + `src/proteo/clients/huggingface_client.py` + `src/proteo/image/preprocessor.py`):** Corrige orientación EXIF, escala de forma segura, ensambla plantillas de prompts desde `prompts/anime/*.txt`, invoca `/generar_anime` en `per58t/proteo-anime-api`, enmascara credenciales (`HF_TOKEN`) en logs y valida la firma binaria PNG (`\x89PNG\r\n\x1a\n`).

---

## 2. Contrato de API y Manejo de Errores

| Código HTTP | Condición | Ejemplo de respuesta |
|---|---|---|
| `200 OK` | Procesamiento exitoso en `planos` o `anime` | `{"success": true, "mode": "planos", "latency": 0.55, "polylines": 160, "dxf_url": "...", "svg_url": "...", "png_url": "..."}` |
| `400 Bad Request` | Extensión inválida, archivo vacío, >10 MB, imagen corrupta o parámetro fuera de rango | `{"detail": "Extension de archivo no permitida"}` |
| `404 Not Found` | Archivo de descarga inexistente | `{"detail": "El archivo solicitado no existe."}` |
| `502 Bad Gateway` | Timeout, fallo de red o respuesta no-PNG del Space remoto | `{"detail": "Tiempo de espera agotado al conectar con el Space remoto."}` |
| `503 Service Unavailable` | Falta configuración `HF_SPACE_ID` o librería `gradio_client` | `{"detail": "HF_SPACE_ID no esta configurado en el entorno."}` |

---

## 3. Especificación de Despliegue con Docker

### Decisiones técnicas del `Dockerfile`
1. **Imagen base `python:3.11-slim`:** Reduce el tamaño respecto a la imagen completa de Debian manteniendo compatibilidad con ruedas binarias de PyTorch CPU, OpenCV y `ezdxf`.
2. **PyTorch solo CPU (`--index-url https://download.pytorch.org/whl/cpu`):** Evita instalar librerías CUDA (> 2 GB), reduciendo peso y tiempo de construcción para despliegue portable en cualquier laptop o servidor sin GPU.
3. **Cache de capas:** Se copia e instala `requirements.txt` antes de copiar `src/`, evitando reinstalar librerías al modificar código fuente.
4. **Portabilidad offline de SegFormer-B0:** `ARG PRELOAD_MODEL=true` ejecuta `python -m src.proteo.planos.download_model` durante el `docker build`, empaquetando `model.safetensors` (~14.2 MB) dentro de la imagen sin subir pesos pesados a GitHub.
5. **Seguridad y observabilidad:** Ejecuta Uvicorn como usuario no-root (`appuser`) y define `HEALTHCHECK` cada 30 s contra `GET /health`.

### Orquestación con `docker-compose.yml`
- Publica el puerto `${APP_PORT:-8000}:8000`.
- Inyecta variables no sensibles (`HF_SPACE_ID`, `HF_API_NAME`, `HF_TIMEOUT_SECONDS`, `HF_TOKEN`).
- Monta `./outputs:/app/outputs` para persistencia de archivos `.DXF`, `.SVG` y `.PNG` generados fuera del ciclo de vida del contenedor.
- Configura política `restart: unless-stopped` y verificación `healthcheck`.

---

## 4. Calidad de Software y CI/CD

El flujo `.github/workflows/ci.yml` ejecuta de forma estricta en cada `push` y `pull_request` sobre `main`:
1. Instalación de PyTorch CPU y `requirements.txt`.
2. Descarga automática de pesos `SegFormer-B0` mediante `python -m src.proteo.planos.download_model`.
3. Linter PEP8 (`flake8 src/ tests/ --max-line-length=120`) con tolerancia **0 errores**.
4. Suite completa de pruebas (`unittest` + `coverage report --fail-under=60`, cobertura real **88%+**).
5. Validación sintáctica de `docker-compose.yml` (`docker compose config --quiet`).
