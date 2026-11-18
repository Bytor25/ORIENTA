# ADR-0022: Las descargas corren en un hilo del servidor mientras llega el *worker* (desvío temporal de ADR-0010)

- Estado: Propuesta (temporal; se revisa con `SPK-05`)
- Fecha: 2026-11-19
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `ADR-0010`, `ADR-0016`, `SPK-05`, `RQ-30`, `RQ-32`, `RNF-10`, F3.3, HU-3.3.1 a 3.3.3

## Contexto

El `ADR-0010` decidió una cola de tareas sobre PostgreSQL con un **proceso *worker* separado**, a validar en `SPK-05` (biblioteca poco conocida, cancelación, límites y recuperación tras reinicio). La generación de archivos de descarga (F3.3) se necesitaba antes de ese spike, y el spike depende de una base PostgreSQL real que todavía no hay (Docker sin instalar).

## Opciones consideradas

| Opción | Resumen |
|--------|---------|
| A. Esperar a `SPK-05` y a un *worker* | Sin riesgo de desvío; la descarga queda sin hacer hasta entonces |
| **B. Estado persistente en la base + ejecución en un hilo del servidor** | Cumple los requisitos de F3.3 ya; la lógica queda separada del lanzador para pasarla a un *worker* |
| C. Generar el archivo dentro de la petición HTTP | Sin estado ni cancelación; no sirve para archivos grandes |

## Decisión

**Opción B, de forma temporal.** Cada generación es una fila de la tabla `descarga` (estado, avance, bandera de cancelación, archivo, vencimiento), y la ejecuta un hilo del proceso de la API. El generador (`FileGenerator`) **no conoce al hilo**: recibe el identificador de la tarea, de modo que un *worker* aparte lo puede invocar sin cambiar su lógica. Cumple lo esencial del `ADR-0010`: tareas **persistentes**, **cancelables** con una bandera que se revisa por lotes, y limitadas (una activa por persona, máximos de rango y de filas).

## Justificación y fuentes

1. **Lo ya persistente es lo difícil:** el estado, la cancelación y la retención de 12 horas viven en la base, igual que en el diseño del `ADR-0010`.
2. **Sin dependencias nuevas** ni un servicio más que operar (`ADR-0016`).
3. **Reversible:** cambiar a un *worker* es cambiar quién llama a `FileGenerator.run`.

## Consecuencias

**Positivas:** F3.3 funciona hoy, con pruebas (35).

**Negativas / pendientes**
- **Si la API se reinicia mientras genera, la tarea se pierde** (queda como *Error* al arrancar, con un mensaje claro) en lugar de reanudarse.
- La generación compite por CPU y memoria con la API.
- Con varias réplicas de la API habría que cuidar que una sola tome cada tarea.
- La **Épica 4** (entrenamiento de modelos) sí necesitará el *worker* del `ADR-0010`, con límites de memoria (`RNF-11`).
- Ejecutar `SPK-05` y, según su resultado, retirar este desvío.

## Aceptación

Pendiente de registrar en el acta del Release.
