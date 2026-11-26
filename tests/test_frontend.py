
"""
Pruebas Unitarias para el Módulo Frontend (FastAPI & Google Stitch UI)
Semana 11 - Construcción de Software (Universidad Continental)
Desarrollador Frontend: Saul Adain Huillca Rodriguez
"""

import io
import os
import unittest

from fastapi.testclient import TestClient
from PIL import Image

from src.app import OUTPUTS_DIR, app
from src.proteo.clients.huggingface_client import (
    HuggingFaceConfigError,
    HuggingFaceConnectionError,
)


class TestFrontendApp(unittest.TestCase):
    """Suite de pruebas unitarias para el controlador y endpoints del Frontend."""

    @classmethod
    def setUpClass(cls):
        """Inicializa el cliente de pruebas."""
        cls.client = TestClient(app)

    def _crear_imagen_dummy(self, width=100, height=100, color="red"):
        """Genera una imagen PNG en memoria para las pruebas."""
        buffer = io.BytesIO()
        imagen = Image.new("RGB", (width, height), color=color)
        imagen.save(buffer, format="PNG")
        buffer.seek(0)
        return buffer

    def test_home_page_renders_successfully(self):
        """Verifica que la página principal cargue con la identidad del equipo."""
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("PROTEO", response.text)
        self.assertIn("Baje de C++", response.text)
        self.assertIn("Planos", response.text)
        self.assertIn("Anime", response.text)

    def test_redesign_ui_comparator_and_zoom_controls(self):
        """Verifica que el rediseño incluya comparador, controles y etapas del flujo."""
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        expected_ids = [
            "compareModeView",
            "compareDivider",
            "compareBeforeImg",
            "compareAfterImg",
            "zoomInBtn",
            "zoomOutBtn",
            "zoomFitBtn",
            "toggleGridBtn",
            "toggleInvertBtn",
            "togglePanBtn",
            "loadSampleBtn",
            "toastContainer",
            "engineModeBadge",
            "planosControlsGroup",
            "animeControlsGroup",
            "animeSeedInput",
            "animeStepsInput",
            "animeGuidanceInput",
            "animeStrengthInput",
            "animeControlnetInput",
            "animeAdvanced",
            "techInfo",
            "aboutDialog",
            "downloadDxf",
            "downloadSvg",
            "downloadPng",
        ]
        for element_id in expected_ids:
            self.assertIn(f'id="{element_id}"', response.text)

    def test_health_check_endpoint(self):
        """Verifica el estado del servicio y la información del módulo."""
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["module"], "Frontend")
        self.assertEqual(data["version"], app.version)
        self.assertEqual(
            data["developer"],
            "Saul Adain Huillca Rodriguez"
        )
        self.assertIn("anime_remote_configured", data)
        self.assertIn("anime_space_id", data)
        self.assertIn("anime_api_name", data)
        self.assertIn(data["anime_auth_mode"], ("public", "hf_token"))

    def test_process_invalid_file_extension(self):
        """Verifica que los archivos con extensiones no permitidas sean rechazados."""
        pdf_content = b"%PDF-1.4 dummy pdf content"

        files = {
            "file": (
                "documento.pdf",
                pdf_content,
                "application/pdf"
            )
        }

        response = self.client.post("/api/process", files=files)

        self.assertEqual(response.status_code, 400)
        self.assertIn(
            "Extension de archivo no permitida",
            response.json()["detail"]
        )

    def test_process_empty_file(self):
        """Verifica que un archivo vacío sea rechazado."""
        files = {
            "file": (
                "vacio.png",
                b"",
                "image/png"
            )
        }

        response = self.client.post("/api/process", files=files)

        self.assertEqual(response.status_code, 400)
        self.assertIn(
            "vacio",
            response.json()["detail"].lower()
        )

    def test_process_valid_image(self):
        """Verifica el procesamiento correcto de una imagen válida."""
        img_bytes = self._crear_imagen_dummy(
            width=120,
            height=120,
            color="blue"
        )

        files = {
            "file": (
                "test_auto.png",
                img_bytes,
                "image/png"
            )
        }

        data = {
            "preset": "blueprint",
            "line_weight": "1.5",
            "rdp_tolerance": "1.2",
            "isolate_bg": "true"
        }

        response = self.client.post(
            "/api/process",
            files=files,
            data=data
        )

        self.assertEqual(response.status_code, 200)

        res_data = response.json()

        self.assertTrue(res_data["success"])
        self.assertIn("dxf_url", res_data)
        self.assertIn("svg_url", res_data)
        self.assertIn("png_url", res_data)

        self.assertGreaterEqual(
            res_data["latency"],
            0.0
        )

    def test_download_nonexistent_file(self):
        """Verifica que un archivo inexistente devuelva error 404."""
        response = self.client.get(
            "/api/download/archivo_fantasma_12345.dxf"
        )

        self.assertEqual(response.status_code, 404)

    def test_download_valid_generated_file(self):
        """Verifica que un archivo generado pueda descargarse correctamente."""

        # 1. Generar imagen de prueba
        img_bytes = self._crear_imagen_dummy()

        files = {
            "file": (
                "descarga_test.png",
                img_bytes,
                "image/png"
            )
        }

        # 2. Procesar imagen
        response = self.client.post(
            "/api/process",
            files=files
        )

        self.assertEqual(response.status_code, 200)

        dxf_url = response.json()["dxf_url"]

        # 3. Descargar archivo generado
        download_response = self.client.get(dxf_url)

        self.assertEqual(download_response.status_code, 200)

        self.assertGreater(
            len(download_response.content),
            0
        )

    def test_ui_includes_dual_mode_controls(self):
        """Verifica que la interfaz incluya selector de modo Planos/Anime sin perder el diseño."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        for element_id in ("engineModeBadge", "planosControlsGroup", "animeControlsGroup", "animeSeedInput"):
            self.assertIn(f'id="{element_id}"', response.text)

    def test_process_invalid_mode_returns_400(self):
        """Verifica rechazo con 400 cuando mode no es 'planos' ni 'anime'."""
        img_bytes = self._crear_imagen_dummy()
        response = self.client.post(
            "/api/process",
            files={"file": ("test.png", img_bytes, "image/png")},
            data={"mode": "invalido"},
        )
        self.assertEqual(response.status_code, 400)

    def test_process_anime_mode_success_with_mock_service(self):
        """Verifica el endpoint /api/process en modo anime sin consumir ZeroGPU real."""
        class MockAnimeService:
            def procesar_anime(
                self, contenido, outputs_dir, job_id, profile=None, seed=None, **kwargs
            ):
                os.makedirs(outputs_dir, exist_ok=True)
                filename = f"anime_{job_id}.png"
                ruta = os.path.join(outputs_dir, filename)
                img = Image.new("RGB", (64, 64), color="purple")
                img.save(ruta, format="PNG")
                return {
                    "latency": 0.42,
                    "png_filename": filename,
                    "profile": profile,
                    "seed": seed,
                    "width": 64,
                    "height": 64,
                }

        previous_service = getattr(app.state, "anime_service", None)
        app.state.anime_service = MockAnimeService()
        try:
            img_bytes = self._crear_imagen_dummy()
            response = self.client.post(
                "/api/process",
                files={"file": ("retrato.png", img_bytes, "image/png")},
                data={"mode": "anime", "anime_profile": "portrait", "seed": "123"},
            )
            self.assertEqual(response.status_code, 200)
            payload = response.json()
            self.assertTrue(payload["success"])
            self.assertEqual(payload["mode"], "anime")
            self.assertEqual(payload["profile"], "portrait")
            self.assertEqual(payload["seed"], 123)
            self.assertIsNone(payload["dxf_url"])
            self.assertIsNone(payload["svg_url"])
            self.assertTrue(payload["png_url"].startswith("/api/download/anime_"))

            dl = self.client.get(payload["png_url"])
            self.assertEqual(dl.status_code, 200)
            self.assertGreater(len(dl.content), 0)

            generated_name = os.path.basename(payload["png_url"])
            generated_path = os.path.join(OUTPUTS_DIR, generated_name)
            if os.path.exists(generated_path):
                os.remove(generated_path)
        finally:
            app.state.anime_service = previous_service

    def test_process_anime_missing_config_returns_503(self):
        """Verifica respuesta 503 si el Space remoto no esta configurado."""
        class MissingConfigService:
            def procesar_anime(self, **kwargs):
                raise HuggingFaceConfigError("HF_SPACE_ID no esta configurado en el entorno.")

        previous_service = getattr(app.state, "anime_service", None)
        app.state.anime_service = MissingConfigService()
        try:
            img_bytes = self._crear_imagen_dummy()
            response = self.client.post(
                "/api/process",
                files={"file": ("foto.png", img_bytes, "image/png")},
                data={"mode": "anime"},
            )
            self.assertEqual(response.status_code, 503)
        finally:
            app.state.anime_service = previous_service

    def test_process_anime_connection_error_returns_502(self):
        """Verifica respuesta 502 cuando falla la conexion al Space remoto."""
        class FailingConnectionService:
            def procesar_anime(self, **kwargs):
                raise HuggingFaceConnectionError("Timeout remoto")

        previous_service = getattr(app.state, "anime_service", None)
        app.state.anime_service = FailingConnectionService()
        try:
            img_bytes = self._crear_imagen_dummy()
            response = self.client.post(
                "/api/process",
                files={"file": ("foto.png", img_bytes, "image/png")},
                data={"mode": "anime"},
            )
            self.assertEqual(response.status_code, 502)
        finally:
            app.state.anime_service = previous_service


if __name__ == "__main__":
    unittest.main()
