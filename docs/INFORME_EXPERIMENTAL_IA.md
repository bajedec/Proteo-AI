# Informe Experimental y Evaluación de IA — Proteo AI

**Proyecto:** Proteo AI (`v1.1.0`) — **Equipo:** Baje de C++  
**Asignatura:** Construcción de Software — Universidad Continental  
**Criterio evaluado:** Criterio f — Experimentación y evaluación de modelos de Inteligencia Artificial  
**Fecha de elaboración / auditoría:** 03/12/2026

---

## 1. Objetivo del experimento

Evaluar de manera reproducible el comportamiento funcional, la estabilidad operativa, los tiempos de ejecución, la densidad vectorial (polilíneas) y la validez estructural de las exportaciones (`.PNG`, `.DXF` y `.SVG`) del **Modo Planos** de Proteo AI sobre un lote de **168 fotografías de fachadas**.

---

## 2. Alcance y metodología

El experimento se ejecutó mediante el evaluador [`herramientas/evaluar_fachadas.py`](../herramientas/evaluar_fachadas.py), invocando directamente la función `src.proteo.planos.service.procesar_plano` en modo secuencial sobre todas las imágenes compatibles de [`tests/experimentos/fachadas/`](../tests/experimentos/fachadas/).

### Qué mide realmente `herramientas/evaluar_fachadas.py`
1. **Resolución original** (`ancho_original`, `alto_original`) leída con Pillow antes de procesar.
2. **Tiempo total por imagen (`tiempo_segundos`):** medido con `time.perf_counter()` alrededor de `procesar_plano` (incluye lectura de bytes, guardado de `input_*`, inferencia SegFormer-B0, OpenCV/Canny, vectorización RDP, escritura de `.PNG`, `.DXF` y `.SVG`).
3. **Cantidad de polilíneas (`polilineas`):** número de entidades cerradas exportadas al archivo DXF tras filtrar contornos `< 5.0` px y aplicar `cv2.approxPolyDP`.
4. **Validez estructural de los tres artefactos (`validar_salidas`):**
   - `.PNG`: apertura y verificación binaria con `PIL.Image.verify()`.
   - `.DXF`: lectura e interpretación de sintaxis CAD con `ezdxf.readfile()`.
   - `.SVG`: análisis XML bien formado con `xml.etree.ElementTree.parse()`.

> **Alcance explícito de la evaluación:** El **100 %** reportado mide **éxito funcional de procesamiento y validez estructural de archivos generados**. El evaluador **no** calcula métricas de precisión semántica o calidad geométrica (IoU, F1-score, SSIM, FID ni exactitud métrica frente a planos reales anotados). Además, este lote experimental evalúa exclusivamente el **Modo Planos**; el **Modo Anime** remoto no forma parte de estas 168 ejecuciones.

---

## 3. Descripción del modelo preentrenado

> **Aclaración académica obligatoria:** El equipo **no entrenó** el modelo desde cero ni realizó procesos de *fine-tuning*. El equipo integró el modelo preentrenado publicado por **Marco Corbetta** y desarrolló la lógica de preprocesamiento, fusión híbrida con OpenCV, vectorización CAD y evaluación por lotes.

- **Modelo integrado:** [`Marco333/segformer-b0-facade-cmp`](https://huggingface.co/Marco333/segformer-b0-facade-cmp) (`SegformerForSemanticSegmentation`).
- **Arquitectura base:** SegFormer-B0 (NVIDIA, preentrenado originalmente en ADE20K, ~3.7M parámetros, pesos `model.safetensors` de ~14.2 MB, entrada del procesador `512 × 512`).
- **Dataset de afinamiento reportado por el autor del modelo:** *CMP Facade Database* (`Xpitfire/cmp_facade`, 378 imágenes de entrenamiento y 114 de validación de fachadas rectificadas).
- **Clases semánticas (6):** `0: background`, `1: facade_wall`, `2: window`, `3: door`, `4: balcony`, `5: vegetation_occluder`.

### Separación estricta de métricas: autor del modelo vs. equipo Proteo AI

| Origen | Naturaleza de la métrica | Valores | Observación |
|---|---|---|---|
| **Autor del modelo (`Marco333/segformer-b0-facade-cmp/README.md`)** | Métricas de segmentación sobre validación CMP (114 imágenes rectificadas) | Mean IoU: `0.4856` (`facade_wall`: `0.867`, `window`: `0.410`, `door`: `0.460`, `balcony`: `0.230`, `background`: `0.467`) | **No son resultados propios del equipo Proteo AI**; corresponden al entrenamiento original del autor |
| **Equipo Proteo AI (`resultados.csv`, 168 fachadas)** | Métricas de desempeño funcional, tiempos, densidad vectorial y validez estructural | `168/168` OK (`100 %`), `504` salidas válidas, promedio `0.124 s` (`0.088 s` mediana), `3,978` polilíneas (`23.68`/imagen) | Mediciones reales ejecutadas sobre el pipeline completo de Proteo AI |

---

## 4. Arquitectura del pipeline de procesamiento

Cada imagen en [`src/proteo/planos/service.py`](../src/proteo/planos/service.py) atraviesa estas etapas:

```mermaid
flowchart LR
    IN["Fotografía (.png/.jpg)"] --> DEC["cv2.imdecode (BGR)"]
    DEC --> RES["redimensionar_imagen\n(lado mayor <= 768 px)"]
    RES --> SEG["segmentar_fachada\nSegFormer-B0 (512x512 -> tamaño imagen)\nCUDA si disponible -> retorno a CPU"]
    RES --> CAN["extraer_bordes\nGrises + bilateralFilter + Canny (50, 150)"]
    SEG --> COMB["combinar_bordes_semanticos\nClases (1,2,3,4) + transiciones + cierre 2x2"]
    CAN --> COMB
    COMB --> PNG["boceto_{job_id}.png\n(cv2.bitwise_not)"]
    COMB --> DXF["generar_dxf\nfindContours + approxPolyDP (e=1.2)\nDXF R2010 capa PROTEO_TRAZOS"]
    DXF --> SVG["generar_svg\nPolígonos SVG (stroke-width=1.5)"]
```

---

## 5. Características del conjunto de fotografías

- **Ubicación:** [`tests/experimentos/fachadas/`](../tests/experimentos/fachadas/) (168 archivos planos sin subdirectorios).
- **Distribución por formato y resolución:**
  - **`.png` (`138` imágenes, `82.14 %`):** todas con resolución **`64 × 64` píxeles**.
  - **`.jpg` (`30` imágenes, `17.86 %`):** todas con resolución **`640 × 640` píxeles**.
- **Rango de resoluciones:** mínimo **`64 × 64` px**, máximo **`640 × 640` px** (ninguna imagen superó el límite `MAX_DIMENSION = 768`, por lo que `redimensionar_imagen` preservó la resolución original en todo el lote).

---

## 6. Entorno de hardware y software

Verificación directa ejecutada en `.venv` y `nvidia-smi` el **03/12/2026**:

| Componente | Versión / Especificación verificada |
|---|---|
| **Python** | `3.12.10` (entorno `.venv`) |
| **PyTorch** | `2.11.0+cu128` (`torch.cuda.is_available() == True`, CUDA build `12.8`) |
| **Transformers** | `4.57.6` |
| **OpenCV (`opencv-python-headless`)** | `5.1.0` |
| **`ezdxf`** | `1.4.5` |
| **Pillow (`PIL`)** | `13.0.0` |
| **GPU detectada** | `NVIDIA GeForce GTX 1650` (`4096 MiB` VRAM) |
| **Driver NVIDIA / CUDA controlador** | Driver `581.83` / CUDA indicada por `nvidia-smi`: `13.0` |

### Verificación de dispositivo de inferencia (CUDA vs. CPU)
- En [`src/proteo/planos/service.py`](../src/proteo/planos/service.py#L12) (`MODEL_DEVICE_PREFERENCE = "cuda"`), `segmentar_fachada` selecciona `torch.device("cuda" if torch.cuda.is_available() else "cpu")`, mueve el modelo a ese dispositivo para el pase *forward* y lo devuelve a `"cpu"` en el bloque `finally` vaciando la caché CUDA.
- En el entorno `.venv` de esta estación de trabajo, `torch.cuda.is_available()` devuelve **`True`** (`NVIDIA GeForce GTX 1650`), y tanto el perfil de latencia cálida (`0.088 s` mediana) como la pila instalada (`2.11.0+cu128`) son consistentes con inferencia en GPU.
- **Precisión documental:** el archivo [`resultados.csv`](../tests/experimentos/resultados_lote/resultados.csv) generado por `evaluar_fachadas.py` **no almacena una columna `device` por fila**, por lo que el dispositivo por fila no quedó registrado explícitamente en el CSV. Asimismo, dentro del contenedor **Docker** (`Dockerfile`), se instala **PyTorch CPU**, por lo que en Docker la misma función `segmentar_fachada` ejecuta sobre `cpu`.

---

## 7. Tabla consolidada de resultados (`resultados.csv`)

Auditoria directa sobre las **168 filas** de [`tests/experimentos/resultados_lote/resultados.csv`](../tests/experimentos/resultados_lote/resultados.csv) (**0 filas duplicadas**, **168 nombres de archivo únicos**):

| Indicador | Valor verificado |
|---|---|
| **Total de fotografías procesadas** | `168` |
| **Procesamientos exitosos (`estado=OK`)** | `168` (`100 %` éxito funcional) |
| **Procesamientos fallidos (`estado=ERROR`)** | `0` |
| **Imágenes `.png` / `.jpg`** | `138` `.png` / `30` `.jpg` |
| **Resolución mínima / máxima** | `64 × 64` px / `640 × 640` px |
| **Archivos `.PNG` generados y validados** | `168` (`boceto_*.png`) |
| **Archivos `.DXF` generados y validados** | `168` (`plano_*.dxf`) |
| **Archivos `.SVG` generados y validados** | `168` (`vector_*.svg`) |
| **Total de archivos de salida válidos** | `504` (`+ 168` copias `input_*` guardadas por `procesar_plano`) |
| **Tiempo acumulado (168 imágenes)** | `20.876 s` |
| **Tiempo promedio (incluyendo carga inicial)** | `0.124 s` |
| **Tiempo mediana (168 imágenes)** | `0.088 s` |
| **Tiempo mínimo / máximo** | `0.078 s` / `5.3 s` (primera imagen: carga en frío) |
| **Tiempo promedio en régimen caliente (167 restantes)** | `0.093 s` (mediana `0.088 s`) |
| **Polilíneas totales generadas** | `3,978` |
| **Promedio / mediana de polilíneas por imagen** | `23.68` / `17.0` (mínimo `8`, máximo `213`) |

### Desglose por subgrupo (formato y resolución)

| Subgrupo | Cantidad | Polilíneas (prom. / mín. – máx.) | Tiempo prom. (s) | Mediana (s) |
|---|---:|---|---:|---:|
| **`.png` (`64 × 64` px)** | `138` | `17.21` (`8 – 38`) | `0.126` *(incluye `5.3 s` de fila 1)* | `0.087` |
| **`.jpg` (`640 × 640` px)** | `30` | `53.43` (`15 – 213`) | `0.116` | `0.111` |

---

## 8. Análisis del tiempo de procesamiento

1. **Carga inicial en frío vs. régimen habitual:** la fila 1 (`1.png`, `64 × 64`) registró **`5.3 s`** porque incluyó la carga única desde disco del modelo `SegFormer-B0` y su procesador (`_cargar_modelo()` con patrón singleton) más la inicialización del contexto CUDA. A partir de la fila 2 (`167` imágenes en régimen caliente), el tiempo cae drásticamente a un promedio de **`0.093 s`** y una mediana de **`0.088 s`** (rango `0.078 s – 0.163 s` aproximadamente alrededor de la mediana).
2. **Impacto de la resolución en la latencia:** las imágenes de `640 × 640` px presentan una mediana apenas `0.024 s` superior a las de `64 × 64` px (`0.111 s` frente a `0.087 s`), ya que `SegFormerImageProcessor` normaliza la entrada a `512 × 512` y la diferencia responde principalmente al filtrado bilateral, Canny y vectorización sobre un lienzo mayor.
3. **Condición de validez:** estos tiempos son mediciones puntuales en la estación con `GTX 1650` y almacenamiento local; **no deben interpretarse como una garantía universal de rendimiento** en CPU pura o en otros equipos.

---

## 9. Análisis de las polilíneas

- Se generaron **`3,978` polilíneas** en total (`23.68` de promedio, `17.0` de mediana, mínimo `8` y máximo `213`).
- La diferencia entre resoluciones es marcada: en `64 × 64` px se obtuvieron en promedio **`17.21` polilíneas** (máximo `38`), mientras que en `640 × 640` px el promedio ascendió a **`53.43` polilíneas** (hasta `213`). Esto muestra cómo las imágenes de mayor detalle preservan más contornos internos (marcos de ventanas, molduras y divisiones) tras el algoritmo de Douglas-Peucker (`ε = 1.2`).
- El número de polilíneas refleja **complejidad/fragmentación de contornos extraídos**, no exactitud arquitectónica.

---

## 10. Validación de los formatos PNG, DXF y SVG

Cada una de las 168 ejecuciones verificó los tres formatos de salida en [`tests/experimentos/resultados_lote/`](../tests/experimentos/resultados_lote/):
- **168 `.PNG` (`boceto_*.png`):** superaron `PIL.Image.verify()`, confirmando cabecera y flujo de imagen sin corrupción.
- **168 `.DXF` (`plano_*.dxf`):** superaron `ezdxf.readfile()`, confirmando estructura CAD válida (`AC1024` / `R2010`, capa `PROTEO_TRAZOS`, entidades `LWPOLYLINE`).
- **168 `.SVG` (`vector_*.svg`):** superaron `xml.etree.ElementTree.parse()`, confirmando XML bien formado con elementos `<polygon>`.
- **Total consolidado:** `504` archivos exportados validados con `0` errores.

---

## 11. Limitaciones metodológicas

1. **Ausencia de métricas semánticas o geométricas propias:** el conjunto de 168 fachadas no cuenta con máscaras *ground truth* ni planos CAD de referencia, por lo que no se midieron IoU, F1, SSIM, Hausdorff ni tolerancia dimensional.
2. **Predominio de baja resolución (`64 × 64` px):** 138 de las 168 imágenes son miniaturas de `64 × 64` px que se reescalan a `512 × 512` antes de inferir, limitando la representatividad frente a fotografías arquitectónicas reales de alta resolución.
3. **Sin columna de dispositivo en el CSV:** `resultados.csv` no registra si cada inferencia usó `cuda` o `cpu`, aunque la configuración verificada del entorno `.venv` tiene CUDA disponible (`GTX 1650`).
4. **Cobertura del Modo Anime:** este experimento evalúa únicamente el pipeline local `SegFormer-B0` + OpenCV + DXF/SVG; no evalúa por lotes el Space remoto de Anime (`per58t/proteo-anime-api`) para no consumir cuota compartida ZeroGPU.

---

## 12. Conclusiones

1. El pipeline local **Modo Planos** demostró **estabilidad operativa del 100 %** sobre 168 fotografías reales (`0` fallos, `504` artefactos `.PNG`/`.DXF`/`.SVG` válidos y verificables).
2. La arquitectura singleton de `SegFormer-B0` amortiza la carga inicial (`5.3 s` en la primera imagen) manteniendo un régimen cálido de **`0.088 s` de mediana** en la estación evaluada.
3. Se documenta con rigor académico la frontera entre lo comprobado por el equipo (estabilidad, latencia, densidad vectorial y validez de formatos) y las métricas de segmentación publicadas por el autor del modelo (`mIoU = 0.4856`), evitando sobreafirmar exactitud arquitectónica.

---

## 13. Instrucciones para reproducir el experimento

```powershell
# Desde D:\Proyectos\Proteo-AI usando el entorno principal .venv
.venv\Scripts\python.exe herramientas/evaluar_fachadas.py

# Para una prueba rápida con las primeras 5 imágenes:
.venv\Scripts\python.exe herramientas/evaluar_fachadas.py --limit 5
```

---

## 14. Referencias a archivos de evidencia

- Evaluador por lotes: [`herramientas/evaluar_fachadas.py`](../herramientas/evaluar_fachadas.py)
- Servicio evaluado: [`src/proteo/planos/service.py`](../src/proteo/planos/service.py)
- Dataset de entrada (168 imágenes): [`tests/experimentos/fachadas/`](../tests/experimentos/fachadas/)
- Documentación del dataset: [`tests/experimentos/README.md`](../tests/experimentos/README.md)
- Registro CSV completo (168 filas): [`tests/experimentos/resultados_lote/resultados.csv`](../tests/experimentos/resultados_lote/resultados.csv)
- Tarjeta original del modelo preentrenado: [`src/proteo/planos/checkpoints/segformer-b0-facade-cmp/README.md`](../src/proteo/planos/checkpoints/segformer-b0-facade-cmp/README.md)
