# Definition of Done (DoD) — Proteo AI

**Proyecto:** Proteo AI v1.1.0
**Equipo:** Baje de C++
**Asignatura:** Construcción de Software
**Tipo de documentación:** Reconstrucción retrospectiva

## 1. Objetivo

Establecer las condiciones mínimas y verificables para considerar terminado un Product Backlog Item (PBI) de Proteo AI.

Este documento complementa el Product Backlog y las historias de usuario. No reemplaza sus criterios de aceptación.

## 2. Definition of Done general

Un PBI se considera terminado cuando cumple las condiciones aplicables:

- DOD-01: La funcionalidad está implementada de acuerdo con el alcance descrito en el PBI.
- DOD-02: Se cumplen sus criterios de aceptación verificables.
- DOD-03: Las pruebas automatizadas relacionadas se ejecutan sin fallos.
- DOD-04: Se validan las entradas y se manejan los errores correspondientes.
- DOD-05: El código supera las comprobaciones de calidad configuradas: Flake8 sobre `src/` y `tests/` con longitud máxima de línea de 120 caracteres, y cobertura global del proyecto igual o superior al 60 %, según el umbral de CI.
- DOD-06: La documentación técnica relacionada está actualizada.
- DOD-07: Los cambios están integrados mediante el flujo de ramas y Pull Requests del proyecto, y su integración puede verificarse en Git.

Cuando una condición no sea aplicable, debe justificarse. Las pruebas manuales y las integraciones externas deben registrar su resultado, entorno y alcance.

## 3. Condiciones específicas por PBI

| PBI | Condiciones y evidencias específicas |
|---|---|
| PBI-01 | Página disponible, selección de modo y carga de imágenes funcionales. Validación de archivos y pruebas de interfaz. E2E de navegador pendiente. |
| PBI-02 | Modelo SegFormer-B0 disponible, procesamiento de fachada y generación de polilíneas. Verificar metadatos y resultado. La implementación contempla carga singleton y segura para hilos; falta una prueba automatizada que verifique la concurrencia. |
| PBI-03 | DXF, SVG y PNG generados y estructuralmente válidos; descarga segura. |
| PBI-04 | Preparación de imagen, envío de parámetros, validación de respuesta PNG y manejo de errores. Diferenciar pruebas mockeadas de integración real con ZeroGPU. |
| PBI-05 | Validación de archivos y parámetros, manejo de errores HTTP y protección de secretos. |
| PBI-06 | Comparador, zoom, desplazamiento, grilla e inversión disponibles. Verificación E2E de interacciones pendiente. |
| PBI-07 | Configuración Docker válida, contenedor saludable, endpoint `/health` operativo y comprobación de ambos modos. Evidencia disponible limitada al equipo de exposición. |
| PBI-08 | Suite automatizada, cobertura mínima del 60 %, Flake8 sin errores y CI operativo. Mantener identificadas las pruebas omitidas y las áreas sin cobertura. |

## 4. Evaluación retrospectiva de cumplimiento

| PBI | Evaluación | Justificación |
|---|---|---|
| PBI-01 | Parcial | Falta E2E en navegador real. |
| PBI-02 | Parcial | Falta evidencia automatizada que verifique la carga concurrente y segura del modelo. |
| PBI-03 | Cumplido | Se verifican la generación y estructura de los formatos y la descarga. La apertura externa en software CAD no se considera un criterio obligatorio documentado. |
| PBI-04 | Parcial | Suite mockeada; integración real con ZeroGPU omitida por defecto. |
| PBI-05 | Cumplido | Validadores y pruebas de manejo de errores disponibles. |
| PBI-06 | Parcial | Falta E2E de interacciones visuales. |
| PBI-07 | Cumplido con alcance limitado | Evidencia operativa del equipo de exposición, no de todas las máquinas. |
| PBI-08 | Parcial | Falta E2E y cobertura de `download_model.py`. |

## 5. Evidencias generales del proyecto

En la revisión documental se registraron:

- 86 pruebas ejecutadas: 85 aprobadas y 1 omitida.
- Cobertura global: 93 %.
- Flake8: 0 errores.
- Pruebas ATDD: 7 de 7 aprobadas.
- Integración mediante Pull Requests en GitHub.
- Docker ejecutado satisfactoriamente en el equipo de exposición.

Estos resultados son evidencias del estado revisado; no demuestran por sí solos que todos los PBIs cumplan el DoD.

## 6. Limitaciones

- La documentación de PBIs e historias fue reconstruida retrospectivamente.
- No se afirma que el equipo haya entrenado desde cero los modelos de IA integrados.
- Las pruebas mockeadas no sustituyen la integración real con servicios externos.
- No se dispone de evidencia de pruebas E2E en navegador real.
- La CI ejecuta Flake8 con longitud máxima de línea de 120 caracteres, cobertura con umbral mínimo del 60 % y validación de Docker Compose.
- La evidencia Docker no se generaliza a todas las computadoras del equipo.

## 7. Relación documental

- `PRODUCT_BACKLOG.md`
- `HISTORIAS_USUARIO_Y_CRITERIOS.md`
- `INFORME_EJECUCION_ATDD.md`
- `ATDD_ESCENARIOS_Y_CRITERIOS.md`
