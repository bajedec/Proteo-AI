"""Preprocesador de imagenes: EXIF, RGB y preservacion de relacion de aspecto."""

import io
from PIL import Image, ImageOps, UnidentifiedImageError


DEFAULT_MAX_WIDTH = 832
DEFAULT_MAX_HEIGHT = 1152


def _resample_lanczos():
    """Devuelve el filtro Lanczos compatible con la version instalada de Pillow."""
    if hasattr(Image, "Resampling"):
        return Image.Resampling.LANCZOS
    return Image.LANCZOS


def _convertir_a_rgb(imagen):
    """Convierte cualquier modo de Pillow a RGB componiendo transparencia sobre blanco."""
    if imagen.mode in ("RGBA", "LA") or (
        imagen.mode == "P" and "transparency" in imagen.info
    ):
        rgba = imagen.convert("RGBA")
        fondo = Image.new("RGB", rgba.size, (255, 255, 255))
        fondo.paste(rgba, mask=rgba.split()[3])
        return fondo
    if imagen.mode != "RGB":
        return imagen.convert("RGB")
    return imagen


def calcular_dimensiones_proporcionales(ancho, alto, max_width, max_height):
    """Calcula nuevas dimensiones manteniendo la relacion de aspecto sin ampliar."""
    if ancho <= 0 or alto <= 0:
        raise ValueError("Las dimensiones de la imagen deben ser positivas")
    if max_width <= 0 or max_height <= 0:
        raise ValueError("Las dimensiones maximas deben ser positivas")

    escala = min(max_width / ancho, max_height / alto, 1.0)
    if escala >= 1.0:
        return ancho, alto
    nuevo_ancho = max(1, int(round(ancho * escala)))
    nuevo_alto = max(1, int(round(alto * escala)))
    return nuevo_ancho, nuevo_alto


def prepare_image_for_remote(
    image_bytes,
    max_width=DEFAULT_MAX_WIDTH,
    max_height=DEFAULT_MAX_HEIGHT,
):
    """Corrige EXIF, convierte a RGB, ajusta escala proporcional y devuelve PNG en bytes."""
    if not isinstance(image_bytes, (bytes, bytearray)) or len(image_bytes) == 0:
        raise ValueError("El contenido de la imagen esta vacio")

    try:
        with Image.open(io.BytesIO(image_bytes)) as img_raw:
            img_corregida = ImageOps.exif_transpose(img_raw)
            img_rgb = _convertir_a_rgb(img_corregida)
            ancho, alto = img_rgb.size
            nuevo_ancho, nuevo_alto = calcular_dimensiones_proporcionales(
                ancho, alto, max_width, max_height
            )
            if (nuevo_ancho, nuevo_alto) != (ancho, alto):
                img_rgb = img_rgb.resize((nuevo_ancho, nuevo_alto), _resample_lanczos())

            buffer = io.BytesIO()
            img_rgb.save(buffer, format="PNG")
            return buffer.getvalue(), nuevo_ancho, nuevo_alto
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("No se pudo decodificar la imagen enviada.") from exc
