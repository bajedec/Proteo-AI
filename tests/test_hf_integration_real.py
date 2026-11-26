"""Prueba de integracion REAL contra el Space de Hugging Face (consume ZeroGPU).

Solo se ejecuta de forma explicita:

    RUN_HF_INTEGRATION=1 python -m unittest tests.test_hf_integration_real -v

No forma parte de la suite automatica ni del pipeline de CI. Cada ejecucion
consume cuota real de GPU en ``per58t/proteo-anime-api``.
"""

import io
import os
import tempfile
import unittest

from PIL import Image

from src.proteo.anime.config import AnimeGenerationConfig, load_hf_space_config
from src.proteo.anime.service import AnimeService


RUN_REAL = os.getenv("RUN_HF_INTEGRATION") == "1"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@unittest.skipUnless(
    RUN_REAL,
    "Prueba real desactivada: exporte RUN_HF_INTEGRATION=1 (consume cuota ZeroGPU).",
)
class TestIntegracionRealHuggingFace(unittest.TestCase):
    """Llama una sola vez al endpoint real /generar_anime y valida el PNG."""

    def test_generar_anime_en_space_real(self):
        configuracion = load_hf_space_config()
        print(
            f"\nSpace real: {configuracion.space_id} "
            f"(endpoint {configuracion.api_name}, timeout {configuracion.timeout_seconds}s)"
        )

        buffer = io.BytesIO()
        Image.new("RGB", (512, 512), color=(30, 60, 90)).save(buffer, format="PNG")

        servicio = AnimeService(
            default_config=AnimeGenerationConfig(
                steps=10,  # minimo permitido por el Space para acortar el uso de GPU
                guidance_scale=7.0,
                strength=0.75,
                controlnet_scale=0.65,
            )
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            resultado = servicio.procesar_anime(
                contenido=buffer.getvalue(),
                outputs_dir=tmpdir,
                job_id="integracion",
                profile="general",
                seed=42,
            )
            ruta_png = os.path.join(tmpdir, resultado["png_filename"])

            self.assertTrue(os.path.isfile(ruta_png))
            self.assertGreater(os.path.getsize(ruta_png), len(PNG_SIGNATURE))
            with open(ruta_png, "rb") as archivo:
                self.assertEqual(archivo.read(len(PNG_SIGNATURE)), PNG_SIGNATURE)
            with Image.open(ruta_png) as imagen:
                self.assertEqual(imagen.format, "PNG")
                print(
                    f"PNG real recibido: {imagen.size[0]}x{imagen.size[1]} "
                    f"({os.path.getsize(ruta_png)} bytes, {resultado['latency']}s)"
                )


if __name__ == "__main__":
    unittest.main()
