"""Pruebas de Aceptacion Automatizadas (ATDD) para Proteo AI.

Validan de extremo a extremo a traves de FastAPI TestClient los dos flujos
principales del sistema:
1. Planos: carga de fachada real, inferencia local SegFormer-B0 y exportacion PNG/DXF/SVG.
2. Anime: carga de imagen, flujo HTTP -> worker -> preprocesamiento -> prompts ->
   HuggingFaceAnimeClient (con gradio_client mockeado) y descarga de PNG.
"""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

import ezdxf
from fastapi.testclient import TestClient
from PIL import Image

import src.app as app_module
from src.proteo.anime.worker import main as worker_main


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACHADA_PRUEBA = os.path.join(BASE_DIR, "tests", "fachada_prueba.jpg")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _crear_png_bytes(width=120, height=90, color="teal"):
    """Genera una imagen PNG en memoria."""
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), color=color).save(buffer, format="PNG")
    return buffer.getvalue()


def _crear_jpeg_con_exif_rotado_bytes(width=200, height=100):
    """Genera un JPEG con etiqueta EXIF Orientation=6 (rotado 90 grados)."""
    buffer = io.BytesIO()
    imagen = Image.new("RGB", (width, height), color=(40, 90, 140))
    exif = imagen.getexif()
    exif[274] = 6
    imagen.save(buffer, format="JPEG", exif=exif)
    return buffer.getvalue()


class TestAceptacionProteoAI(unittest.TestCase):
    """Suite ATDD basada en criterios Dado/Cuando/Entonces sobre la API HTTP."""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app_module.app)

    def setUp(self):
        self._archivos_a_limpiar = []
        self._prev_anime_service = getattr(app_module.app.state, "anime_service", None)
        app_module.app.state.anime_service = None

    def tearDown(self):
        app_module.app.state.anime_service = self._prev_anime_service
        for ruta in self._archivos_a_limpiar:
            if os.path.exists(ruta):
                os.remove(ruta)

    def _registrar_job_outputs(self, sketch_url, extension_entrada=None):
        """Registra para limpieza todos los artefactos creados en outputs/ para un job."""
        nombre = os.path.basename(sketch_url)
        self._archivos_a_limpiar.append(os.path.join(app_module.OUTPUTS_DIR, nombre))
        if "_" in nombre:
            job_id = nombre.split("_", 1)[1].split(".", 1)[0]
            for candidato in (
                f"boceto_{job_id}.png",
                f"plano_{job_id}.dxf",
                f"vector_{job_id}.svg",
                f"anime_{job_id}.png",
            ):
                self._archivos_a_limpiar.append(
                    os.path.join(app_module.OUTPUTS_DIR, candidato)
                )
            if extension_entrada:
                self._archivos_a_limpiar.append(
                    os.path.join(
                        app_module.OUTPUTS_DIR, f"input_{job_id}{extension_entrada}"
                    )
                )

    def _ejecutar_worker_en_proceso(self, gradio_fake_module):
        """Simula subprocess.run ejecutando el worker real en memoria con gradio mockeado."""

        def _fake_subprocess_run(*args, **kwargs):
            stdout_buf = io.StringIO()
            stdin_buf = io.StringIO(kwargs.get("input", ""))
            returncode = 0
            with (
                mock.patch.dict(sys.modules, {"gradio_client": gradio_fake_module}),
                mock.patch.object(sys, "stdin", stdin_buf),
                contextlib.redirect_stdout(stdout_buf),
            ):
                try:
                    worker_main()
                except SystemExit as exc:
                    returncode = int(exc.code) if exc.code is not None else 1
            return subprocess.CompletedProcess(
                args=args[0] if args else [],
                returncode=returncode,
                stdout=stdout_buf.getvalue(),
                stderr="",
            )

        return _fake_subprocess_run

    # ------------------------------------------------------------------
    # FLUJO 1: PLANOS ARQUITECTONICOS 2D
    # ------------------------------------------------------------------

    def test_ca01_planos_fachada_real_genera_png_dxf_svg(self):
        """CA-PLANOS-01: Carga fachada real, procesa con SegFormer y descarga PNG, DXF y SVG."""
        self.assertTrue(os.path.isfile(FACHADA_PRUEBA))
        with open(FACHADA_PRUEBA, "rb") as archivo:
            fachada_bytes = archivo.read()

        respuesta = self.client.post(
            "/api/process",
            files={"file": ("fachada_prueba.jpg", fachada_bytes, "image/jpeg")},
            data={
                "mode": "planos",
                "preset": "blueprint",
                "line_weight": "2.0",
                "rdp_tolerance": "1.2",
                "isolate_bg": "true",
            },
        )

        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertTrue(datos["success"])
        self.assertEqual(datos["mode"], "planos")
        self.assertGreater(datos["polylines"], 0)
        self.assertGreaterEqual(datos["latency"], 0.0)
        self._registrar_job_outputs(datos["png_url"], extension_entrada=".jpg")

        # Verificar descarga y validez del PNG
        resp_png = self.client.get(datos["png_url"])
        self.assertEqual(resp_png.status_code, 200)
        self.assertIn("image/png", resp_png.headers["content-type"])
        self.assertTrue(resp_png.content.startswith(PNG_SIGNATURE))
        with Image.open(io.BytesIO(resp_png.content)) as img_png:
            self.assertEqual(img_png.format, "PNG")
            self.assertGreater(img_png.size[0], 0)
            self.assertGreater(img_png.size[1], 0)

        # Verificar descarga y estructura CAD del DXF
        resp_dxf = self.client.get(datos["dxf_url"])
        self.assertEqual(resp_dxf.status_code, 200)
        self.assertIn("application/dxf", resp_dxf.headers["content-type"])
        with tempfile.NamedTemporaryFile(suffix=".dxf", delete=False) as tmp_dxf:
            tmp_dxf.write(resp_dxf.content)
            ruta_tmp_dxf = tmp_dxf.name
        try:
            doc = ezdxf.readfile(ruta_tmp_dxf)
            self.assertEqual(doc.dxfversion, "AC1024")
            self.assertIn("PROTEO_TRAZOS", doc.layers)
            entidades = list(doc.modelspace().query("LWPOLYLINE"))
            self.assertGreater(len(entidades), 0)
        finally:
            if os.path.exists(ruta_tmp_dxf):
                os.remove(ruta_tmp_dxf)

        # Verificar descarga y estructura vectorial del SVG
        resp_svg = self.client.get(datos["svg_url"])
        self.assertEqual(resp_svg.status_code, 200)
        self.assertIn("image/svg+xml", resp_svg.headers["content-type"])
        contenido_svg = resp_svg.text
        self.assertIn("<svg", contenido_svg)
        self.assertIn('stroke-width="2.0"', contenido_svg)
        self.assertIn("<polygon", contenido_svg)

    def test_ca02_planos_sin_aislamiento_y_rdp_personalizado(self):
        """CA-PLANOS-02: Permite procesar fachada con isolate_bg=false y rdp_tolerance=2.5."""
        with open(FACHADA_PRUEBA, "rb") as archivo:
            fachada_bytes = archivo.read()

        respuesta = self.client.post(
            "/api/process",
            files={"file": ("fachada.jpg", fachada_bytes, "image/jpeg")},
            data={
                "mode": "planos",
                "preset": "minimal",
                "line_weight": "1.0",
                "rdp_tolerance": "2.5",
                "isolate_bg": "false",
            },
        )
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self._registrar_job_outputs(datos["png_url"], extension_entrada=".jpg")
        self.assertEqual(datos["preset"], "minimal")
        self.assertEqual(self.client.get(datos["dxf_url"]).status_code, 200)
        self.assertEqual(self.client.get(datos["svg_url"]).status_code, 200)

    def test_ca03_planos_rechaza_imagen_corrupta_y_parametros_invalidos(self):
        """CA-PLANOS-03: Rechaza bytes corruptos y parametros fuera de rango con HTTP 400."""
        # 1. Imagen corrupta con extension valida
        resp_corrupta = self.client.post(
            "/api/process",
            files={"file": ("fachada_rota.jpg", b"no-es-un-jpeg-valido", "image/jpeg")},
            data={"mode": "planos"},
        )
        self.assertEqual(resp_corrupta.status_code, 400)
        # Limpiar input temporal generado antes del fallo de decodificacion
        for nombre in os.listdir(app_module.OUTPUTS_DIR):
            if nombre.startswith("input_") and nombre.endswith(".jpg"):
                self._archivos_a_limpiar.append(
                    os.path.join(app_module.OUTPUTS_DIR, nombre)
                )

        # 2. Tolerancia RDP fuera de rango
        resp_rdp = self.client.post(
            "/api/process",
            files={"file": ("fachada.png", _crear_png_bytes(), "image/png")},
            data={"mode": "planos", "rdp_tolerance": "50.0"},
        )
        self.assertEqual(resp_rdp.status_code, 400)
        self.assertIn("Tolerancia", resp_rdp.json()["detail"])

        # 3. Grosor de linea fuera de rango
        resp_grosor = self.client.post(
            "/api/process",
            files={"file": ("fachada.png", _crear_png_bytes(), "image/png")},
            data={"mode": "planos", "line_weight": "0.05"},
        )
        self.assertEqual(resp_grosor.status_code, 400)
        self.assertIn("Grosor", resp_grosor.json()["detail"])

    # ------------------------------------------------------------------
    # FLUJO 2: TRANSFORMACION ANIME REMOTA (HUGGING FACE MOCKEADO)
    # ------------------------------------------------------------------

    def test_ca04_anime_flujo_extremo_a_extremo_con_gradio_mockeado(self):
        """CA-ANIME-01: Carga foto EXIF, ejecuta worker/servicio/cliente HF mockeado y descarga PNG."""
        llamadas_hf = {}
        with tempfile.TemporaryDirectory() as tmpdir_hf:
            png_remoto = os.path.join(tmpdir_hf, "resultado_space.png")
            Image.new("RGB", (256, 384), color=(120, 80, 200)).save(
                png_remoto, format="PNG"
            )

            class FakeGradioClient:
                def __init__(self, src, **kwargs):
                    llamadas_hf["space_id"] = src
                    llamadas_hf["client_kwargs"] = kwargs

                def predict(self, **kwargs):
                    llamadas_hf["predict_kwargs"] = kwargs
                    with Image.open(kwargs["input_img"]) as img_enviada:
                        llamadas_hf["sent_size"] = img_enviada.size
                        llamadas_hf["sent_mode"] = img_enviada.mode
                    return png_remoto

            gradio_fake = types.ModuleType("gradio_client")
            gradio_fake.Client = FakeGradioClient
            gradio_fake.handle_file = lambda path: path

            with (
                mock.patch.object(app_module, "ANIME_PYTHON", sys.executable),
                mock.patch(
                    "src.app.subprocess.run",
                    side_effect=self._ejecutar_worker_en_proceso(gradio_fake),
                ),
            ):
                respuesta = self.client.post(
                    "/api/process",
                    files={
                        "file": (
                            "retrato_exif.jpg",
                            _crear_jpeg_con_exif_rotado_bytes(200, 100),
                            "image/jpeg",
                        )
                    },
                    data={
                        "mode": "anime",
                        "anime_profile": "portrait",
                        "seed": "77",
                        "steps": "20",
                        "guidance_scale": "8.0",
                        "strength": "0.6",
                        "controlnet_scale": "0.8",
                    },
                )

        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertTrue(datos["success"])
        self.assertEqual(datos["mode"], "anime")
        self.assertEqual(datos["profile"], "portrait")
        self.assertEqual(datos["seed"], 77)
        self.assertIsNone(datos["dxf_url"])
        self.assertIsNone(datos["svg_url"])
        self.assertTrue(datos["png_url"].startswith("/api/download/anime_"))
        self._registrar_job_outputs(datos["png_url"])

        # Verificar contrato enviado al Space remoto
        self.assertEqual(llamadas_hf["space_id"], "per58t/proteo-anime-api")
        self.assertEqual(llamadas_hf["sent_mode"], "RGB")
        self.assertEqual(llamadas_hf["sent_size"], (100, 200))
        predict_kwargs = llamadas_hf["predict_kwargs"]
        self.assertEqual(predict_kwargs["api_name"], "/generar_anime")
        self.assertIn("portrait", predict_kwargs["prompt"].lower())
        self.assertTrue(len(predict_kwargs["negative_prompt"]) > 0)
        self.assertEqual(predict_kwargs["strength"], 0.6)
        self.assertEqual(predict_kwargs["controlnet_scale"], 0.8)
        self.assertEqual(predict_kwargs["guidance_scale"], 8.0)
        self.assertEqual(predict_kwargs["steps"], 20)
        self.assertEqual(predict_kwargs["seed"], 77)

        # Verificar descarga real del PNG generado
        resp_descarga = self.client.get(datos["png_url"])
        self.assertEqual(resp_descarga.status_code, 200)
        self.assertIn("image/png", resp_descarga.headers["content-type"])
        with Image.open(io.BytesIO(resp_descarga.content)) as img_salida:
            self.assertEqual(img_salida.format, "PNG")
            self.assertEqual(img_salida.size, (256, 384))

    def test_ca05_anime_rechaza_parametros_fuera_de_rango(self):
        """CA-ANIME-02: Rechaza perfil, semilla e hiperparametros invalidos con HTTP 400 sin llamar al Space."""
        casos_pre_worker = [
            {"mode": "anime", "anime_profile": "mecha"},
            {"mode": "anime", "seed": "-5"},
        ]
        with mock.patch("src.app.subprocess.run") as mock_run:
            for payload in casos_pre_worker:
                with self.subTest(payload=payload):
                    resp = self.client.post(
                        "/api/process",
                        files={"file": ("foto.png", _crear_png_bytes(), "image/png")},
                        data=payload,
                    )
                    self.assertEqual(resp.status_code, 400)
            mock_run.assert_not_called()

        class NeverCalledClient:
            def __init__(self, *args, **kwargs):
                raise AssertionError("No debe conectar a Hugging Face con parametros invalidos")

        gradio_prohibido = types.ModuleType("gradio_client")
        gradio_prohibido.Client = NeverCalledClient
        gradio_prohibido.handle_file = lambda path: path

        casos_hiperparametros = [
            {"mode": "anime", "steps": "99"},
            {"mode": "anime", "strength": "2.0"},
            {"mode": "anime", "guidance_scale": "30.0"},
            {"mode": "anime", "controlnet_scale": "3.0"},
        ]
        with (
            mock.patch.object(app_module, "ANIME_PYTHON", sys.executable),
            mock.patch(
                "src.app.subprocess.run",
                side_effect=self._ejecutar_worker_en_proceso(gradio_prohibido),
            ),
        ):
            for payload in casos_hiperparametros:
                with self.subTest(payload=payload):
                    resp = self.client.post(
                        "/api/process",
                        files={"file": ("foto.png", _crear_png_bytes(), "image/png")},
                        data=payload,
                    )
                    self.assertEqual(resp.status_code, 400)

    def test_ca06_anime_gestiona_fallos_operacionales_sin_filtrar_secretos(self):
        """CA-ANIME-03: Mapea entorno ausente (503), error remoto (502), timeout (504) y respuesta invalida (500)."""
        # 1. Entorno separado no encontrado -> 503
        with mock.patch.object(app_module, "ANIME_PYTHON", "/ruta/inexistente/python"):
            resp_503 = self.client.post(
                "/api/process",
                files={"file": ("foto.png", _crear_png_bytes(), "image/png")},
                data={"mode": "anime"},
            )
            self.assertEqual(resp_503.status_code, 503)

        # 2. Error del servicio remoto sin exponer HF_TOKEN -> 502
        class FailingClient:
            def __init__(self, src, **kwargs):
                pass

            def predict(self, **kwargs):
                raise RuntimeError("Fallo con token hf_secreto_no_filtrar")

        gradio_error = types.ModuleType("gradio_client")
        gradio_error.Client = FailingClient
        gradio_error.handle_file = lambda path: path

        with (
            mock.patch.dict(os.environ, {"HF_TOKEN": "hf_secreto_no_filtrar"}),
            mock.patch.object(app_module, "ANIME_PYTHON", sys.executable),
            mock.patch(
                "src.app.subprocess.run",
                side_effect=self._ejecutar_worker_en_proceso(gradio_error),
            ),
        ):
            resp_502 = self.client.post(
                "/api/process",
                files={"file": ("foto.png", _crear_png_bytes(), "image/png")},
                data={"mode": "anime"},
            )
        self.assertEqual(resp_502.status_code, 502)
        self.assertNotIn("hf_secreto_no_filtrar", resp_502.text)

        # 3. Timeout del worker -> 504
        with (
            mock.patch.object(app_module, "ANIME_PYTHON", sys.executable),
            mock.patch(
                "src.app.subprocess.run",
                side_effect=subprocess.TimeoutExpired(cmd="worker", timeout=10),
            ),
        ):
            resp_504 = self.client.post(
                "/api/process",
                files={"file": ("foto.png", _crear_png_bytes(), "image/png")},
                data={"mode": "anime"},
            )
        self.assertEqual(resp_504.status_code, 504)

        # 4. Respuesta no-JSON del worker -> 500
        with (
            mock.patch.object(app_module, "ANIME_PYTHON", sys.executable),
            mock.patch(
                "src.app.subprocess.run",
                return_value=subprocess.CompletedProcess(
                    args=["python"], returncode=0, stdout="salida-corrupta", stderr=""
                ),
            ),
        ):
            resp_500 = self.client.post(
                "/api/process",
                files={"file": ("foto.png", _crear_png_bytes(), "image/png")},
                data={"mode": "anime"},
            )
        self.assertEqual(resp_500.status_code, 500)

    # ------------------------------------------------------------------
    # CRITERIO TRANSVERSAL: DISPONIBILIDAD Y CONTRATO DE SALUD
    # ------------------------------------------------------------------

    def test_ca07_salud_y_ui_exponen_ambos_motores_sin_secretos(self):
        """CA-GENERAL-01: GET / y GET /health confirman ambos modos sin exponer credenciales."""
        with mock.patch.dict(os.environ, {"HF_TOKEN": "hf_token_privado_999"}):
            resp_health = self.client.get("/health")
            resp_home = self.client.get("/")

        self.assertEqual(resp_health.status_code, 200)
        salud = resp_health.json()
        self.assertEqual(salud["status"], "ok")
        self.assertEqual(salud["engines"], ["planos", "anime"])
        self.assertTrue(salud["planos_model"]["weights_present"])
        self.assertEqual(salud["anime_space_id"], "per58t/proteo-anime-api")
        self.assertEqual(salud["anime_api_name"], "/generar_anime")
        self.assertEqual(salud["anime_auth_mode"], "hf_token")
        self.assertNotIn("hf_token_privado_999", resp_health.text)

        self.assertEqual(resp_home.status_code, 200)
        self.assertNotIn("hf_token_privado_999", resp_home.text)


if __name__ == "__main__":
    unittest.main()
