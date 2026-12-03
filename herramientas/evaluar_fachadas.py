
import argparse
import csv
import time
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image
import ezdxf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.proteo.planos.service import procesar_plano

INPUT_DIR = ROOT / "tests" / "experimentos" / "fachadas"
OUTPUT_DIR = ROOT / "tests" / "experimentos" / "resultados_lote"
CSV_PATH = OUTPUT_DIR / "resultados.csv"

EXTENSIONS = {".jpg", ".jpeg", ".png"}

FIELDS = [
    "archivo",
    "formato",
    "ancho_original",
    "alto_original",
    "tiempo_segundos",
    "polilineas",
    "png_valido",
    "dxf_valido",
    "svg_valido",
    "estado",
    "error",
]


def validar_salidas(output_dir, result):
    png = output_dir / result["png_filename"]
    dxf = output_dir / result["dxf_filename"]
    svg = output_dir / result["svg_filename"]

    with Image.open(png) as image:
        image.verify()

    ezdxf.readfile(dxf)
    ET.parse(svg)

    return True, True, True


def guardar_csv(rows):
    with CSV_PATH.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Número máximo de imágenes. 0 procesa todas.",
    )
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    images = sorted(
        path for path in INPUT_DIR.rglob("*")
        if path.is_file() and path.suffix.lower() in EXTENSIONS
    )

    if args.limit > 0:
        images = images[:args.limit]

    if not images:
        raise SystemExit("No se encontraron fotografías compatibles.")

    print(f"Fotografías seleccionadas: {len(images)}")
    print("Iniciando evaluación secuencial...\n")

    rows = []

    for index, image_path in enumerate(images, start=1):
        row = {
            "archivo": str(image_path.relative_to(INPUT_DIR)),
            "formato": image_path.suffix.lower(),
            "ancho_original": "",
            "alto_original": "",
            "tiempo_segundos": "",
            "polilineas": "",
            "png_valido": False,
            "dxf_valido": False,
            "svg_valido": False,
            "estado": "ERROR",
            "error": "",
        }

        try:
            with Image.open(image_path) as image:
                row["ancho_original"], row["alto_original"] = image.size

            job_id = f"{index:03d}_{image_path.stem}"

            start = time.perf_counter()

            result = procesar_plano(
                contenido=image_path.read_bytes(),
                extension=image_path.suffix.lower(),
                outputs_dir=str(OUTPUT_DIR),
                job_id=job_id,
            )

            row["tiempo_segundos"] = round(
                time.perf_counter() - start, 3
            )
            row["polilineas"] = result["polylines"]

            png_ok, dxf_ok, svg_ok = validar_salidas(
                OUTPUT_DIR, result
            )

            row["png_valido"] = png_ok
            row["dxf_valido"] = dxf_ok
            row["svg_valido"] = svg_ok
            row["estado"] = "OK"

        except Exception as exc:
            row["error"] = f"{type(exc).__name__}: {exc}"[:500]

        rows.append(row)
        guardar_csv(rows)

        print(
            f"[{index}/{len(images)}] "
            f"{row['archivo']} | "
            f"{row['estado']} | "
            f"Tiempo: {row['tiempo_segundos']} s | "
            f"Polilíneas: {row['polilineas']}"
        )

    successful = sum(row["estado"] == "OK" for row in rows)
    failed = len(rows) - successful

    print("\n===== RESUMEN EXPERIMENTAL =====")
    print(f"Total procesado: {len(rows)}")
    print(f"Correctos: {successful}")
    print(f"Fallidos: {failed}")
    print(f"CSV: {CSV_PATH}")
    print(f"Salidas: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
