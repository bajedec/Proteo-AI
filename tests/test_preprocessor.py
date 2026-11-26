"""Pruebas unitarias para el preprocesador de imagenes."""

import io
import unittest

from PIL import Image

from src.proteo.image.preprocessor import (
    calcular_dimensiones_proporcionales,
    prepare_image_for_remote,
)


class TestImagePreprocessor(unittest.TestCase):
    """Verifica EXIF, conversion RGB y preservacion de relacion de aspecto."""

    def test_rgba_y_escala_proporcional(self):
        buffer = io.BytesIO()
        img = Image.new("RGBA", (1664, 1000), color=(255, 0, 0, 128))
        img.save(buffer, format="PNG")

        salida, width, height = prepare_image_for_remote(
            buffer.getvalue(), max_width=832, max_height=1152
        )
        self.assertEqual((width, height), (832, 500))
        with Image.open(io.BytesIO(salida)) as res:
            self.assertEqual(res.mode, "RGB")
            self.assertEqual(res.size, (832, 500))

    def test_correccion_orientacion_exif(self):
        buffer = io.BytesIO()
        img = Image.new("RGB", (200, 100), color="blue")
        exif = img.getexif()
        exif[274] = 6  # Orientacion rotada 90 grados
        img.save(buffer, format="JPEG", exif=exif)

        salida, width, height = prepare_image_for_remote(buffer.getvalue())
        self.assertEqual((width, height), (100, 200))
        with Image.open(io.BytesIO(salida)) as res:
            self.assertEqual(res.size, (100, 200))

    def test_imagen_vacia_o_corrupta_falla(self):
        with self.assertRaises(ValueError):
            prepare_image_for_remote(b"")
        with self.assertRaises(ValueError):
            prepare_image_for_remote(b"not-an-image")

    def test_dimensiones_invalidas(self):
        with self.assertRaises(ValueError):
            calcular_dimensiones_proporcionales(0, 100, 832, 1152)
        with self.assertRaises(ValueError):
            calcular_dimensiones_proporcionales(100, 100, 0, 1152)


if __name__ == "__main__":
    unittest.main()
