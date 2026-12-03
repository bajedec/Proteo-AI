# Guía de Sustentación — Sprint Review (Semana 15)

| Campo | Detalle |
|---|---|
| **Proyecto** | Proteo AI — Estudio Híbrido de Planos CAD 2D e Ilustración Anime (`v1.1.0`) |
| **Asignatura** | Construcción de Software — Unidad IV / Consolidado 2 (Universidad Continental) |
| **Equipo** | Baje de C++ |
| **Repositorio** | <https://github.com/bajedec/Proteo-AI> (`dev` y `master` en commit `c257bc7`) |
| **Fecha de revisión** | 03/12/2026 |

---

## 1. Objetivo de la Sprint Review

Demostrar ante el docente que **Proteo AI** integra de forma funcional, verificable y portable:
1. Un backend **FastAPI** desacoplado con validaciones estrictas de dominio.
2. Dos motores independientes de IA: segmentación semántica local (**SegFormer-B0**) para vectorización CAD (`.PNG`, `.DXF`, `.SVG`) y transformación estilizada remota (**Animagine XL 3.1 + ControlNet Depth + MiDaS** en Hugging Face ZeroGPU) mediante cliente Gradio aislado.
3. Empaquetado reproducible con **Docker / Docker Compose**, control de calidad automatizado (**85/86 pruebas OK**, **Coverage 93 %** y **Flake8 0 errores**), evaluación experimental sobre **168 fotografías de fachadas** y claridad transparente sobre limitaciones y trabajo pendiente.

---

## 2. Guion de exposición (~15 minutos)

### Bloque 1 — Contexto, arquitectura e interfaz (3 min)
- Presentar el problema: horas invertidas en calco manual hacia CAD y alto costo de hardware para modelos SDXL locales.
- Explicar la solución híbrida en [`README.md`](../README.md): **Planos** local en CPU + **Anime** remoto en `per58t/proteo-anime-api`.
- Mostrar la arquitectura en [`src/app.py`](../src/app.py) y la interfaz web [`templates/index.html`](../templates/index.html) / [`static/js/app.js`](../static/js/app.js).

### Bloque 2 — Despliegue y verificación con Docker (3 min)
- Mostrar [`Dockerfile`](../Dockerfile) y [`docker-compose.yml`](../docker-compose.yml): base `python:3.11-slim`, PyTorch solo CPU, precarga de `SegFormer-B0`, entorno separado `/opt/anime-venv`, usuario `appuser` y `HEALTHCHECK`.
- Ejecutar el levantamiento o mostrar el contenedor sano (`docker compose ps`) y consultar `GET /health`.

### Bloque 3 — Demostración en vivo: Modo Planos y Modo Anime (4.5 min)
1. **Validación de entradas (`POST /api/process`):** subir un `.pdf` o archivo inválido para mostrar rechazo controlado `400 Bad Request`.
2. **Modo Planos (local):** cargar [`tests/fachada_prueba.jpg`](../tests/fachada_prueba.jpg) (`415 × 739`), generar plano, inspeccionar con **Comparar**, **Zoom/Pan**, **Grilla** e **Invertir**, y descargar `.DXF`, `.SVG` y `.PNG` verificando persistencia en `outputs/`.
3. **Modo Anime (remoto):** cambiar al modo Anime, elegir perfil (`general` o `portrait`), ajustar `steps` si se desea acortar espera y generar ilustración `.PNG` verificando el resultado en pantalla y descarga.

### Bloque 4 — Ingeniería de software: separación de entornos, pruebas, Coverage y Flake8 (3 min)
- Explicar por qué existen `.venv` (`requirements.txt`) y `.venv_anime` (`requirements-anime.txt`), y el rol de [`src/proteo/anime/worker.py`](../src/proteo/anime/worker.py).
- Mostrar los resultados reales de `unittest` (85 aprobadas + 1 omitida por `RUN_HF_INTEGRATION`, incluyendo 7 escenarios ATDD en `tests/test_acceptance_atdd.py`), `coverage` (**93 %** global) y `flake8` (**0 errores**), la evaluación experimental sobre 168 fachadas (`docs/INFORME_EXPERIMENTAL_IA.md`) y los commits TDD (`1b4269b`→`10db2ec` y `01a973a`→`30ab603`).

### Bloque 5 — Limitaciones, brechas y cierre (1.5 min)
- Explicar con honestidad técnica las limitaciones de ambos modelos, `download_model.py` al 0 % en coverage, la diferencia entre éxito funcional (`168/168`) y métricas de calidad semántica (IoU/SSIM no medidas por el equipo) y la ausencia de pruebas E2E en navegador real.

---

## 3. Distribución del tiempo por bloques

| Bloque | Tema principal | Duración estimada | Responsable sugerido |
|---|---|---:|---|
| **1** | Problemática, arquitectura híbrida y UI | 3.0 min | Saul Adain Huillca Rodriguez (Frontend) |
| **2** | Docker, Compose, healthcheck y CI/CD | 3.0 min | Diego Isaías Gutiérrez Ruiz (DevOps / CI-CD) |
| **3** | Demo en vivo: validaciones, Planos y Anime | 4.5 min | Oscar Josué Pastor Quispe (Fullstack) + Humberto Zamora Moscoso (Backend) |
| **4** | Pruebas, TDD/ATDD, Coverage (93 %), Flake8 y lote 168 fachadas | 3.0 min | Flor Camila Huallpa Cobos (QA / Testing) |
| **5** | Limitaciones reales, brechas y preguntas | 1.5 min | Todo el equipo (según especialidad) |
| **Total** | | **15.0 min** | |

---

## 4. Participación de los cinco integrantes

> **Criterio de atribución:** La asignación de exposición respeta los roles declarados del equipo; en cuanto a contribuciones registradas en el historial Git (`git shortlog`), se observan commits directos de Saul Adain Huillca Rodriguez (`25`), Oscar Pastor / `osc` (`15`), Diego Isaias / Diego (`7`) y Florbyte (`3`). No se atribuyen commits individuales a Humberto Zamora Moscoso porque no figura autoría con su nombre en el log de Git observado, por lo que su participación en la sustentación se enfoca en explicar la arquitectura de servicios y endpoints backend.

- **Saul Adain Huillca Rodriguez (Frontend):** explica `templates/index.html`, `static/js/app.js`, comparador Antes/Después, Zoom/Pan, los ciclos TDD de validación de tamaño y el endurecimiento de CI/Docker.
- **Oscar Josué Pastor Quispe (Fullstack):** explica la integración del modo Anime (`huggingface_client.py`, `anime/service.py`), la separación de `.venv_anime`/`worker.py`, los ciclos TDD de `validar_tolerancia_rdp` y el versionado de `SegFormer-B0`.
- **Diego Isaías Gutiérrez Ruiz (DevOps / CI-CD):** explica ramas `dev` y `master`, `.github/workflows/ci.yml`, Docker Compose, volumen persistente `outputs/` y política de secretos (`.env`, `.gitignore`).
- **Flor Camila Huallpa Cobos (QA / Testing):** presenta los 9 módulos de pruebas (86 tests descubiertos, mocks vs integración real `RUN_HF_INTEGRATION`, suite ATDD), el reporte de `coverage` (93 %), `flake8` (0 errores) y la evaluación sobre 168 fachadas (`docs/INFORME_EXPERIMENTAL_IA.md`).
- **Humberto Zamora Moscoso (Backend):** explica `src/app.py`, `src/validadores.py`, contrato de `/api/process` y `/api/download/{filename}`, códigos HTTP (`400`, `404`, `502`, `503`, `504`) y flujo de `planos/service.py`.

---

## 5. Demostración en vivo de Planos y Anime

### 5.1 Flujo Modo Planos (inferencia local)
1. Abrir `http://localhost:8000/`.
2. Seleccionar modo **Planos**.
3. Cargar `tests/fachada_prueba.jpg`.
4. Mantener parámetros por defecto (`line_weight=1.5`, `rdp_tolerance=1.2`, `isolate_bg=true`) y pulsar **Generar boceto técnico**.
5. Mostrar la salida visual en **Comparar**, activar **Grilla** e **Invertir**, y descargar `.DXF`, `.SVG` y `.PNG`.
6. Verificar que los archivos aparecen en `./outputs/`.

### 5.2 Flujo Modo Anime (inferencia remota)
1. Cambiar al modo **Anime** en la interfaz.
2. Seleccionar perfil (`General` o `Retrato`) y verificar en el modal técnico que apunta a `per58t/proteo-anime-api` con endpoint `/generar_anime` y modo de autenticación `Pública` (o `Token HF` si se configuró `HF_TOKEN`).
3. Cargar una fotografía de prueba y pulsar **Generar ilustración anime** (si la red o cola ZeroGPU está lenta, reducir `steps` a `15`–`20` en opciones avanzadas).
4. Mostrar que `.DXF` y `.SVG` quedan deshabilitados en modo Anime y descargar el `.PNG` generado.

---

## 6. Demostración Docker

Comandos reproducibles desde `D:\Proyectos\Proteo-AI`:

```powershell
# Preparar variables de entorno si aún no existe .env
if (-not (Test-Path .env)) { Copy-Item .env.example .env }

# Construir y levantar en segundo plano
docker compose up --build -d

# Verificar estado (debe mostrar Up y healthy)
docker compose ps

# Consultar endpoint de salud y metadatos
curl.exe -s http://localhost:8000/health
```

**Puntos técnicos a señalar durante la ejecución:**
- `Dockerfile` usa `python:3.11-slim` + PyTorch CPU (evita ~2 GB de CUDA).
- Crea `/opt/anime-venv` con `requirements-anime.txt` y asigna `ANIME_PYTHON=/opt/anime-venv/bin/python`.
- Precarga `model.safetensors` (~14.2 MB) durante `docker build` (`ARG PRELOAD_MODEL=true`).
- Corre con usuario sin privilegios `appuser` y persiste resultados en `./outputs:/app/outputs`.

---

## 7. Explicación de Coverage y Flake8

Ejecutar en vivo en el entorno principal `.venv`:

```powershell
.venv\Scripts\python.exe -m flake8 src/ tests/ --max-line-length=120
.venv\Scripts\python.exe -m coverage run -m unittest discover -s tests -v
.venv\Scripts\python.exe -m coverage report --fail-under=60
```

**Lectura honesta del resultado verificado el 03/12/2026:**
- **Tests:** 86 pruebas descubiertas → **85 aprobadas y 1 omitida** (`test_generar_anime_en_space_real`, protegida por `RUN_HF_INTEGRATION=1` para no consumir cuota ZeroGPU en CI).
- **Flake8:** salida vacía (**0 infracciones** sobre `src/` y `tests/`).
- **Coverage global:** **93 %** (658 de 711 instrucciones cubiertas), superando ampliamente el mínimo del 60 %:
  - `prompt_manager.py`: 100 % | `anime/service.py`: 100 % | `validadores.py`: 99 % | `huggingface_client.py`: 96 % | `app.py`: 95 % | `preprocessor.py`: 95 % | `planos/service.py`: 95 % | `anime/config.py`: 94 % | `worker.py`: 92 %.
  - `download_model.py`: **0 %** (script CLI de descarga que no se ejecuta dentro de `unittest`).

---

## 8. Explicación de arquitectura y separación de entornos

- **Problema resuelto:** la pila de SegFormer (`transformers`, `huggingface-hub<1.0.0`, `torch`) presentaba incompatibilidades de dependencias con `gradio_client==2.7.2` en un único entorno.
- **Solución implementada:**
  - `.venv` (o entorno base del contenedor) ejecuta FastAPI + Planos (`requirements.txt`).
  - `.venv_anime` (o `/opt/anime-venv` en Docker) ejecuta únicamente [`src/proteo/anime/worker.py`](../src/proteo/anime/worker.py) (`requirements-anime.txt`).
  - [`src/app.py`](../src/app.py) invoca ese intérprete vía `subprocess.run` dentro de `asyncio.to_thread` pasando JSON por `stdin` y recibiendo la respuesta JSON por `stdout`.

---

## 9. Justificación de decisiones tecnológicas frente a alternativas

| Decisión | Alternativa descartada | Justificación técnica |
|---|---|---|
| **FastAPI + HTML/Tailwind/JS** | UI monolítica con Gradio | Gradio no ofrece de forma nativa una estación CAD con comparador tipo cortina, Zoom/Pan, grilla arquitectónica y centro de descarga triple sincronizado. |
| **SegFormer-B0 local (`Marco333/segformer-b0-facade-cmp`)** | Canny puro / modelos pesados | Canny puro genera ruido en cielo, ladrillos y sombras; SegFormer-B0 pesa ~14.2 MB y corre en CPU en segundos sin GPU local. |
| **Anime remoto en HF ZeroGPU** | SDXL + ControlNet local | Animagine XL 3.1 + ControlNet + MiDaS requieren varios GB de VRAM y pesos; delegarlo a `per58t/proteo-anime-api` mantiene ligero el contenedor Docker. |
| **PyTorch CPU en Docker** | PyTorch CUDA | Reduce drásticamente el tamaño de la imagen y permite desplegar en cualquier laptop del equipo o del docente. |
| **Dos entornos virtuales separados** | Un solo `requirements.txt` | Aísla `gradio_client==2.7.2` de `transformers`/`huggingface-hub<1.0.0`, evitando conflictos de resolución de paquetes. |

---

## 10. Mejoras realizadas a partir de observaciones docentes

> **Verificación documental:** En el repositorio no existe ningún acta escrita o registro explícito de observaciones emitidas por el docente. Por rigor, no se atribuyen cambios a comentarios docentes no documentados; únicamente se listan las mejoras técnicas comprobadas en el historial Git durante la evolución del proyecto:

1. **Eliminación de números mágicos en el controlador** (`420f38e`): extracción de constantes nombradas y posterior separación en servicios de dominio (`4942928`).
2. **Sustitución de Canny puro por segmentación semántica híbrida** (`98b7b10`, `b85029d`): incorporación de `SegFormer-B0` y script reproducible `download_model.py` con verificación de pesos en `/health`.
3. **Endurecimiento del pipeline CI** (`b612466`): reversión de flags permisivos previos (`e188729`, `b4ad3e8`) para exigir PyTorch CPU, descarga de SegFormer, `flake8` sin errores, `coverage >= 60%` y validación de `docker compose`.
4. **Portabilidad y robustez del modo Anime** (`f484f31`, `c257bc7`): separación de `.venv_anime`, manejo portable de rutas y validación binaria de PNG recibido.

---

## 11. Preguntas probables del docente y respuestas técnicas

1. **¿Ustedes entrenaron el modelo SegFormer o Animagine XL?**
   - No. Ambos son modelos preentrenados integrados por el equipo: `Marco333/segformer-b0-facade-cmp` (afinado sobre CMP Facade por Marco Corbetta) para Planos y `per58t/proteo-anime-api` (Animagine XL 3.1 + ControlNet Depth + MiDaS) en Hugging Face ZeroGPU para Anime.
2. **¿Por qué `download_model.py` aparece con 0 % de cobertura?**
   - Porque es un script CLI de descarga de red desde Hugging Face Hub y la suite unitaria evita descargas externas reales; en cambio, `worker.py` (`92 %`) y `src/app.py` (`95 %`) sí quedaron cubiertos mediante la suite ATDD (`tests/test_acceptance_atdd.py`). Queda pendiente cubrir `download_model.py` con mocks de `hf_hub_download`.
3. **¿Tienen pruebas de aceptación ATDD?**
   - Sí, implementadas el 03/12/2026 en `tests/test_acceptance_atdd.py` (7 escenarios `Dado/Cuando/Entonces` para Planos y Anime, documentados en `docs/ATDD_ESCENARIOS_Y_CRITERIOS.md`). Se aclara con honestidad que son posteriores al desarrollo inicial y que faltan pruebas E2E ejecutadas sobre navegador real (Playwright/Selenium).
4. **¿Qué experimentos cuantitativos de IA ejecutaron?**
   - Ejecutamos una evaluación por lotes sobre **168 fotografías de fachadas** (`tests/experimentos/fachadas/`, `herramientas/evaluar_fachadas.py`) obteniendo `168/168` éxitos funcionales, `504` archivos `.PNG`/`.DXF`/`.SVG` válidos, mediana `0.088 s` en régimen caliente (`5.3 s` en la primera imagen por carga del modelo) y `3,978` polilíneas (`23.68`/imagen). Aclaramos que eso mide estabilidad, latencia y validez de formatos; las cifras de `mIoU = 0.4856` corresponden al autor original de `SegFormer-B0`, no a una medición propia sobre *ground truth*.
5. **¿Qué pasa si `per58t/proteo-anime-api` cae o agota cuota ZeroGPU?**
   - El modo **Planos** sigue funcionando al 100 % porque `SegFormer-B0` corre localmente. Para **Anime**, `HuggingFaceAnimeClient` captura timeouts y fallos de red retornando HTTP `502`/`503`/`504` con mensajes seguros y sin exponer `HF_TOKEN`.
6. **¿Cuál es el riesgo de tener un Space público sin token obligatorio?**
   - Terceros podrían invocar directamente el Space y consumir la cuota gratuita de ZeroGPU. Como mitigación para producción abierta, se recomienda restringir acceso con `HF_TOKEN` o proteger el Space con autenticación.

---

## 12. Riesgos de la demostración y plan alternativo

| Riesgo durante la sustentación | Plan de contingencia |
|---|---|
| **Sin internet o cola ZeroGPU lenta en el aula** | Demostrar primero **Modo Planos** (100 % offline dentro de Docker), mostrar la configuración y logs de `/health`, y ejecutar pruebas unitarias con mocks (78 tests). Si Anime demora, bajar `steps` a `10`–`15`. |
| **Fallo de Docker Desktop en vivo** | Levantar la imagen previamente antes de iniciar la exposición (`docker compose up -d`). Si Docker falla por recursos del equipo, contar con `.venv` + `.venv_anime` listos para ejecutar `uvicorn src.app:app --port 8000`. |
| **Fallo al descargar pesos durante `docker build`** | Usar la imagen ya construida antes de clase o aprovechar los pesos presentes en `src/proteo/planos/checkpoints/segformer-b0-facade-cmp/model.safetensors`. |

---

## 13. Lista de comprobación previa a la exposición

- [ ] Iniciar Docker Desktop y construir con anticipación: `docker compose up --build -d`.
- [ ] Confirmar estado `healthy` en `docker compose ps` y respuesta JSON de `http://localhost:8000/health`.
- [ ] Verificar que existe `.env` local (sin subirlo a Git) con `HF_SPACE_ID=per58t/proteo-anime-api` y `HF_API_NAME=/generar_anime`.
- [ ] Probar en vivo `tests/fachada_prueba.jpg` en modo **Planos** y validar descarga de `.DXF`, `.SVG` y `.PNG` en `./outputs/`.
- [ ] Probar una imagen ligera en modo **Anime** si la red del aula es estable.
- [ ] Tener abierta una terminal lista con `.venv\Scripts\python.exe -m flake8 src/ tests/ --max-line-length=120` y `coverage report`.
- [ ] Verificar `git status` limpio y repositorio GitHub visible en el navegador (`dev` y `master` en `c257bc7`).
