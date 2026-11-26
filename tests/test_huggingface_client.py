"""Pruebas unitarias con mocks para HuggingFaceAnimeClient (sin consumir GPU)."""

import os
import sys
import tempfile
import types
import unittest
from unittest import mock

from src.proteo.anime.config import (
    API_PARAM_NAMES,
    AnimeGenerationConfig,
    HuggingFaceSpaceConfig,
)
from src.proteo.clients.huggingface_client import (
    HuggingFaceAnimeClient,
    HuggingFaceConfigError,
    HuggingFaceConnectionError,
    HuggingFaceResponseError,
)


PNG_VALIDO = b"\x89PNG\r\n\x1a\n" + b"mock-png-data"


def _crear_png(directorio, nombre="remote_result.png", contenido=PNG_VALIDO):
    ruta = os.path.join(directorio, nombre)
    with open(ruta, "wb") as archivo:
        archivo.write(contenido)
    return ruta


class TestHuggingFaceClient(unittest.TestCase):
    """Valida parametros, errores de configuracion, conexion, respuestas y secretos."""

    def test_repr_no_expone_hf_token(self):
        cfg = HuggingFaceSpaceConfig(
            space_id="usuario/space",
            hf_token="hf_super-secreto-12345",
        )
        texto = repr(cfg)
        self.assertNotIn("hf_super-secreto-12345", texto)
        self.assertIn("***", texto)

    def test_configuracion_por_defecto_apunta_al_space_real(self):
        cfg = HuggingFaceSpaceConfig()
        self.assertEqual(cfg.space_id, "per58t/proteo-anime-api")
        self.assertEqual(cfg.api_name, "/generar_anime")
        self.assertEqual(cfg.timeout_seconds, 300.0)
        self.assertEqual(cfg.hf_token, "")

    def test_load_config_usa_defaults_del_space_real(self):
        from src.proteo.anime.config import load_hf_space_config

        with mock.patch.dict(os.environ, {}, clear=True):
            cfg = load_hf_space_config()
        self.assertEqual(cfg.space_id, "per58t/proteo-anime-api")
        self.assertEqual(cfg.api_name, "/generar_anime")
        self.assertEqual(cfg.timeout_seconds, 300.0)
        self.assertEqual(cfg.hf_token, "")

    def test_load_config_lee_hf_token_opcional(self):
        from src.proteo.anime.config import load_hf_space_config

        entorno = {
            "HF_SPACE_ID": "per58t/proteo-anime-api",
            "HF_TOKEN": "hf_token_de_prueba",
            "HF_API_NAME": "/generar_anime",
            "HF_TIMEOUT_SECONDS": "180",
        }
        with mock.patch.dict(os.environ, entorno, clear=True):
            cfg = load_hf_space_config()
        self.assertEqual(cfg.hf_token, "hf_token_de_prueba")
        self.assertEqual(cfg.timeout_seconds, 180.0)

    def test_falta_space_id_lanza_error(self):
        cfg = HuggingFaceSpaceConfig(space_id="", hf_token="")
        client = HuggingFaceAnimeClient(space_config=cfg)
        with self.assertRaises(HuggingFaceConfigError):
            client.generate_anime_image(
                "in.png", "pos", "neg", AnimeGenerationConfig(), "out.png"
            )

    def test_orden_oficial_de_los_ocho_parametros(self):
        captured = {}
        with tempfile.TemporaryDirectory() as tmpdir:
            remote_out = _crear_png(tmpdir)
            final_out = os.path.join(tmpdir, "final.png")

            class FakeGradioClient:
                def predict(self, **kwargs):
                    captured.update(kwargs)
                    return {"path": remote_out}

            manejados = []
            cfg = HuggingFaceSpaceConfig()
            client = HuggingFaceAnimeClient(
                space_config=cfg,
                client_factory=lambda _cfg: FakeGradioClient(),
                file_handler=lambda path: manejados.append(path) or ("HANDLE", path),
            )
            client.generate_anime_image(
                "input.png", "pos", "neg", AnimeGenerationConfig(), final_out
            )

        # Los ocho parametros, en el orden exacto publicado por el Space.
        self.assertEqual(list(captured)[:8], list(API_PARAM_NAMES))
        self.assertEqual(captured["input_img"], ("HANDLE", "input.png"))
        self.assertEqual(manejados, ["input.png"])
        self.assertEqual(captured["prompt"], "pos")
        self.assertEqual(captured["negative_prompt"], "neg")
        self.assertEqual(captured["strength"], 0.75)
        self.assertEqual(captured["controlnet_scale"], 0.65)
        self.assertEqual(captured["guidance_scale"], 7.0)
        self.assertEqual(captured["steps"], 35)
        self.assertEqual(captured["seed"], 42)
        self.assertEqual(captured["api_name"], "/generar_anime")

    def test_parametros_personalizados_se_envian_al_space(self):
        captured = {}
        with tempfile.TemporaryDirectory() as tmpdir:
            remote_out = _crear_png(tmpdir)

            class FakeGradioClient:
                def predict(self, **kwargs):
                    captured.update(kwargs)
                    return remote_out

            config = AnimeGenerationConfig(
                steps=20,
                guidance_scale=9.5,
                strength=0.4,
                controlnet_scale=1.2,
                seed=-1,
            )
            client = HuggingFaceAnimeClient(
                space_config=HuggingFaceSpaceConfig(),
                client_factory=lambda _cfg: FakeGradioClient(),
                file_handler=lambda path: path,
            )
            client.generate_anime_image(
                "input.png",
                "pos",
                "neg",
                config,
                os.path.join(tmpdir, "final.png"),
            )

        self.assertEqual(captured["steps"], 20)
        self.assertEqual(captured["guidance_scale"], 9.5)
        self.assertEqual(captured["strength"], 0.4)
        self.assertEqual(captured["controlnet_scale"], 1.2)
        self.assertEqual(captured["seed"], -1)

    def test_crea_cliente_gradio_publico_con_timeout_configurado(self):
        capturado = {}
        with tempfile.TemporaryDirectory() as tmpdir:
            remote_out = _crear_png(tmpdir)

            class FakeClient:
                def __init__(self, src, **kwargs):
                    capturado["src"] = src
                    capturado.update(kwargs)

                def predict(self, **kwargs):
                    return remote_out

            modulo_falso = types.ModuleType("gradio_client")
            modulo_falso.Client = FakeClient
            modulo_falso.handle_file = lambda path: path

            with mock.patch.dict(sys.modules, {"gradio_client": modulo_falso}):
                client = HuggingFaceAnimeClient(
                    space_config=HuggingFaceSpaceConfig(),
                    file_handler=lambda path: path,
                )
                client.generate_anime_image(
                    "input.png",
                    "pos",
                    "neg",
                    AnimeGenerationConfig(),
                    os.path.join(tmpdir, "final.png"),
                )

        self.assertEqual(capturado["src"], "per58t/proteo-anime-api")
        self.assertIsNone(capturado["token"])
        self.assertEqual(capturado["httpx_kwargs"], {"timeout": 300.0})
        self.assertFalse(capturado["verbose"])

    def test_generacion_exitosa_con_mock_gradio(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            remote_out = _crear_png(tmpdir)
            final_out = os.path.join(tmpdir, "nested", "final.png")

            class FakeGradioClient:
                def predict(self, **kwargs):
                    return {"path": remote_out}

            cfg = HuggingFaceSpaceConfig()
            client = HuggingFaceAnimeClient(
                space_config=cfg,
                client_factory=lambda _cfg: FakeGradioClient(),
                file_handler=lambda path: path,
            )
            ruta = client.generate_anime_image(
                "input.png", "pos", "neg", AnimeGenerationConfig(), final_out
            )
            self.assertEqual(ruta, final_out)
            self.assertTrue(os.path.isfile(final_out))
            with open(final_out, "rb") as archivo:
                self.assertEqual(archivo.read(), PNG_VALIDO)

    def test_resultado_remoto_no_png_lanza_response_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            remoto = _crear_png(tmpdir, contenido=b"<html>error del proxy</html>")
            final_out = os.path.join(tmpdir, "final.png")

            class FakeGradioClient:
                def predict(self, **kwargs):
                    return {"path": remoto}

            client = HuggingFaceAnimeClient(
                space_config=HuggingFaceSpaceConfig(),
                client_factory=lambda _cfg: FakeGradioClient(),
                file_handler=lambda path: path,
            )
            with self.assertRaises(HuggingFaceResponseError):
                client.generate_anime_image(
                    "input.png", "pos", "neg", AnimeGenerationConfig(), final_out
                )
            self.assertFalse(os.path.exists(final_out))

    def test_resultado_vacio_lanza_response_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            vacio = os.path.join(tmpdir, "vacio.png")
            open(vacio, "wb").close()

            class FakeGradioClient:
                def predict(self, **kwargs):
                    return vacio

            client = HuggingFaceAnimeClient(
                space_config=HuggingFaceSpaceConfig(),
                client_factory=lambda _cfg: FakeGradioClient(),
                file_handler=lambda path: path,
            )
            with self.assertRaises(HuggingFaceResponseError):
                client.generate_anime_image(
                    "input.png",
                    "pos",
                    "neg",
                    AnimeGenerationConfig(),
                    os.path.join(tmpdir, "final.png"),
                )

    def test_archivo_remoto_inexistente_lanza_response_error(self):
        class FakeGradioClient:
            def predict(self, **kwargs):
                return "/ruta/que/no/existe.png"

        client = HuggingFaceAnimeClient(
            space_config=HuggingFaceSpaceConfig(),
            client_factory=lambda _cfg: FakeGradioClient(),
            file_handler=lambda path: path,
        )
        with self.assertRaises(HuggingFaceResponseError):
            client.generate_anime_image(
                "input.png", "pos", "neg", AnimeGenerationConfig(), "out.png"
            )

    def test_error_conexion_enmascara_hf_token(self):
        class FailingGradioClient:
            def predict(self, **kwargs):
                raise RuntimeError("Fallo con token hf_secret-key-999 en upstream")

        cfg = HuggingFaceSpaceConfig(hf_token="hf_secret-key-999")
        client = HuggingFaceAnimeClient(
            space_config=cfg,
            client_factory=lambda _cfg: FailingGradioClient(),
            file_handler=lambda path: path,
        )
        with self.assertRaises(HuggingFaceConnectionError) as ctx:
            client.generate_anime_image(
                "input.png", "pos", "neg", AnimeGenerationConfig(), "out.png"
            )
        self.assertNotIn("hf_secret-key-999", str(ctx.exception))
        self.assertIn("***", str(ctx.exception))

    def test_timeout_de_python_lanza_connection_error(self):
        class TimeoutGradioClient:
            def predict(self, **kwargs):
                raise TimeoutError("timed out")

        cfg = HuggingFaceSpaceConfig()
        client = HuggingFaceAnimeClient(
            space_config=cfg,
            client_factory=lambda _cfg: TimeoutGradioClient(),
            file_handler=lambda path: path,
        )
        with self.assertRaises(HuggingFaceConnectionError) as ctx:
            client.generate_anime_image(
                "input.png", "pos", "neg", AnimeGenerationConfig(), "out.png"
            )
        self.assertIn("Tiempo de espera", str(ctx.exception))

    def test_timeout_de_httpx_lanza_connection_error(self):
        import httpx

        class TimeoutGradioClient:
            def predict(self, **kwargs):
                raise httpx.ReadTimeout("read timeout")

        cfg = HuggingFaceSpaceConfig()
        client = HuggingFaceAnimeClient(
            space_config=cfg,
            client_factory=lambda _cfg: TimeoutGradioClient(),
            file_handler=lambda path: path,
        )
        with self.assertRaises(HuggingFaceConnectionError):
            client.generate_anime_image(
                "input.png", "pos", "neg", AnimeGenerationConfig(), "out.png"
            )

    def test_error_funcional_del_space_lanza_response_error(self):
        class AppError(Exception):
            """Emula gradio_client.exceptions.AppError."""

        class FailingSpaceClient:
            def predict(self, **kwargs):
                raise AppError("CUDA out of memory")

        client = HuggingFaceAnimeClient(
            space_config=HuggingFaceSpaceConfig(),
            client_factory=lambda _cfg: FailingSpaceClient(),
            file_handler=lambda path: path,
        )
        with self.assertRaises(HuggingFaceResponseError) as ctx:
            client.generate_anime_image(
                "input.png", "pos", "neg", AnimeGenerationConfig(), "out.png"
            )
        self.assertIn("CUDA out of memory", str(ctx.exception))

    def test_respuesta_invalida_lanza_response_error(self):
        class InvalidGradioClient:
            def predict(self, **kwargs):
                return {"unexpected": "value"}

        cfg = HuggingFaceSpaceConfig()
        client = HuggingFaceAnimeClient(
            space_config=cfg,
            client_factory=lambda _cfg: InvalidGradioClient(),
            file_handler=lambda path: path,
        )
        with self.assertRaises(HuggingFaceResponseError):
            client.generate_anime_image(
                "input.png", "pos", "neg", AnimeGenerationConfig(), "out.png"
            )

    def test_resultado_por_url_se_descarga_y_se_copia(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            final_out = os.path.join(tmpdir, "final.png")
            respuesta = mock.Mock()
            respuesta.content = PNG_VALIDO
            respuesta.raise_for_status = mock.Mock()
            http_cliente = mock.MagicMock()
            http_cliente.__enter__.return_value.get.return_value = respuesta

            class FakeGradioClient:
                def predict(self, **kwargs):
                    return {"url": "https://example.test/resultado.png"}

            client = HuggingFaceAnimeClient(
                space_config=HuggingFaceSpaceConfig(),
                client_factory=lambda _cfg: FakeGradioClient(),
                file_handler=lambda path: path,
            )
            with mock.patch("httpx.Client", return_value=http_cliente):
                ruta = client.generate_anime_image(
                    "input.png", "pos", "neg", AnimeGenerationConfig(), final_out
                )
            self.assertEqual(ruta, final_out)
            with open(final_out, "rb") as archivo:
                self.assertEqual(archivo.read(), PNG_VALIDO)

    def test_url_inalcanzable_lanza_response_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            http_cliente = mock.MagicMock()
            http_cliente.__enter__.return_value.get.side_effect = RuntimeError("sin red")

            class FakeGradioClient:
                def predict(self, **kwargs):
                    return {"url": "https://example.test/resultado.png"}

            client = HuggingFaceAnimeClient(
                space_config=HuggingFaceSpaceConfig(),
                client_factory=lambda _cfg: FakeGradioClient(),
                file_handler=lambda path: path,
            )
            with mock.patch("httpx.Client", return_value=http_cliente):
                with self.assertRaises(HuggingFaceResponseError):
                    client.generate_anime_image(
                        "input.png",
                        "pos",
                        "neg",
                        AnimeGenerationConfig(),
                        os.path.join(tmpdir, "final.png"),
                    )

    def test_error_al_copiar_el_resultado_lanza_response_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            remoto = _crear_png(tmpdir)

            class FakeGradioClient:
                def predict(self, **kwargs):
                    return remoto

            client = HuggingFaceAnimeClient(
                space_config=HuggingFaceSpaceConfig(),
                client_factory=lambda _cfg: FakeGradioClient(),
                file_handler=lambda path: path,
            )
            with mock.patch("shutil.copyfile", side_effect=OSError("disco lleno")):
                with self.assertRaises(HuggingFaceResponseError):
                    client.generate_anime_image(
                        "input.png",
                        "pos",
                        "neg",
                        AnimeGenerationConfig(),
                        os.path.join(tmpdir, "final.png"),
                    )

    def test_copia_corrupta_elimina_archivo_y_falla(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            remoto = _crear_png(tmpdir)
            final_out = os.path.join(tmpdir, "final.png")

            def copia_corrupta(origen, destino):
                with open(destino, "wb") as archivo:
                    archivo.write(b"no-es-un-png")

            class FakeGradioClient:
                def predict(self, **kwargs):
                    return remoto

            client = HuggingFaceAnimeClient(
                space_config=HuggingFaceSpaceConfig(),
                client_factory=lambda _cfg: FakeGradioClient(),
                file_handler=lambda path: path,
            )
            with mock.patch("shutil.copyfile", side_effect=copia_corrupta):
                with self.assertRaises(HuggingFaceResponseError):
                    client.generate_anime_image(
                        "input.png", "pos", "neg", AnimeGenerationConfig(), final_out
                    )
            self.assertFalse(os.path.exists(final_out))

    def test_sin_gradio_client_instalado_lanza_config_error(self):
        client = HuggingFaceAnimeClient(space_config=HuggingFaceSpaceConfig())
        with mock.patch.dict(sys.modules, {"gradio_client": None}):
            with self.assertRaises(HuggingFaceConfigError):
                client.generate_anime_image(
                    "input.png", "pos", "neg", AnimeGenerationConfig(), "out.png"
                )

    def test_handle_file_no_disponible_lanza_config_error(self):
        class FakeGradioClient:
            def predict(self, **kwargs):  # pragma: no cover - no debe invocarse
                raise AssertionError("predict no debe ejecutarse sin handle_file")

        client = HuggingFaceAnimeClient(
            space_config=HuggingFaceSpaceConfig(),
            client_factory=lambda _cfg: FakeGradioClient(),
        )
        with mock.patch.dict(sys.modules, {"gradio_client": None}):
            with self.assertRaises(HuggingFaceConfigError):
                client.generate_anime_image(
                    "input.png", "pos", "neg", AnimeGenerationConfig(), "out.png"
                )


if __name__ == "__main__":
    unittest.main()
