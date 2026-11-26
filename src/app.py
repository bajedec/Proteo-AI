"""
PROTEO AI - Servidor de Aplicacion y Controlador Frontend
Construccion de Software - Universidad Continental
Equipo: Baje de C++
Desarrollador Frontend: Saul Adain Huillca Rodriguez
"""

import os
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
from src.proteo.planos.service import procesar_plano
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


def get_anime_service():
    """Devuelve la instancia activa de AnimeService (permite inyeccion en pruebas)."""
    servicio = getattr(app.state, "anime_service", None)
    if servicio is None:
        servicio = AnimeService()
        app.state.anime_service = servicio
    return servicio


def obtener_media_type(nombre_archivo):
    """Devuelve el tipo MIME segun la extension del archivo."""
    extension = os.path.splitext(nombre_archivo)[1].lower()
    return MEDIA_TYPES.get(extension, DEFAULT_MEDIA_TYPE)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Renderiza la estacion de trabajo principal del Frontend."""
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/health")
async def health_check():
    """Endpoint de estado para verificacion de disponibilidad y metadatos del servicio."""
    hf_config = load_hf_space_config()
    return {
        "status": "ok",
        "app": "Proteo AI CAD Studio",
        "version": app.version,
        "team": "Baje de C++",
        "module": "Frontend",
        "developer": "Saul Adain Huillca Rodriguez",
        "active_theme": "Aerospace Dark CAD",
        "engines": ["planos", "anime"],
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
    Procesa una imagen en modo 'planos' (OpenCV/DXF/SVG) o 'anime' (Hugging Face ZeroGPU).
    Mantiene 'planos' por defecto para compatibilidad con clientes previos.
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

    try:
        perfil_valido = validar_perfil_anime(anime_profile)
        seed_valido = None if seed is None else validar_seed(seed)
        servicio_anime = get_anime_service()
        resultado_anime = servicio_anime.procesar_anime(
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
    """Permite al usuario descargar los archivos generados en formatos DXF, SVG y PNG."""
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
