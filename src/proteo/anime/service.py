"""Servicio coordinador para transformacion fotografica a ilustracion anime."""

import os
import tempfile
import time

from src.proteo.anime.config import AnimeGenerationConfig
from src.proteo.anime.prompt_manager import PromptManager
from src.proteo.clients.huggingface_client import HuggingFaceAnimeClient
from src.proteo.image.preprocessor import prepare_image_for_remote
from src.validadores import (
    validar_controlnet_scale,
    validar_guidance_scale,
    validar_perfil_anime,
    validar_seed,
    validar_steps,
    validar_strength,
)


LATENCY_DECIMALS = 2


class AnimeService:
    """Coordina preprocesamiento, prompts, cliente remoto y guardado de resultado."""

    def __init__(self, prompt_manager=None, client=None, default_config=None):
        self.prompt_manager = prompt_manager or PromptManager()
        self.client = client or HuggingFaceAnimeClient()
        self.default_config = default_config or AnimeGenerationConfig()

    def procesar_anime(
        self,
        contenido,
        outputs_dir,
        job_id,
        profile=None,
        seed=None,
        steps=None,
        guidance_scale=None,
        strength=None,
        controlnet_scale=None,
    ):
        """Ejecuta el flujo completo de transformacion anime en ZeroGPU."""
        perfil_valido = validar_perfil_anime(profile or self.default_config.profile)
        seed_valido = (
            self.default_config.seed
            if seed is None or seed == ""
            else validar_seed(seed)
        )

        config = AnimeGenerationConfig(
            width=self.default_config.width,
            height=self.default_config.height,
            precision=self.default_config.precision,
            steps=validar_steps(
                steps if steps is not None else self.default_config.steps
            ),
            guidance_scale=validar_guidance_scale(
                guidance_scale
                if guidance_scale is not None
                else self.default_config.guidance_scale
            ),
            strength=validar_strength(
                strength if strength is not None else self.default_config.strength
            ),
            controlnet_scale=validar_controlnet_scale(
                controlnet_scale
                if controlnet_scale is not None
                else self.default_config.controlnet_scale
            ),
            seed=seed_valido,
            profile=perfil_valido,
        )

        prepared_bytes, width, height = prepare_image_for_remote(
            contenido,
            max_width=config.width,
            max_height=config.height,
        )
        prompts = self.prompt_manager.build_prompts(perfil_valido)

        os.makedirs(outputs_dir, exist_ok=True)
        png_filename = f"anime_{job_id}.png"
        output_path = os.path.join(outputs_dir, png_filename)

        t_start = time.perf_counter()
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp.write(prepared_bytes)
                tmp_path = tmp.name

            self.client.generate_anime_image(
                image_path=tmp_path,
                positive_prompt=prompts["positive"],
                negative_prompt=prompts["negative"],
                generation_config=config,
                output_path=output_path,
            )
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)

        t_latency = round(time.perf_counter() - t_start, LATENCY_DECIMALS)

        return {
            "latency": t_latency,
            "png_filename": png_filename,
            "profile": perfil_valido,
            "seed": seed_valido,
            "width": width,
            "height": height,
        }
