"""Servicio híbrido de análisis de fachadas con SegFormer y vectorización CAD."""

import os
import threading
import time

# Modelo local SegFormer-B0 afinado para fachadas.
MODEL_REPO_ID = "Marco333/segformer-b0-facade-cmp"
MODEL_WEIGHTS_FILE = "model.safetensors"
MODEL_DIR = os.path.join(os.path.dirname(__file__), "checkpoints", "segformer-b0-facade-cmp")
MODEL_INPUT_SIZE = 512
MODEL_DEVICE_PREFERENCE = "cuda"

# Procesamiento de imagen.
MAX_DIMENSION = 768
SCALE_LIMIT = 1.0
BILATERAL_DIAMETER = 9
BILATERAL_SIGMA = 75
CANNY_LOW_THRESHOLD = 50
CANNY_HIGH_THRESHOLD = 150
MIN_CONTOUR_LENGTH = 5.0
MIN_POLYLINE_POINTS = 2
LATENCY_DECIMALS = 2

# Clases del modelo: fondo, muro, ventana, puerta, balcón y vegetación.
FACADE_CLASSES = (1, 2, 3, 4)

# Exportación CAD (DXF).
DXF_VERSION = "R2010"
DXF_UNITS_MM = 0
DXF_LAYER_NAME = "PROTEO_TRAZOS"
DXF_LAYER_COLOR = 7

# Exportación SVG.
SVG_BACKGROUND_COLOR = "#ffffff"
SVG_STROKE_COLOR = "#172033"

_MODEL = None
_PROCESSOR = None
_MODEL_LOCK = threading.Lock()


def get_planos_model_info():
    """Devuelve metadatos y disponibilidad de los pesos locales de SegFormer-B0."""
    weights_path = os.path.join(MODEL_DIR, MODEL_WEIGHTS_FILE)
    weights_present = os.path.isfile(weights_path) and os.path.getsize(weights_path) > 0
    return {
        "name": "SegFormer-B0 Facade CMP",
        "repo_id": MODEL_REPO_ID,
        "task": "semantic-segmentation",
        "input_size": f"{MODEL_INPUT_SIZE}x{MODEL_INPUT_SIZE}",
        "classes": ["background", "facade_wall", "window", "door", "balcony", "vegetation_occluder"],
        "weights_present": weights_present,
        "loaded": _MODEL is not None,
    }


def _cargar_modelo():
    """Carga una sola vez el modelo local y su procesador, inicialmente en CPU."""
    global _MODEL, _PROCESSOR

    if _MODEL is not None and _PROCESSOR is not None:
        return _PROCESSOR, _MODEL

    if not os.path.isdir(MODEL_DIR):
        raise RuntimeError(
            f"No se encontró el modelo SegFormer en: {MODEL_DIR}"
        )

    try:
        from transformers import SegformerForSemanticSegmentation, SegformerImageProcessor

        processor = SegformerImageProcessor.from_pretrained(
            MODEL_DIR, local_files_only=True
        )
        model = SegformerForSemanticSegmentation.from_pretrained(
            MODEL_DIR, local_files_only=True
        )
        model.eval()
        _PROCESSOR = processor
        _MODEL = model
        return _PROCESSOR, _MODEL
    except Exception as exc:
        raise RuntimeError(f"No se pudo cargar el modelo local SegFormer: {exc}") from exc


def segmentar_fachada(imagen_bgr):
    """Predice las clases de fachada y devuelve un mapa de etiquetas del tamaño original."""
    import cv2
    import numpy as np
    import torch
    import torch.nn.functional as functional
    from PIL import Image

    imagen_rgb = cv2.cvtColor(imagen_bgr, cv2.COLOR_BGR2RGB)
    imagen_pil = Image.fromarray(imagen_rgb)

    with _MODEL_LOCK:
        processor, model = _cargar_modelo()
        device = torch.device(
            MODEL_DEVICE_PREFERENCE
            if torch.cuda.is_available()
            else "cpu"
        )
        model.to(device)
        entradas = None
        logits = None
        try:
            entradas = processor(images=imagen_pil, return_tensors="pt")
            entradas = {key: value.to(device) for key, value in entradas.items()}

            with torch.inference_mode():
                logits = model(**entradas).logits
                logits = functional.interpolate(
                    logits,
                    size=(imagen_bgr.shape[0], imagen_bgr.shape[1]),
                    mode="bilinear",
                    align_corners=False,
                )
                etiquetas = logits.argmax(dim=1)[0].to("cpu").numpy().astype(np.uint8)

            return etiquetas
        finally:
            model.to("cpu")
            if device.type == "cuda":
                if entradas is not None:
                    del entradas
                if logits is not None:
                    del logits
                torch.cuda.empty_cache()


def redimensionar_imagen(imagen):
    """Reduce la imagen para que su lado mayor no supere MAX_DIMENSION."""
    import cv2

    alto, ancho = imagen.shape[0], imagen.shape[1]
    escala = MAX_DIMENSION / max(alto, ancho)
    if escala < SCALE_LIMIT:
        nuevo_ancho, nuevo_alto = int(ancho * escala), int(alto * escala)
        reducida = cv2.resize(
            imagen, (nuevo_ancho, nuevo_alto), interpolation=cv2.INTER_AREA
        )
        return reducida, nuevo_ancho, nuevo_alto
    return imagen, ancho, alto


def extraer_bordes(imagen, isolate_bg=True):
    """Detecta detalles visuales complementarios con Canny."""
    import cv2

    grises = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
    base = (
        cv2.bilateralFilter(grises, BILATERAL_DIAMETER, BILATERAL_SIGMA, BILATERAL_SIGMA)
        if isolate_bg
        else grises
    )
    return cv2.Canny(base, CANNY_LOW_THRESHOLD, CANNY_HIGH_THRESHOLD)


def combinar_bordes_semanticos(etiquetas, bordes_fotograficos):
    """Combina límites de las clases arquitectónicas con detalles de la fotografía."""
    import cv2
    import numpy as np

    mascara = np.isin(etiquetas, FACADE_CLASSES).astype(np.uint8) * 255
    bordes_semanticos = cv2.Canny(mascara, 50, 150)

    # También se trazan las transiciones entre clases (muro, ventanas, puertas y balcones).
    mapa_clases = etiquetas.copy()
    mapa_clases[~np.isin(mapa_clases, FACADE_CLASSES)] = 0
    mapa_clases = (mapa_clases * 40).astype(np.uint8)
    transiciones = cv2.Canny(mapa_clases, 30, 90)

    combinado = cv2.bitwise_or(bordes_semanticos, transiciones)
    combinado = cv2.bitwise_or(combinado, bordes_fotograficos)

    # Limpia puntos aislados sin borrar líneas finas.
    kernel = np.ones((2, 2), dtype=np.uint8)
    return cv2.morphologyEx(combinado, cv2.MORPH_CLOSE, kernel)


def generar_dxf(bordes, alto, tolerancia_rdp, ruta_dxf):
    """Vectoriza los bordes, guarda el DXF y devuelve (num_polilineas, poligonos_svg)."""
    import cv2
    import ezdxf

    doc = ezdxf.new(DXF_VERSION)
    doc.header["$INSUNITS"] = DXF_UNITS_MM
    msp = doc.modelspace()
    doc.layers.add(name=DXF_LAYER_NAME, color=DXF_LAYER_COLOR)

    contornos, _ = cv2.findContours(bordes, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    total_polilineas = 0
    poligonos_svg = []

    for contorno in contornos:
        if cv2.arcLength(contorno, True) < MIN_CONTOUR_LENGTH:
            continue
        aproximado = cv2.approxPolyDP(contorno, epsilon=tolerancia_rdp, closed=True)
        if len(aproximado) >= MIN_POLYLINE_POINTS:
            puntos_cad = [
                (float(pt[0][0]), float(alto - pt[0][1])) for pt in aproximado
            ]
            msp.add_lwpolyline(
                puntos_cad, close=True, dxfattribs={"layer": DXF_LAYER_NAME}
            )
            total_polilineas += 1
            puntos_svg = " ".join([f"{pt[0][0]},{pt[0][1]}" for pt in aproximado])
            poligonos_svg.append(f'    <polygon points="{puntos_svg}" />')

    doc.saveas(ruta_dxf)
    return total_polilineas, poligonos_svg


def generar_svg(poligonos, ancho, alto, grosor_linea, ruta_svg):
    """Escribe el archivo SVG con los polígonos vectorizados."""
    encabezado = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" height="{alto}" '
        f'viewBox="0 0 {ancho} {alto}">'
    )
    cuerpo = "\n".join(poligonos)
    contenido = f"""{encabezado}
  <rect width="100%" height="100%" fill="{SVG_BACKGROUND_COLOR}"/>
  <g stroke="{SVG_STROKE_COLOR}" stroke-width="{grosor_linea}" fill="none"
     stroke-linecap="round" stroke-linejoin="round">
{cuerpo}
  </g>
</svg>"""
    with open(ruta_svg, "w", encoding="utf-8") as f:
        f.write(contenido)


def procesar_plano(
    contenido,
    extension,
    outputs_dir,
    job_id,
    line_weight=1.5,
    rdp_tolerance=1.2,
    isolate_bg=True,
):
    """Analiza una fotografía de fachada y genera boceto PNG, DXF y SVG."""
    import cv2
    import numpy as np

    os.makedirs(outputs_dir, exist_ok=True)
    input_filename = f"input_{job_id}{extension}"
    png_filename = f"boceto_{job_id}.png"
    dxf_filename = f"plano_{job_id}.dxf"
    svg_filename = f"vector_{job_id}.svg"

    input_path = os.path.join(outputs_dir, input_filename)
    png_path = os.path.join(outputs_dir, png_filename)
    dxf_path = os.path.join(outputs_dir, dxf_filename)
    svg_path = os.path.join(outputs_dir, svg_filename)

    with open(input_path, "wb") as f:
        f.write(contenido)

    t_start = time.perf_counter()

    matriz = np.frombuffer(contenido, dtype=np.uint8)
    imagen = cv2.imdecode(matriz, cv2.IMREAD_COLOR)
    if imagen is None:
        raise ValueError("No se pudo decodificar la imagen enviada.")

    img_resized, new_w, new_h = redimensionar_imagen(imagen)

    # La segmentación semántica es obligatoria: no se sustituye silenciosamente por Canny.
    try:
        etiquetas = segmentar_fachada(img_resized)
    except Exception as exc:
        raise RuntimeError(f"Falló el análisis IA de la fachada: {exc}") from exc

    bordes_fotograficos = extraer_bordes(img_resized, isolate_bg=isolate_bg)
    edges = combinar_bordes_semanticos(etiquetas, bordes_fotograficos)

    # PNG de salida: fondo blanco y trazos oscuros.
    cv2.imwrite(png_path, cv2.bitwise_not(edges))
    polylines_count, svg_polygons = generar_dxf(
        edges, new_h, rdp_tolerance, dxf_path
    )
    generar_svg(svg_polygons, new_w, new_h, line_weight, svg_path)

    t_latency = round(time.perf_counter() - t_start, LATENCY_DECIMALS)

    return {
        "latency": t_latency,
        "polylines": polylines_count,
        "png_filename": png_filename,
        "dxf_filename": dxf_filename,
        "svg_filename": svg_filename,
    }
