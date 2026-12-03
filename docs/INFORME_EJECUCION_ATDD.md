# Informe de Ejecución ATDD — Proteo AI

**Fecha de ejecución:** 03/12/2026
**Rama / Commit base:** `dev` (`c257bc7`, sin modificaciones en `src/`, Docker ni CI/CD)
**Entorno de ejecución:** `.venv` (Python `3.12.10`)
**Suite ejecutada:** [tests/test_acceptance_atdd.py](../tests/test_acceptance_atdd.py) y suite completa `tests/`

---

## 1. Resumen ejecutivo de ejecución

| Verificación | Comando ejecutado | Ejecutadas | Aprobadas | Fallidas | Omitidas / Pendientes | Resultado |
|---|---|---:|---:|---:|---:|---|
| **Linter PEP8** | `.venv\Scripts\python.exe -m flake8 src/ tests/ --max-line-length=120` | — | — | 0 | 0 | **Aprobado (0 errores)** |
| **Suite ATDD aislada** | `.venv\Scripts\python.exe -m unittest tests.test_acceptance_atdd -v` | 7 | 7 | 0 | 0 | **OK (8.963 s)** |
| **Suite completa + Coverage** | `.venv\Scripts\python.exe -m coverage run -m unittest discover -s tests -v` | 86 | 85 | 0 | 1 | **OK (13.281 s, cobertura 93 %)** |

---

## 2. Detalle de pruebas de aceptación (`tests/test_acceptance_atdd.py`)

| Caso | Criterio | Flujo / Alcance | Estado | Verificaciones comprobadas |
|---|---|---|---|---|
| `test_ca01_planos_fachada_real_genera_png_dxf_svg` | **CA-PLANOS-01** | Carga real de `tests/fachada_prueba.jpg` → `POST /api/process` (`mode=planos`) → `SegFormer-B0` → descarga `.PNG`, `.DXF`, `.SVG` | **Aprobada** | HTTP `200`, `polylines > 0`, `Content-Type` correcto en las 3 descargas, PNG válido en Pillow, DXF `AC1024` legible con `ezdxf` (capa `PROTEO_TRAZOS` y `LWPOLYLINE`), SVG con `<svg`, `stroke-width="2.0"` y `<polygon` |
| `test_ca02_planos_sin_aislamiento_y_rdp_personalizado` | **CA-PLANOS-02** | `mode=planos`, `preset=minimal`, `isolate_bg=false`, `rdp_tolerance=2.5` | **Aprobada** | HTTP `200`, descarga válida de `.DXF` y `.SVG` |
| `test_ca03_planos_rechaza_imagen_corrupta_y_parametros_invalidos` | **CA-PLANOS-03** | Bytes corruptos con `.jpg`, `rdp_tolerance=50.0` y `line_weight=0.05` | **Aprobada** | HTTP `400` en los 3 casos con mensaje descriptivo |
| `test_ca04_anime_flujo_extremo_a_extremo_con_gradio_mockeado` | **CA-ANIME-01** | JPEG EXIF (`200×100` rotado → `100×200` RGB) → `POST /api/process` (`mode=anime`) → `ejecutar_worker_anime` → `worker.main` → `AnimeService` → `PromptManager` → `HuggingFaceAnimeClient` (con `gradio_client` mockeado) → descarga `.PNG` | **Aprobada** | Contrato oficial `/generar_anime` en `per58t/proteo-anime-api`, prompt `portrait`, `dxf_url=None`, `svg_url=None`, descarga `200` de PNG válido en Pillow |
| `test_ca05_anime_rechaza_parametros_fuera_de_rango` | **CA-ANIME-02** | Perfil inválido (`mecha`), `seed=-5`, `steps=99`, `strength=2.0`, `guidance_scale=30.0`, `controlnet_scale=3.0` | **Aprobada** | HTTP `400` en todos los casos sin invocar `gradio_client.Client` |
| `test_ca06_anime_gestiona_fallos_operacionales_sin_filtrar_secretos` | **CA-ANIME-03** | `ANIME_PYTHON` ausente, fallo remoto con `HF_TOKEN`, `TimeoutExpired` y salida no-JSON | **Aprobada** | Códigos `503`, `502`, `504` y `500` respectivamente, sin filtrar `HF_TOKEN` |
| `test_ca07_salud_y_ui_exponen_ambos_motores_sin_secretos` | **CA-GENERAL-01** | `GET /` y `GET /health` con `HF_TOKEN` activo | **Aprobada** | HTTP `200`, motores `["planos", "anime"]`, `weights_present=true`, Space `/generar_anime` y cero fugas del token |

---

## 3. Cobertura alcanzada después de incorporar ATDD

Comando: `.venv\Scripts\python.exe -m coverage report --fail-under=60`

| Módulo | Instrucciones | Sin cubrir | Cobertura |
|---|---:|---:|---:|
| `src/app.py` | 126 | 6 | **95 %** |
| `src/proteo/anime/config.py` | 52 | 3 | **94 %** |
| `src/proteo/anime/prompt_manager.py` | 27 | 0 | **100 %** |
| `src/proteo/anime/service.py` | 34 | 0 | **100 %** |
| `src/proteo/anime/worker.py` | 13 | 1 | **92 %** |
| `src/proteo/clients/huggingface_client.py` | 125 | 5 | **96 %** |
| `src/proteo/image/preprocessor.py` | 44 | 2 | **95 %** |
| `src/proteo/planos/download_model.py` | 27 | 27 | **0 %** |
| `src/proteo/planos/service.py` | 161 | 8 | **95 %** |
| `src/validadores.py` | 102 | 1 | **99 %** |
| **TOTAL** | **711** | **53** | **93 %** |

---

## 4. Hallazgo QA detectado durante la implementación ATDD

Durante el diseño y primera corrida de `CA-ANIME-02` se detectó un comportamiento real relevante en [`src/app.py`](../src/app.py):
- `anime_profile` y `seed` se validan directamente en `src/app.py` antes de lanzar `ejecutar_worker_anime`.
- En cambio, `steps`, `strength`, `guidance_scale` y `controlnet_scale` no se validan en `src/app.py`, sino dentro del subproceso (`AnimeService.procesar_anime`), el cual lanza `ValueError` y es mapeado correctamente por `ejecutar_worker_anime` a HTTP `400`.
- **Recomendación QA (sin modificar `src/app.py` en esta entrega):** trasladar la validación de esos cuatro hiperparámetros al punto de entrada en `src/app.py` evitaría iniciar un subproceso `.venv_anime` cuando llegan valores fuera de rango.

---

## 5. Pruebas fallidas y pruebas pendientes

- **Pruebas fallidas en la corrida final:** **0**.
- **Pruebas omitidas / pendientes:**
  1. `tests.test_hf_integration_real.TestIntegracionRealHuggingFace.test_generar_anime_en_space_real` (**omitida por diseño**): requiere `RUN_HF_INTEGRATION=1` en el entorno `.venv_anime` (con `gradio_client` instalado) para invocar el Space real `per58t/proteo-anime-api` consumiendo cuota ZeroGPU.
  2. **Pruebas E2E en navegador real (UI + JavaScript):** la ejecución del flujo cliente (`static/js/app.js` con DOM real en navegador) y el levantamiento completo en Docker en esta máquina permanecen pendientes de verificación manual/operativa.
