"""Descarga reproducible de los pesos de SegFormer-B0 para el modo Planos.

Obtiene `model.safetensors` desde Hugging Face (`Marco333/segformer-b0-facade-cmp`)
hacia `src/proteo/planos/checkpoints/segformer-b0-facade-cmp/`. Si el archivo ya
existe y supera el tamano minimo esperado, omite la descarga.
"""

import os
import sys

REPO_ID = "Marco333/segformer-b0-facade-cmp"
WEIGHTS_FILENAME = "model.safetensors"
MIN_WEIGHTS_BYTES = 1_000_000  # ~14.2 MB reales

CHECKPOINT_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "checkpoints",
    "segformer-b0-facade-cmp",
)


def download_segformer_weights(target_dir=CHECKPOINT_DIR):
    """Descarga model.safetensors si no existe localmente y devuelve su ruta."""
    os.makedirs(target_dir, exist_ok=True)
    weights_path = os.path.join(target_dir, WEIGHTS_FILENAME)

    if os.path.isfile(weights_path) and os.path.getsize(weights_path) >= MIN_WEIGHTS_BYTES:
        size_mb = os.path.getsize(weights_path) / (1024 * 1024)
        print(f"[SegFormer] Pesos ya presentes ({size_mb:.2f} MB): {weights_path}")
        return weights_path

    from huggingface_hub import hf_hub_download

    print(f"[SegFormer] Descargando {WEIGHTS_FILENAME} desde {REPO_ID}...")
    downloaded_path = hf_hub_download(
        repo_id=REPO_ID,
        filename=WEIGHTS_FILENAME,
        local_dir=target_dir,
    )

    if not os.path.isfile(downloaded_path) or os.path.getsize(downloaded_path) < MIN_WEIGHTS_BYTES:
        raise RuntimeError(f"Descarga incompleta o corrupta en {downloaded_path}")

    size_mb = os.path.getsize(downloaded_path) / (1024 * 1024)
    print(f"[SegFormer] Descarga completada ({size_mb:.2f} MB): {downloaded_path}")
    return downloaded_path


if __name__ == "__main__":
    try:
        download_segformer_weights()
    except Exception as exc:
        print(f"[SegFormer] Error al descargar pesos: {exc}", file=sys.stderr)
        sys.exit(1)
