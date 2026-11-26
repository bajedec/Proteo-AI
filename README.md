# Proteo AI — CAD & Anime Studio

## Equipo: Baje de C++ (Universidad Continental)
- Diego Isaias Gutierrez Ruiz — DevOps / CI-CD
- Saul Adain Huillca Rodriguez — Desarrollador Frontend
- Oscar Josue Pastor Quispe — Desarrollador Fullstack
- Flor Camila Huallpa Cobos — QA / Testing
- Humberto Zamora Moscoso — Desarrollador Backend

---

## 1. Arquitectura

Proteo AI es una aplicación **híbrida**: la interfaz, la validación y el
procesamiento de planos son locales; la inferencia de anime ocurre en un Space
remoto de Hugging Face con GPU ZeroGPU. El contenedor local **no** instala
PyTorch, Diffusers, Transformers ni pesos de modelos.

```text
Navegador (templates/index.html + static/js/app.js)
        │  multipart/form-data: file, mode, preset, line_weight,
        │  rdp_tolerance, isolate_bg, anime_profile, seed
        ▼
FastAPI local (src/app.py)
        │
        ├── mode=planos ──► src/proteo/planos/service.py (OpenCV, ezdxf)
        │                        └── outputs/{sketch.png, plano.svg, plano.dxf}
        │
        └── mode=anime ───► src/proteo/anime/service.py
                                 │ 1. preproceso local (EXIF, RGB, escala)
                                 │ 2. prompts desde prompts/anime/*.txt
                                 │ 3. cliente Gradio
                                 ▼
                        src/proteo/clients/huggingface_client.py
                                 │ gradio_client.Client + handle_file
                                 ▼
                        Space per58t/proteo-anime-api
                                 │ POST /generar_anime (8 parámetros)
                                 │ ZeroGPU: Animagine XL 3.1 + ControlNet Depth + MiDaS
                                 ▼
                        PNG temporal de Gradio
                                 │ validación de firma PNG + copia
                                 ▼
                        outputs/anime_{job_id}.png  (volumen persistente)
                                 │
                                 ▼
                        /api/download/{filename} → visualización y descarga
```

### Estructura del proyecto

```text
Proteo-AI/
├── .github/workflows/ci.yml
├── prompts/anime/
│   ├── base.txt
│   ├── portrait.txt
│   ├── character.txt
│   ├── background.txt
│   └── negative.txt
├── src/
│   ├── app.py                    # Controlador FastAPI
│   ├── validadores.py            # Validación de dominio
│   └── proteo/
│       ├── anime/
│       │   ├── config.py         # Space, endpoint, defaults y rangos
│       │   ├── prompt_manager.py
│       │   └── service.py        # Orquestación del flujo anime
│       ├── clients/
│       │   └── huggingface_client.py
│       ├── image/
│       │   └── preprocessor.py
│       └── planos/
│           └── service.py
├── static/, templates/
├── tests/
├── outputs/                      # Resultados generados (volumen Docker)
├── .env.example
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

---

## 2. Instalación local

Requisitos: Python 3.11+ (probado con 3.11/3.15) y, opcionalmente, Docker.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

> `requirements.txt` fija `gradio_client>=2.7.0,<3.0.0`: es la API verificada
> contra el Space real (`Client(token=..., verbose=..., httpx_kwargs=...)`,
> `handle_file()` y `predict(**kwargs, api_name=...)`). No se descarga ningún
> modelo de IA en local.

---

## 3. Variables de entorno

Copia `.env.example` a `.env`. **Nunca** subas `.env` ni tokens reales a Git.

| Variable | Obligatoria | Valor por defecto | Descripción |
|---|---|---|---|
| `HF_SPACE_ID` | No | `per58t/proteo-anime-api` | Space Gradio que ejecuta la inferencia. |
| `HF_API_NAME` | No | `/generar_anime` | Endpoint Gradio real del Space. |
| `HF_TIMEOUT_SECONDS` | No | `300` | Espera máxima de la llamada (cola ZeroGPU + cold start). |
| `HF_TOKEN` | No | vacío | Token de Hugging Face **opcional**. Solo si el Space se vuelve privado. |
| `APP_PORT` | No | `8000` | Puerto publicado por Docker Compose. |

El Space es **público** (`private: false`, endpoint con visibilidad pública):
no requiere `MI_API_KEY` ni ningún otro secreto. Si en el futuro se privatiza,
define `HF_TOKEN` en tu entorno (o en el gestor de secretos del despliegue);
el cliente lo pasa como `token=` y lo enmascara en logs y mensajes de error.

---

## 4. Ejecución de FastAPI

```bash
uvicorn src.app:app --host 0.0.0.0 --port 8000 --reload
```

- Interfaz web: `http://localhost:8000/`
- Estado: `http://localhost:8000/health`

`/health` devuelve, entre otros campos:

```json
{
  "status": "ok",
  "engines": ["planos", "anime"],
  "anime_remote_configured": true,
  "anime_space_id": "per58t/proteo-anime-api",
  "anime_api_name": "/generar_anime",
  "anime_auth_mode": "public"
}
```

---

## 5. Ejecución con Docker

```bash
cp .env.example .env
docker compose up --build
```

La aplicación queda en `http://localhost:8000`. El volumen
`./outputs:/app/outputs` conserva los PNG/SVG/DXF generados entre reinicios y
recreaciones del contenedor. La imagen solo contiene FastAPI, `gradio_client`,
OpenCV headless, Pillow, NumPy, ezdxf y el servidor web.

---

## 6. Modo Planos (local, sin Hugging Face)

1. Selecciona **Planos 2D** en la interfaz.
2. Ajusta `line_weight`, `rdp_tolerance` e `isolate_bg`.
3. Sube una imagen y pulsa **Generar Boceto Técnico**.

Pipeline: escala de grises → filtro bilateral → Canny → aproximación RDP →
boceto PNG, SVG vectorial y DXF R2010 con capa `PROTEO_TRAZOS`. Todo el
procesamiento ocurre en CPU local y **no depende** de Hugging Face.

---

## 7. Modo Anime (Hugging Face ZeroGPU)

1. Selecciona **Anime IA**.
2. Elige perfil (`general`, `portrait`, `character`, `background`) y, si quieres, una semilla.
3. Sube una fotografía (`.png`, `.jpg`, `.jpeg`, máximo 10 MB) y pulsa
   **Generar Ilustración Anime**.

Secuencia real:

```text
Interfaz → FastAPI → AnimeService → HuggingFaceAnimeClient (gradio_client)
        → Space per58t/proteo-anime-api → /generar_anime → PNG
        → validación de firma PNG → outputs/anime_{job_id}.png → /api/download/{archivo}
```

### Contrato real del Space

- Space: `per58t/proteo-anime-api` (SDK Gradio, hardware `zero-a10g`, público).
- Endpoint: **`/generar_anime`** (no existe `/predict`).
- Salida: **una** imagen PNG.
- Ocho parámetros, en este orden:

| # | Parámetro | Tipo | Default | Rango |
|---|---|---|---|---|
| 1 | `input_img` | archivo (`handle_file`) | — | requerido |
| 2 | `prompt` | texto | prompt base anime | — |
| 3 | `negative_prompt` | texto | negativo base | — |
| 4 | `strength` | float | `0.75` | 0.10 – 1.00 |
| 5 | `controlnet_scale` | float | `0.65` | 0.00 – 1.50 |
| 6 | `guidance_scale` | float | `7.0` | 1.00 – 15.00 |
| 7 | `steps` | entero | `35` | 10 – 50 |
| 8 | `seed` | entero | `42` | `-1` = aleatoria |

`width`, `height`, `precision` y `api_key` **no** forman parte de la API: el
Space ajusta internamente la resolución a múltiplos de 64 (mínimo 512) y no
solicita autenticación.

### Prompts

Se conservan las plantillas de `prompts/anime/`: `base.txt` (anime japonés,
líneas definidas, nitidez, key visual) combinado con el perfil elegido y
`negative.txt`. No se reemplazan ni se generan prompts desde el código.

### Errores gestionados

| Situación | Excepción | HTTP |
|---|---|---|
| Falta `HF_SPACE_ID` o `gradio_client` | `HuggingFaceConfigError` | 503 |
| Timeout, DNS, red caída | `HuggingFaceConnectionError` | 502 |
| `AppError` del Space (p. ej. OOM, imagen inválida) | `HuggingFaceResponseError` | 502 |
| Respuesta vacía, no PNG, archivo inexistente | `HuggingFaceResponseError` | 502 |
| Imagen de entrada inválida o > 10 MB | `ValueError` | 400 |

El resultado final en `outputs/` nunca se elimina: solo se borra el PNG
temporal de entrada creado por `AnimeService`.

---

## 8. Pruebas

### Pruebas unitarias (simuladas, sin GPU)

```bash
python -m unittest discover -s tests -v
python -m coverage run -m unittest discover -s tests
python -m coverage report --fail-under=60
python -m flake8 src/ tests/ --max-line-length=120
```

Todas las pruebas del flujo anime usan **mocks** de `gradio_client`
(`client_factory` y `file_handler`): no hay red, no se consume cuota ZeroGPU y
no se descargan modelos. Cubren orden y valores de los ocho parámetros, PNG
válido, archivo persistente, respuestas inválidas, `AppError`, timeout de
Python y de httpx, y enmascaramiento de `HF_TOKEN`.

### Prueba de integración real (opcional, consume GPU)

```bash
# Windows (PowerShell)
$env:RUN_HF_INTEGRATION=1; python -m unittest tests.test_hf_integration_real -v
# Linux/macOS
RUN_HF_INTEGRATION=1 python -m unittest tests.test_hf_integration_real -v
```

Esta prueba llama **una vez** al Space real con `steps=10`, valida la firma
PNG y muestra tamaño y latencia. Sin `RUN_HF_INTEGRATION=1` se omite
automáticamente (`skipUnless`) y nunca se ejecuta en CI.

| Suite | Red | Cuota GPU | Cuándo |
|---|---|---|---|
| `unittest discover -s tests` | No | No | Siempre / CI |
| `test_hf_integration_real` | Sí | Sí | Solo manual, bajo pedido |

---

## 9. Endpoints

- `GET /`: interfaz web *Precision Dark Studio*.
- `GET /health`: estado, motores y configuración remota (sin secretos).
- `POST /api/process`: `file` + `mode` (`planos` por defecto, `anime`), con
  `preset`, `line_weight`, `rdp_tolerance`, `isolate_bg`, `anime_profile`,
  `seed` y, opcionalmente, `steps`, `guidance_scale`, `strength`,
  `controlnet_scale` (si se omiten se usan los defaults del Space).
- `GET /api/download/{filename}`: descarga de `.png`, `.svg` y `.dxf`.

