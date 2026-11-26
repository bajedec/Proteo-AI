"""Pruebas unitarias con mocks para AnimeService (sin consumir GPU)."""

import io
import os
import tempfile
import unittest

from PIL import Image

from src.proteo.anime.service import AnimeService


class TestAnimeService(unittest.TestCase):
    """Verifica la coordinacion de preprocesamiento, prompts y cliente mockeado."""

    def _crear_imagen_bytes(self):
        buf = io.BytesIO()
        Image.new("RGB", (320, 240), color="green").save(buf, format="PNG")
        return buf.getvalue()

    def _mock_client(self, captured):
        class MockClient:
            def generate_anime_image(
                self, image_path, positive_prompt, negative_prompt, generation_config, output_path
            ):
                captured["input_exists_during_call"] = os.path.isfile(image_path)
                captured["input_path"] = image_path
                captured["positive"] = positive_prompt
                captured["negative"] = negative_prompt
                captured["config"] = generation_config
                with open(output_path, "wb") as f:
                    f.write(b"\x89PNG\r\n\x1a\nfake-anime-png")
                return output_path

        return MockClient()

    def test_procesar_anime_con_cliente_mock(self):
        captured = {}
        service = AnimeService(client=self._mock_client(captured))
        with tempfile.TemporaryDirectory() as tmpdir:
            res = service.procesar_anime(
                contenido=self._crear_imagen_bytes(),
                outputs_dir=tmpdir,
                job_id="job00001",
                profile="portrait",
                seed=777,
            )
            self.assertTrue(captured["input_exists_during_call"])
            self.assertIn("portrait", captured["positive"].lower())
            self.assertEqual(captured["config"].seed, 777)
            self.assertEqual(res["profile"], "portrait")
            self.assertEqual(res["seed"], 777)
            self.assertTrue(os.path.isfile(os.path.join(tmpdir, res["png_filename"])))

    def test_semilla_por_defecto_es_42(self):
        captured = {}
        service = AnimeService(client=self._mock_client(captured))
        with tempfile.TemporaryDirectory() as tmpdir:
            res = service.procesar_anime(
                contenido=self._crear_imagen_bytes(),
                outputs_dir=tmpdir,
                job_id="job00002",
            )
            self.assertEqual(res["seed"], 42)
            self.assertEqual(captured["config"].seed, 42)

    def test_parametros_por_defecto_coinciden_con_el_space(self):
        captured = {}
        service = AnimeService(client=self._mock_client(captured))
        with tempfile.TemporaryDirectory() as tmpdir:
            service.procesar_anime(
                contenido=self._crear_imagen_bytes(),
                outputs_dir=tmpdir,
                job_id="job00003",
            )
        config = captured["config"]
        self.assertEqual(config.strength, 0.75)
        self.assertEqual(config.controlnet_scale, 0.65)
        self.assertEqual(config.guidance_scale, 7.0)
        self.assertEqual(config.steps, 35)

    def test_parametros_personalizados_llegan_al_cliente(self):
        captured = {}
        service = AnimeService(client=self._mock_client(captured))
        with tempfile.TemporaryDirectory() as tmpdir:
            service.procesar_anime(
                contenido=self._crear_imagen_bytes(),
                outputs_dir=tmpdir,
                job_id="job00004",
                steps=20,
                guidance_scale=9.5,
                strength=0.4,
                controlnet_scale=1.2,
            )
        config = captured["config"]
        self.assertEqual(config.steps, 20)
        self.assertEqual(config.guidance_scale, 9.5)
        self.assertEqual(config.strength, 0.4)
        self.assertEqual(config.controlnet_scale, 1.2)

    def test_pasos_fuera_de_rango_falla(self):
        service = AnimeService(client=object())
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(ValueError):
                service.procesar_anime(
                    contenido=self._crear_imagen_bytes(),
                    outputs_dir=tmpdir,
                    job_id="job00005",
                    steps=99,
                )

    def test_temporal_de_entrada_se_elimina_y_resultado_persiste(self):
        captured = {}
        service = AnimeService(client=self._mock_client(captured))
        with tempfile.TemporaryDirectory() as tmpdir:
            res = service.procesar_anime(
                contenido=self._crear_imagen_bytes(),
                outputs_dir=tmpdir,
                job_id="job00006",
            )
            salida = os.path.join(tmpdir, res["png_filename"])
            self.assertFalse(os.path.exists(captured["input_path"]))
            self.assertTrue(os.path.isfile(salida))
            self.assertGreater(os.path.getsize(salida), 0)

    def test_procesar_anime_perfil_invalido_falla(self):
        service = AnimeService(client=object())
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(ValueError):
                service.procesar_anime(
                    contenido=self._crear_imagen_bytes(),
                    outputs_dir=tmpdir,
                    job_id="job00007",
                    profile="desconocido",
                )


if __name__ == "__main__":
    unittest.main()
