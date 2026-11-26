"""Gestor de plantillas de prompts para ilustracion anime."""

import os

from src.validadores import validar_perfil_anime


BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DEFAULT_PROMPTS_DIR = os.path.join(BASE_DIR, "prompts", "anime")

PROFILE_TEMPLATE_MAP = {
    "portrait": "portrait.txt",
    "character": "character.txt",
    "background": "background.txt",
    "general": None,
}


class PromptManager:
    """Carga plantillas de prompts desde disco y las combina segun el perfil."""

    def __init__(self, prompts_dir=None):
        self.prompts_dir = prompts_dir or DEFAULT_PROMPTS_DIR

    def _leer_plantilla(self, filename):
        ruta = os.path.join(self.prompts_dir, filename)
        if not os.path.isfile(ruta):
            raise FileNotFoundError(f"No se encontro la plantilla de prompt: {filename}")
        with open(ruta, "r", encoding="utf-8") as f:
            contenido = f.read().strip()
        if not contenido:
            raise ValueError(f"La plantilla de prompt '{filename}' esta vacia")
        return contenido

    def build_prompts(self, profile="general"):
        """Construye el par de prompts (positive, negative) para un perfil anime."""
        perfil_valido = validar_perfil_anime(profile)
        base_prompt = self._leer_plantilla("base.txt")
        negative_prompt = self._leer_plantilla("negative.txt")

        extra_file = PROFILE_TEMPLATE_MAP.get(perfil_valido)
        if extra_file:
            extra_prompt = self._leer_plantilla(extra_file)
            positive_prompt = f"{base_prompt}, {extra_prompt}"
        else:
            positive_prompt = base_prompt

        return {
            "profile": perfil_valido,
            "positive": positive_prompt,
            "negative": negative_prompt,
        }
