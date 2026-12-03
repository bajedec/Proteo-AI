# Conjunto Experimental de Fachadas — Proteo AI

Este directorio contiene las fotografías de prueba y los artefactos de salida empleados en la evaluación experimental por lotes del **Modo Planos** (`SegFormer-B0` + OpenCV + `ezdxf`).

---

## 1. Descripción del conjunto de fotografías

- **Total de imágenes:** `168` fotografías de fachadas.
- **Formatos presentes:**
  - `.png`: `138` archivos (`82.14 %`).
  - `.jpg`: `30` archivos (`17.86 %`).
- **Resoluciones:**
  - `64 × 64` píxeles: `138` imágenes (archivos `.png`).
  - `640 × 640` píxeles: `30` imágenes (archivos `.jpg`).
  - Rango observado: mínimo **`64 × 64` px**, máximo **`640 × 640` px**.

---

## 2. Organización de directorios

```text
tests/experimentos/
├── README.md                                  # Documentación del conjunto y reproducibilidad
├── fachadas/                                  # 168 fotografías de entrada (.png y .jpg)
└── resultados_lote/
    ├── resultados.csv                         # Registro consolidado (168 filas, sin duplicados)
    ├── input_<id>.{png,jpg}                   # 168 copias de entrada guardadas por procesar_plano
    ├── boceto_<id>.png                        # 168 bocetos raster generados y validados
    ├── plano_<id>.dxf                         # 168 planos CAD R2010 generados y validados
    └── vector_<id>.svg                        # 168 vectores SVG generados y validados
```

---

## 3. Cómo ejecutar el evaluador

El script [`herramientas/evaluar_fachadas.py`](../../herramientas/evaluar_fachadas.py) procesa secuencialmente las imágenes de `tests/experimentos/fachadas/` llamando directamente a `src.proteo.planos.service.procesar_plano` y valida la integridad estructural de cada `.PNG`, `.DXF` y `.SVG` generado.

Desde la raíz del repositorio (`D:\Proyectos\Proteo-AI`) con el entorno `.venv` activo:

```powershell
# Ejecutar evaluación completa sobre las 168 imágenes
.venv\Scripts\python.exe herramientas/evaluar_fachadas.py

# Ejecutar una prueba parcial acotada (ejemplo: primeras 10 imágenes)
.venv\Scripts\python.exe herramientas/evaluar_fachadas.py --limit 10
```

> **Nota:** Antes de ejecutar el evaluador, los pesos `model.safetensors` de `SegFormer-B0` deben estar presentes en `src/proteo/planos/checkpoints/segformer-b0-facade-cmp/` (descargables mediante `python -m src.proteo.planos.download_model`).

---

## 4. Consulta de resultados

- **Tabla de métricas por imagen:** [`tests/experimentos/resultados_lote/resultados.csv`](resultados_lote/resultados.csv) (`archivo`, `formato`, `ancho_original`, `alto_original`, `tiempo_segundos`, `polilineas`, `png_valido`, `dxf_valido`, `svg_valido`, `estado`, `error`).
- **Análisis completo del experimento:** [`docs/INFORME_EXPERIMENTAL_IA.md`](../../docs/INFORME_EXPERIMENTAL_IA.md).

---

## 5. Limitaciones y condiciones de reproducibilidad

1. **Qué mide el evaluador:** verifica éxito funcional de ejecución, tiempo por imagen (incluyendo escritura a disco y vectorización), conteo de polilíneas y validez estructural de lectura de `.PNG` (`PIL.Image.verify()`), `.DXF` (`ezdxf.readfile()`) y `.SVG` (`xml.etree.ElementTree.parse()`). **No** calcula métricas semánticas o geométricas como IoU, F1, SSIM ni exactitud métrica de planos.
2. **Sensibilidad al hardware y carga en frío:** la primera imagen procesada incluye la carga de `SegFormer-B0` en memoria (`5.3 s` en el registro observado). Los tiempos varían según si PyTorch ejecuta en GPU CUDA (`nvidia` local) o únicamente en CPU (como en el contenedor Docker).
3. **Resolución del conjunto:** 138 imágenes tienen resolución baja (`64 × 64` px), escaladas a `512 × 512` por el procesador de SegFormer, lo cual restringe el nivel de detalle geométrico frente a fachadas de alta resolución.
4. **Control de versiones:** este conjunto experimental se mantiene local sin añadir las 168 fotografías ni los 672 archivos generados en `resultados_lote/` al historial Git para no sobrecargar el repositorio.
