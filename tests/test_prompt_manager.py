"""Pruebas unitarias para el gestor de prompts anime."""

import os
import tempfile
import unittest

from src.proteo.anime.prompt_manager import PromptManager


class TestPromptManager(unittest.TestCase):
    """Verifica carga y combinacion de plantillas de prompts desde disco."""

    def test_build_prompts_todos_los_perfiles(self):
        manager = PromptManager()
        for perfil in ("general", "portrait", "character", "background"):
            with self.subTest(perfil=perfil):
                res = manager.build_prompts(perfil)
                self.assertEqual(res["profile"], perfil)
                self.assertIn("anime", res["positive"].lower())
                self.assertIn("blurry", res["negative"].lower())

    def test_perfil_invalido_lanza_error(self):
        manager = PromptManager()
        with self.assertRaises(ValueError):
            manager.build_prompts("desconocido")

    def test_plantilla_faltante_o_vacia_lanza_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = PromptManager(prompts_dir=tmpdir)
            with self.assertRaises(FileNotFoundError):
                manager.build_prompts("general")

            with open(os.path.join(tmpdir, "base.txt"), "w", encoding="utf-8") as f:
                f.write("   ")
            with open(os.path.join(tmpdir, "negative.txt"), "w", encoding="utf-8") as f:
                f.write("bad")
            with self.assertRaises(ValueError):
                manager.build_prompts("general")


if __name__ == "__main__":
    unittest.main()
