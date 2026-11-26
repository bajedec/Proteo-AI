"""Configuracion centralizada para generacion anime en Hugging Face ZeroGPU."""

from dataclasses import dataclass
import os


BASE_MODEL_ID = "cagliostrolab/animagine-xl-3.1"
CONTROLNET_MODEL_ID = "diffusers/controlnet-depth-sdxl-1.0"
DEPTH_MODEL_ID = "Intel/dpt-hybrid-midas"

# Tope local de preprocesamiento (el Space reescala internamente a multiplos de 64).
DEFAULT_WIDTH = 832
DEFAULT_HEIGHT = 1152
DEFAULT_PRECISION = "FP16"

# Valores por defecto publicados por los controles del Space.
DEFAULT_STEPS = 35
DEFAULT_GUIDANCE_SCALE = 7.0
DEFAULT_STRENGTH = 0.75
DEFAULT_CONTROLNET_SCALE = 0.65
DEFAULT_SEED = 42
DEFAULT_PROFILE = "general"

# Contrato real del Space per58t/proteo-anime-api (Gradio 6.x, gradio_client >= 2.7).
DEFAULT_HF_SPACE_ID = "per58t/proteo-anime-api"
DEFAULT_HF_API_NAME = "/generar_anime"
DEFAULT_HF_TIMEOUT_SECONDS = 300.0

# Orden exacto de los ocho parametros del endpoint /generar_anime.
API_PARAM_NAMES = (
    "input_img",
    "prompt",
    "negative_prompt",
    "strength",
    "controlnet_scale",
    "guidance_scale",
    "steps",
    "seed",
)


@dataclass(frozen=True)
class AnimeGenerationConfig:
    """Parametros de partida para la generacion anime (configurables)."""

    width: int = DEFAULT_WIDTH
    height: int = DEFAULT_HEIGHT
    precision: str = DEFAULT_PRECISION
    steps: int = DEFAULT_STEPS
    guidance_scale: float = DEFAULT_GUIDANCE_SCALE
    strength: float = DEFAULT_STRENGTH
    controlnet_scale: float = DEFAULT_CONTROLNET_SCALE
    seed: int = DEFAULT_SEED
    profile: str = DEFAULT_PROFILE

    def parametros_api(self, input_img, prompt, negative_prompt):
        """Devuelve los ocho parametros del Space en el orden oficial del endpoint.

        El dict conserva el orden de insercion, de modo que ``predict(**kwargs)``
        envia exactamente ``input_img, prompt, negative_prompt, strength,
        controlnet_scale, guidance_scale, steps, seed``.
        """
        return {
            "input_img": input_img,
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "strength": self.strength,
            "controlnet_scale": self.controlnet_scale,
            "guidance_scale": self.guidance_scale,
            "steps": self.steps,
            "seed": self.seed,
        }


@dataclass(frozen=True)
class HuggingFaceSpaceConfig:
    """Configuracion de conexion al Space remoto.

    El Space es publico: ``hf_token`` es opcional y solo se utiliza si el Space
    pasa a ser privado o se necesita una cuenta autenticada.
    """

    space_id: str = DEFAULT_HF_SPACE_ID
    hf_token: str = ""
    api_name: str = DEFAULT_HF_API_NAME
    timeout_seconds: float = DEFAULT_HF_TIMEOUT_SECONDS

    def __repr__(self):
        masked = "***" if self.hf_token else ""
        return (
            f"HuggingFaceSpaceConfig(space_id={self.space_id!r}, "
            f"hf_token={masked!r}, api_name={self.api_name!r}, "
            f"timeout_seconds={self.timeout_seconds!r})"
        )


def load_hf_space_config():
    """Carga la configuracion del Space remoto desde variables de entorno.

    Variables:
        HF_SPACE_ID: identificador del Space (por defecto el Space oficial).
        HF_TOKEN: token de Hugging Face opcional (solo Spaces privados).
        HF_API_NAME: endpoint Gradio (por defecto ``/generar_anime``).
        HF_TIMEOUT_SECONDS: espera maxima de la llamada remota.
    """
    space_id = os.getenv("HF_SPACE_ID", "").strip() or DEFAULT_HF_SPACE_ID
    hf_token = os.getenv("HF_TOKEN", "").strip()
    api_name = os.getenv("HF_API_NAME", DEFAULT_HF_API_NAME).strip() or DEFAULT_HF_API_NAME
    timeout_raw = os.getenv("HF_TIMEOUT_SECONDS", str(DEFAULT_HF_TIMEOUT_SECONDS)).strip()
    try:
        timeout_seconds = float(timeout_raw)
    except ValueError:
        timeout_seconds = DEFAULT_HF_TIMEOUT_SECONDS

    if timeout_seconds <= 0:
        timeout_seconds = DEFAULT_HF_TIMEOUT_SECONDS

    return HuggingFaceSpaceConfig(
        space_id=space_id,
        hf_token=hf_token,
        api_name=api_name,
        timeout_seconds=timeout_seconds,
    )
