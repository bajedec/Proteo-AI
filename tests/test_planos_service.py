"""Pruebas unitarias para el servicio de Planos arquitectonicos 2D."""

import io
import os
import tempfile
import unittest

import ezdxf
from PIL import Image, ImageDraw

from src.proteo.planos.service import get_planos_model_info, procesar_plano


class TestPlanosService(unittest.TestCase):
    """Verifica generacion de PNG, DXF y SVG sin depender de FastAPI."""

    def _imagen_con_rectangulo_bytes(self):
        img = Image.new("RGB", (240, 180), color="white")
        draw = ImageDraw.Draw(img)
        draw.rectangle([30, 30, 200, 140], outline="black", width=4)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    def test_procesar_plano_genera_archivos_validos(self):
        contenido = self._imagen_con_rectangulo_bytes()
        with tempfile.TemporaryDirectory() as tmpdir:
            res = procesar_plano(
                contenido=contenido,
                extension=".png",
                outputs_dir=tmpdir,
                job_id="abc12345",
                line_weight=2.0,
                rdp_tolerance=1.2,
                isolate_bg=True,
            )
            self.assertGreater(res["polylines"], 0)
            png_path = os.path.join(tmpdir, res["png_filename"])
            dxf_path = os.path.join(tmpdir, res["dxf_filename"])
            svg_path = os.path.join(tmpdir, res["svg_filename"])

            self.assertTrue(os.path.isfile(png_path))
            self.assertTrue(os.path.isfile(dxf_path))
            self.assertTrue(os.path.isfile(svg_path))

            doc = ezdxf.readfile(dxf_path)
            self.assertEqual(doc.dxfversion, "AC1024")
            with open(svg_path, "r", encoding="utf-8") as f:
                self.assertIn("<svg", f.read())

    def test_get_planos_model_info_devuelve_metadatos(self):
        info = get_planos_model_info()
        self.assertEqual(info["repo_id"], "Marco333/segformer-b0-facade-cmp")
        self.assertEqual(info["task"], "semantic-segmentation")
        self.assertTrue(info["weights_present"])

    def test_procesar_plano_bytes_invalidos_falla(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(ValueError):
                procesar_plano(
                    contenido=b"basura-no-imagen",
                    extension=".png",
                    outputs_dir=tmpdir,
                    job_id="bad00001",
                )


if __name__ == "__main__":
    unittest.main()
