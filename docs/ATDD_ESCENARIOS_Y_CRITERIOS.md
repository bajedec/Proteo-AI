# Escenarios y Criterios de Aceptación (ATDD) — Proteo AI

**Proyecto:** Proteo AI (`v1.1.0`) — **Equipo:** Baje de C++
**Fecha de creación:** 03/12/2026
**Suite automatizada asociada:** [tests/test_acceptance_atdd.py](../tests/test_acceptance_atdd.py)

> **Trazabilidad metodológica:** Antes del **03/12/2026**, el repositorio contaba con pruebas unitarias, pruebas de integración de endpoints (`tests/test_frontend.py`) y ciclos TDD documentados para validadores, pero **no existían pruebas ni documentación formal de ATDD**. Los escenarios aquí definidos se diseñaron y automatizaron sobre el sistema real sin inventar antecedentes históricos previos.

---

## 1. Flujo 1 — Planos Arquitectónicos 2D (SegFormer-B0 + OpenCV + DXF/SVG)

### CA-PLANOS-01: Procesamiento completo de fachada real y exportación triple
- **Historia:** Como usuario del modo *Planos*, quiero subir una fotografía de fachada y obtener su boceto `.PNG`, su plano `.DXF` y su vector `.SVG` listos para descargar, para continuar el trazado en software CAD/3D.
- **Dado:** Una fotografía real de fachada ([tests/fachada_prueba.jpg](../tests/fachada_prueba.jpg)) y el servidor FastAPI con el modelo local `SegFormer-B0` disponible.
- **Cuando:** Se envía `POST /api/process` con `mode=planos`, `preset=blueprint`, `line_weight=2.0`, `rdp_tolerance=1.2`, `isolate_bg=true` y posteriormente se consultan `png_url`, `dxf_url` y `svg_url` mediante `GET /api/download/{filename}`.
- **Entonces:**
  1. `POST /api/process` responde `200 OK` con `success=true`, `mode="planos"`, `polylines > 0` y `latency >= 0`.
  2. `GET` sobre `png_url` responde `200 OK` (`Content-Type: image/png`) con firma binaria PNG válida y dimensiones positivas legibles por Pillow.
  3. `GET` sobre `dxf_url` responde `200 OK` (`Content-Type: application/dxf`), el archivo es legible por `ezdxf.readfile`, usa formato `AC1024` (`R2010`), define la capa `PROTEO_TRAZOS` y contiene al menos una entidad `LWPOLYLINE`.
  4. `GET` sobre `svg_url` responde `200 OK` (`Content-Type: image/svg+xml`) e incluye `<svg`, `stroke-width="2.0"` y `<polygon`.
- **Automatización:** `TestAceptacionProteoAI.test_ca01_planos_fachada_real_genera_png_dxf_svg`.

### CA-PLANOS-02: Configuración de preprocesamiento y simplificación geométrica
- **Historia:** Como usuario técnico, quiero desactivar el filtrado bilateral de fondo (`isolate_bg=false`) y ajustar la tolerancia RDP (`rdp_tolerance=2.5`) según la complejidad de la fachada.
- **Dado:** Una fotografía de fachada válida y `mode=planos`.
- **Cuando:** Se envía `POST /api/process` con `preset=minimal`, `isolate_bg=false`, `line_weight=1.0`, `rdp_tolerance=2.5`.
- **Entonces:** El backend responde `200 OK`, conserva `preset="minimal"` y entrega `.DXF` y `.SVG` descargables (`200 OK`).
- **Automatización:** `TestAceptacionProteoAI.test_ca02_planos_sin_aislamiento_y_rdp_personalizado`.

### CA-PLANOS-03: Rechazo controlado de imágenes corruptas y parámetros fuera de rango
- **Historia:** Como usuario o sistema consumidor, quiero recibir errores claros HTTP `400` cuando envío archivos corruptos o parámetros CAD inválidos, evitando fallos internos del servidor.
- **Dado:** Un archivo `.jpg` con contenido binario corrupto o parámetros fuera de rango (`rdp_tolerance=50.0` o `line_weight=0.05`).
- **Cuando:** Se envía `POST /api/process` con `mode=planos`.
- **Entonces:** El servidor responde `400 Bad Request` con mensaje descriptivo en `detail`.
- **Automatización:** `TestAceptacionProteoAI.test_ca03_planos_rechaza_imagen_corrupta_y_parametros_fuera_de_rango`.

---

## 2. Flujo 2 — Transformación Fotográfica a Ilustración Anime (ZeroGPU vía Worker)

### CA-ANIME-01: Flujo extremo a extremo desde HTTP hasta descarga PNG (con Space mockeado)
- **Historia:** Como usuario del modo *Anime*, quiero subir una fotografía (incluso con rotación EXIF de cámara), elegir un perfil y parámetros de generación, enviarla al flujo remoto de Hugging Face y descargar el `.PNG` resultante sin generar `.DXF`/`.SVG`.
- **Dado:** Una fotografía `.jpg` con orientación EXIF `6` (`200×100`), las plantillas locales en `prompts/anime/` y el cliente externo `gradio_client.Client` mockeado sobre el contrato real de `per58t/proteo-anime-api` (`/generar_anime`).
- **Cuando:** Se envía `POST /api/process` con `mode=anime`, `anime_profile=portrait`, `seed=77`, `steps=20`, `guidance_scale=8.0`, `strength=0.6`, `controlnet_scale=0.8`, pasando por `ejecutar_worker_anime` y `src.proteo.anime.worker.main`, y se solicita `GET /api/download/{png}`.
- **Entonces:**
  1. La imagen enviada al cliente HF ya fue corregida por EXIF (`100×200`) y convertida a `RGB`.
  2. Se invoca `per58t/proteo-anime-api` en `/generar_anime` con el prompt de perfil `portrait`, prompt negativo y parámetros exactos.
  3. `POST /api/process` responde `200 OK` con `mode="anime"`, `profile="portrait"`, `seed=77`, `dxf_url=null`, `svg_url=null` y `png_url` válido.
  4. `GET` sobre `png_url` devuelve `200 OK` (`image/png`) con una imagen PNG íntegra legible por Pillow.
- **Automatización:** `TestAceptacionProteoAI.test_ca04_anime_flujo_extremo_a_extremo_con_gradio_mockeado`.

### CA-ANIME-02: Validación previa de perfil e hiperparámetros Anime
- **Historia:** Como usuario del modo *Anime*, quiero que el backend rechace perfiles desconocidos o hiperparámetros fuera de rango antes de realizar llamadas al Space remoto en Hugging Face.
- **Dado:** Una imagen PNG válida y valores inválidos (`anime_profile="mecha"`, `seed=-5`, `steps=99`, `strength=2.0`, `guidance_scale=30.0`, `controlnet_scale=3.0`).
- **Cuando:** Se envía `POST /api/process` con `mode=anime`.
- **Entonces:** El backend responde `400 Bad Request` (`anime_profile` y `seed` son rechazados antes de lanzar el worker; los hiperparámetros son rechazados en el servicio sin invocar `gradio_client.Client`).
- **Automatización:** `TestAceptacionProteoAI.test_ca05_anime_rechaza_parametros_fuera_de_rango`.

### CA-ANIME-03: Resiliencia y seguridad ante fallos operacionales del entorno o Space remoto
- **Historia:** Como operador del sistema, quiero que los fallos del entorno aislado o del Space remoto devuelvan códigos HTTP apropiados sin filtrar `HF_TOKEN` ni bloquear el servidor.
- **Dado:** Condiciones controladas de fallo (`ANIME_PYTHON` ausente, excepción remota conteniendo `HF_TOKEN`, `TimeoutExpired` del subproceso o salida no-JSON del worker).
- **Cuando:** Se ejecuta `POST /api/process` con `mode=anime`.
- **Entonces:** El backend retorna `503` (entorno no disponible), `502` (error remoto sin exponer `HF_TOKEN`), `504` (timeout) o `500` (salida inválida), respectivamente.
- **Automatización:** `TestAceptacionProteoAI.test_ca06_anime_gestiona_fallos_operacionales_sin_filtrar_secretos`.

---

## 3. Criterio transversal de disponibilidad y contrato de servicio

### CA-GENERAL-01: Disponibilidad de interfaz web y estado del sistema sin fuga de secretos
- **Dado:** La aplicación FastAPI inicializada y un `HF_TOKEN` definido en el entorno.
- **Cuando:** Se consultan `GET /` y `GET /health`.
- **Entonces:** Ambos responden `200 OK`; `/health` reporta `engines=["planos", "anime"]`, `planos_model.weights_present=true`, `anime_space_id="per58t/proteo-anime-api"`, `anime_api_name="/generar_anime"` y `anime_auth_mode="hf_token"`, sin exponer el valor del token en ninguna de las respuestas.
- **Automatización:** `TestAceptacionProteoAI.test_ca07_salud_y_ui_exponen_ambos_motores_sin_secretos`.
