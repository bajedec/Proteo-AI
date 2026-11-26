# Guía de Sustentación en Vivo — Semana 15 (Consolidado 2)

**Proyecto:** Proteo AI | **Equipo:** Baje de C++ | **Meta:** 20 / 20 puntos

---

## 1. Guion de Demostración en Tiempo Real (8–10 minutos)

### Bloque A — Presentación General (1 min)
- **Sistema:** Proteo AI (`v1.1.0`), aplicación web híbrida para convertir fotografías en planos CAD 2D (`.DXF`, `.SVG`, `.PNG`) e ilustraciones anime (`.PNG`).
- **Problemática:** El calco manual de fachadas hacia CAD consume horas; las soluciones generativas pesadas suelen exigir GPUs costosas inaccesibles para estudiantes o equipos indie.
- **Stack:** Python 3.11, FastAPI, Tailwind/JS, PyTorch CPU + SegFormer-B0, OpenCV, `ezdxf`, Hugging Face ZeroGPU (`gradio_client`), Docker y Docker Compose.

### Bloque B — Despliegue Práctico con Docker (2.5 min)
Mostrar `Dockerfile` y `docker-compose.yml` en pantalla y ejecutar en vivo:
```powershell
# 1. Construir y levantar el contenedor
docker compose up --build -d

# 2. Verificar que el contenedor esté UP y (healthy)
docker compose ps

# 3. Verificar estado del servicio y metadatos IA
curl.exe -s http://localhost:8000/health
```
Puntos clave a explicar del `Dockerfile`:
- Base ligera `python:3.11-slim` + `libglib2.0-0` y `curl`.
- Instalación de **PyTorch solo CPU** (sin CUDA) para mantener la imagen ligera y portable.
- Precarga de `model.safetensors` (~14.2 MB) en build mediante `python -m src.proteo.planos.download_model` → el contenedor arranca listo incluso sin internet en el modo Planos.
- Seguridad con usuario no-root `appuser` y `HEALTHCHECK` sobre `/health`.
- Volumen `./outputs:/app/outputs` en `docker-compose.yml` para persistir los planos exportados.

### Bloque C — Demostración Funcional y Modelo de IA (4 min)
Abrir `http://localhost:8000/` (corriendo **desde el contenedor Docker**):
1. **Validación de errores:** Intentar subir un archivo `.pdf` → mostrar que el frontend y `/api/process` rechazan la extensión con error claro (`400 Bad Request`).
2. **Modo Planos (IA Local — SegFormer-B0):**
   - Subir `tests/fachada_prueba.jpg`.
   - Pulsar **Generar boceto técnico** → mostrar resultado en ~0.5–1.5 s.
   - Usar el **comparador Antes/Después**, **Zoom/Pan**, **Grilla** e **Invertir**.
   - Descargar **`.DXF`** (AutoCAD R2010), **`.SVG`** y **`.PNG`** y confirmar que aparecen en la carpeta local `outputs/` gracias al volumen Docker.
3. **Modo Anime (IA Remota — Hugging Face ZeroGPU):**
   - Cambiar a **Anime**, seleccionar perfil (`General` o `Retrato`), explicar que el cliente Gradio envía la imagen al Space `per58t/proteo-anime-api` (Animagine XL 3.1 + ControlNet Depth + MiDaS).
   - *(Opcional en vivo si hay buena red)*: pulsar **Generar ilustración anime** con `steps=15`.

### Bloque D — Repositorio GitHub, Calidad y Limitaciones (1.5 min)
- Mostrar el repositorio GitHub (`README.md`, `Dockerfile`, `docker-compose.yml`, `requirements.txt`, `src/`, `tests/`).
- Mostrar cobertura (**88%+**, supera el mínimo de 60%) y **0 errores de `flake8`**.
- Mencionar explícitamente las **limitaciones reales** de ambos modelos (muestra rigor técnico ante el docente).

---

## 2. Banco de Preguntas Técnicas del Docente (Para todo el equipo)

1. **¿Por qué eligieron SegFormer-B0 en vez de solo Canny o un modelo más grande?**
   - Canny puro detecta todo contraste (nubes, sombras, textura de ladrillo) ensuciando el plano CAD. SegFormer-B0 (3.7M parámetros, ~14.2 MB) segmenta semánticamente muros, ventanas, puertas y balcones y corre en CPU en menos de 1 segundo tras cargarse.
2. **¿Por qué usan arquitectura híbrida (Planos local + Anime remoto)?**
   - SegFormer-B0 pesa 14.2 MB y corre fluido en cualquier CPU; en cambio Animagine XL 3.1 + ControlNet Depth requiere varios GB de VRAM. Delegar Anime a Hugging Face ZeroGPU mantiene el contenedor Docker liviano y portable.
3. **¿Cómo garantizan que no se suban pesos pesados ni credenciales a GitHub?**
   - `.gitignore` excluye `model.safetensors` y `.env`; los pesos de SegFormer se descargan automáticamente en `docker build` o CI con `python -m src.proteo.planos.download_model`, y `HF_TOKEN` se enmascara en logs con `_redact_secret`.
4. **¿Qué pasa en la aplicación si el Space remoto de Hugging Face falla o demora?**
   - `HuggingFaceAnimeClient` controla timeouts (`HF_TIMEOUT_SECONDS`) y errores de red/Gradio devolviendo HTTP `502` o `503` sin afectar el modo Planos ni derribar el servidor FastAPI.
5. **¿Para qué sirve el volumen `./outputs:/app/outputs` en `docker-compose.yml`?**
   - Garantiza persistencia: los planos `.DXF`, `.SVG` y `.PNG` generados dentro del contenedor permanecen accesibles en el host aunque el contenedor se reinicie o elimine.
6. **¿Cuáles son las limitaciones de los modelos?**
   - *SegFormer-B0:* entrenado con fachadas rectificadas (378 imágenes CMP), menor precisión en ángulos extremos o con mucha vegetación, y salida poligonal aproximada (RDP) en lugar de curvas NURBS.
   - *Anime ZeroGPU:* requiere internet, sujeto a cola/cold-start y cuota gratuita compartida, y solo exporta `.PNG`.
