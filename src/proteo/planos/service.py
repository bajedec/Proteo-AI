"""Servicio de procesamiento de planos arquitectonicos 2D mediante OpenCV y ezdxf."""

import os
import time


# Procesamiento de imagen (OpenCV)
MAX_DIMENSION = 768
SCALE_LIMIT = 1.0
BILATERAL_DIAMETER = 9
BILATERAL_SIGMA = 75
CANNY_LOW_THRESHOLD = 50
CANNY_HIGH_THRESHOLD = 150
MIN_CONTOUR_LENGTH = 5.0
MIN_POLYLINE_POINTS = 2
LATENCY_DECIMALS = 2

# Exportacion CAD (DXF)
DXF_VERSION = "R2010"
DXF_UNITS_MM = 4
DXF_LAYER_NAME = "PROTEO_TRAZOS"
DXF_LAYER_COLOR = 7

# Exportacion SVG
SVG_BACKGROUND_COLOR = "#061126"
SVG_STROKE_COLOR = "#38bdf8"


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
    """Convierte a grises, suaviza opcionalmente y detecta bordes con Canny."""
    import cv2

    grises = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
    base = (
        cv2.bilateralFilter(grises, BILATERAL_DIAMETER, BILATERAL_SIGMA, BILATERAL_SIGMA)
        if isolate_bg
        else grises
    )
    return cv2.Canny(base, CANNY_LOW_THRESHOLD, CANNY_HIGH_THRESHOLD)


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
    """Escribe el archivo SVG con los poligonos vectorizados."""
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
    """Ejecuta el pipeline completo de boceto tecnico 2D y exportacion DXF/SVG."""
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
    edges = extraer_bordes(img_resized, isolate_bg=isolate_bg)

    cv2.imwrite(png_path, cv2.bitwise_not(edges))
    polylines_count, svg_polygons = generar_dxf(edges, new_h, rdp_tolerance, dxf_path)
    generar_svg(svg_polygons, new_w, new_h, line_weight, svg_path)

    t_latency = round(time.perf_counter() - t_start, LATENCY_DECIMALS)

    return {
        "latency": t_latency,
        "polylines": polylines_count,
        "png_filename": png_filename,
        "dxf_filename": dxf_filename,
        "svg_filename": svg_filename,
    }
