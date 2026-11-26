
"""
PROTEO AI - Servidor de Aplicacion y Controlador Frontend
Construccion de Software - Universidad Continental
Equipo: Baje de C++
Desarrollador Frontend: Saul Adain Huillca Rodriguez
"""

import os
import asyncio
import json
import subprocess
from typing import Optional
import uuid

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from src.proteo.anime.config import load_hf_space_config
from src.proteo.anime.service import AnimeService
from src.proteo.clients.huggingface_client import (
    HuggingFaceConfigError,
    HuggingFaceConnectionError,
    HuggingFaceResponseError,
)
from src.proteo.planos.service import get_planos_model_info, procesar_plano
from src.validadores import (
    validar_archivo_imagen,
    validar_grosor_linea,
    validar_modo_procesamiento,
    validar_perfil_anime,
    validar_seed,
    validar_tolerancia_rdp,
)

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


# Rutas de directorios
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
ANIME_PYTHON = os.path.join(BASE_DIR, ".venv_anime", "Scripts", "python.exe")

# Archivos subidos y parametros por defecto
JOB_ID_LENGTH = 8
DEFAULT_MODE = "planos"
DEFAULT_LINE_WEIGHT = 1.5
DEFAULT_RDP_TOLERANCE = 1.2
DEFAULT_ANIME_PROFILE = "general"

# Descargas
DEFAULT_MEDIA_TYPE = "application/octet-stream"
MEDIA_TYPES = {
    ".dxf": "application/dxf",
    ".svg": "image/svg+xml",
    ".png": "image/png",
}

app = FastAPI(
    title="Proteo AI: Technical Sketch & CAD Studio",
    description="Frontend Web Application para generacion de bocetos 2D, exportacion CAD e ilustracion anime",
    version="1.1.0",
)

os.makedirs(OUTPUTS_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)


async def ejecutar_worker_anime(
    contents,
    job_id,
    profile,
    seed,
    steps,
    guidance_scale,
    strength,
    controlnet_scale,
):
    """Ejecuta el procesamiento Anime en un entorno Python independiente."""

    if not os.path.isfile(ANIME_PYTHON):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se encuentra el entorno independiente de Anime.",
        )

    solicitud = {
        "image_hex": contents.hex(),
        "outputs_dir": OUTPUTS_DIR,
        "job_id": job_id,
        "profile": profile,
        "seed": seed,
        "steps": steps,
        "guidance_scale": guidance_scale,
        "strength": strength,
        "controlnet_scale": controlnet_scale,
    }

    configuracion = load_hf_space_config()

    def ejecutar():
        return subprocess.run(
            [
                ANIME_PYTHON,
                "-m",
                "src.proteo.anime.worker",
            ],
            input=json.dumps(solicitud),
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=BASE_DIR,
            timeout=float(configuracion.timeout_seconds) + 30,
            check=False,
        )

    try:
        proceso = await asyncio.to_thread(ejecutar)

    except subprocess.TimeoutExpired as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="El procesamiento Anime excedió el tiempo permitido.",
        ) from exc

    except OSError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se pudo iniciar el entorno independiente de Anime.",
        ) from exc

    resultado = None

    # Busca el resultado JSON aunque existan mensajes adicionales.
    for linea in reversed(proceso.stdout.splitlines()):
        try:
            candidato = json.loads(linea)

            if isinstance(candidato, dict) and "success" in candidato:
                resultado = candidato
                break

        except json.JSONDecodeError:
            continue

    if resultado is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="El trabajador Anime no devolvió una respuesta válida.",
        )

    if not resultado.get("success"):
        tipo_error = resultado.get("error_type", "")

        codigos_error = {
            "ValueError": status.HTTP_400_BAD_REQUEST,
            "HuggingFaceConfigError": status.HTTP_503_SERVICE_UNAVAILABLE,
            "HuggingFaceConnectionError": status.HTTP_502_BAD_GATEWAY,
            "HuggingFaceResponseError": status.HTTP_502_BAD_GATEWAY,
        }

        codigo = codigos_error.get(
            tipo_error,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

        raise HTTPException(
            status_code=codigo,
            detail="No se pudo completar el procesamiento Anime.",
        )

    if proceso.returncode != 0:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="El trabajador Anime terminó inesperadamente.",
        )

    resultado_procesamiento = resultado.get("result")

    if not isinstance(resultado_procesamiento, dict):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="La respuesta del trabajador Anime está incompleta.",
        )

    return resultado_procesamiento


def obtener_media_type(nombre_archivo):
    """Devuelve el tipo MIME segun la extension del archivo."""
    extension = os.path.splitext(nombre_archivo)[1].lower()
    return MEDIA_TYPES.get(extension, DEFAULT_MEDIA_TYPE)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Renderiza la estacion de trabajo principal del Frontend."""
    return templates.TemplateResponse(
        request=request,
        name="index.html",
    )


@app.get("/health")
async def health_check():
    """Endpoint de estado del servicio."""
    hf_config = load_hf_space_config()
    planos_model = get_planos_model_info()

    return {
        "status": "ok",
        "app": "Proteo AI CAD Studio",
        "version": app.version,
        "team": "Baje de C++",
        "module": "Frontend",
        "developer": "Saul Adain Huillca Rodriguez",
        "active_theme": "Aerospace Dark CAD",
        "engines": ["planos", "anime"],
        "planos_model": planos_model,
        "anime_remote_configured": bool(hf_config.space_id),
        "anime_space_id": hf_config.space_id,
        "anime_api_name": hf_config.api_name,
        "anime_auth_mode": "hf_token" if hf_config.hf_token else "public",
    }


@app.post("/api/process")
async def process_image(
    file: UploadFile = File(...),
    mode: str = Form(DEFAULT_MODE),
    preset: str = Form("blueprint"),
    line_weight: float = Form(DEFAULT_LINE_WEIGHT),
    rdp_tolerance: float = Form(DEFAULT_RDP_TOLERANCE),
    isolate_bg: bool = Form(True),
    anime_profile: str = Form(DEFAULT_ANIME_PROFILE),
    seed: Optional[int] = Form(None),
    steps: Optional[int] = Form(None),
    guidance_scale: Optional[float] = Form(None),
    strength: Optional[float] = Form(None),
    controlnet_scale: Optional[float] = Form(None),
):
    """
    Procesa imagenes en modo Planos o Anime.
    Planos permanece como modo predeterminado.
    """

    contents = await file.read()

    try:
        validar_archivo_imagen(file.filename, contents)
        modo_activo = validar_modo_procesamiento(mode)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    job_id = uuid.uuid4().hex[:JOB_ID_LENGTH]
    ext = os.path.splitext(file.filename)[1].lower()

    # -------------------------------------------------
    # MODO PLANOS
    # -------------------------------------------------
    if modo_activo == "planos":

        try:
            grosor_valido = validar_grosor_linea(line_weight)
            tolerancia_valida = validar_tolerancia_rdp(rdp_tolerance)

            resultado = procesar_plano(
                contenido=contents,
                extension=ext,
                outputs_dir=OUTPUTS_DIR,
                job_id=job_id,
                line_weight=grosor_valido,
                rdp_tolerance=tolerancia_valida,
                isolate_bg=isolate_bg,
            )

        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        png_url = f"/api/download/{resultado['png_filename']}"

        return JSONResponse({
            "success": True,
            "mode": "planos",
            "preset": preset,
            "latency": resultado["latency"],
            "polylines": resultado["polylines"],
            "sketch_url": png_url,
            "dxf_url": f"/api/download/{resultado['dxf_filename']}",
            "svg_url": f"/api/download/{resultado['svg_filename']}",
            "png_url": png_url,
        })

    # -------------------------------------------------
    # MODO ANIME
    # -------------------------------------------------
    try:
        perfil_valido = validar_perfil_anime(anime_profile)
        seed_valido = None if seed is None else validar_seed(seed)

        servicio_inyectado = getattr(app.state, "anime_service", None)
        if servicio_inyectado is not None or not os.path.isfile(ANIME_PYTHON):
            servicio_anime = servicio_inyectado or AnimeService()
            resultado_anime = await asyncio.to_thread(
                servicio_anime.procesar_anime,
                contenido=contents,
                outputs_dir=OUTPUTS_DIR,
                job_id=job_id,
                profile=perfil_valido,
                seed=seed_valido,
                steps=steps,
                guidance_scale=guidance_scale,
                strength=strength,
                controlnet_scale=controlnet_scale,
            )
        else:
            resultado_anime = await ejecutar_worker_anime(
                contents=contents,
                job_id=job_id,
                profile=perfil_valido,
                seed=seed_valido,
                steps=steps,
                guidance_scale=guidance_scale,
                strength=strength,
                controlnet_scale=controlnet_scale,
            )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except HuggingFaceConfigError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except (HuggingFaceConnectionError, HuggingFaceResponseError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    png_url = f"/api/download/{resultado_anime['png_filename']}"

    return JSONResponse({
        "success": True,
        "mode": "anime",
        "profile": resultado_anime["profile"],
        "seed": resultado_anime["seed"],
        "latency": resultado_anime["latency"],
        "polylines": 0,
        "sketch_url": png_url,
        "dxf_url": None,
        "svg_url": None,
        "png_url": png_url,
    })


@app.get("/api/download/{filename}")
async def download_file(filename: str):
    """Permite descargar archivos generados en DXF, SVG y PNG."""

    safe_filename = os.path.basename(filename)
    file_path = os.path.join(OUTPUTS_DIR, safe_filename)

    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El archivo solicitado no existe.",
        )

    return FileResponse(
        file_path,
        media_type=obtener_media_type(safe_filename),
        filename=safe_filename,
    )
