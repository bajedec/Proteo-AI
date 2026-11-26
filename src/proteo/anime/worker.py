"""Proceso independiente para generar ilustraciones anime."""

import json
import os
import sys
import traceback

from src.proteo.anime.service import AnimeService


def main():
    try:
        solicitud = json.loads(sys.stdin.read())

        resultado = AnimeService().procesar_anime(
            contenido=bytes.fromhex(solicitud["image_hex"]),
            outputs_dir=solicitud["outputs_dir"],
            job_id=solicitud["job_id"],
            profile=solicitud.get("profile"),
            seed=solicitud.get("seed"),
            steps=solicitud.get("steps"),
            guidance_scale=solicitud.get("guidance_scale"),
            strength=solicitud.get("strength"),
            controlnet_scale=solicitud.get("controlnet_scale"),
        )

        print(json.dumps({"success": True, "result": resultado}), flush=True)

    except Exception as exc:
        print(
            json.dumps({
                "success": False,
                "error": str(exc),
                "error_type": type(exc).__name__,
            }),
            flush=True,
        )
        sys.exit(1)


if __name__ == "__main__":
    main()