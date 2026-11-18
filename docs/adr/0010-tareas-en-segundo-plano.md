# ADR-0010: Tareas en segundo plano con una cola sobre PostgreSQL

- Estado: Propuesta (validar en `SPK-05`)
- Fecha: 2026-11-18
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `ADR-0004`, `ADR-0006`, `ADR-0016`, `RNF-11`, `RQ-30`, `RQ-32`, `RQ-105`, `RG-02`

## Contexto

- Hay trabajo que no debe ejecutarse en la petición web: generación de archivos de descarga con avance y cancelación (V-05), entrenamientos de modelos (`RNF-11`), cálculo periódico de estados y desconexiones, y limpiezas (archivos vencidos, sesiones y mensajes rechazados).
- FastAPI no trae un sistema de tareas robusto.
- Cada servicio adicional consume memoria de la VM y mantenimiento de un equipo de dos personas.

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **A. Cola sobre PostgreSQL** (por ejemplo, *procrastinate*) y un proceso *worker* | Sin servicio extra; transaccional con la base; fácil de respaldar | Menos madura que las alternativas; rendimiento menor con volúmenes altos (no es el caso) |
| **B. Celery o Dramatiq con Redis** | Maduro y muy usado | Un servicio más (Redis) que operar y respaldar |
| **C. Proceso propio con *threads* o bucle asíncrono** | Mínimo | Sin reintentos ni persistencia de tareas; frágil |

## Decisión

**Opción A:** una cola de tareas sobre PostgreSQL y un proceso *worker* separado de la API y de la ingesta. Reglas: tareas **cancelables** mediante una bandera que el *worker* revisa (`RQ-32`); límite de tareas simultáneas y de memoria por entrenamiento (`RNF-11`, `RQ-105`); cola con límite para las exportaciones (`RQ-30`).

## Justificación y fuentes

1. **Simplicidad operativa:** un servicio menos que operar y respaldar para dos personas (principio 2 de `documento_fundacional.md` §2).
2. **Costo y memoria:** evita Redis en la VM de capa gratuita (`R-01`, `R-11`).
3. **Escala del problema:** el volumen de tareas (exportaciones y entrenamientos que decide una persona) es bajo; una cola sobre la base es suficiente.

## Consecuencias

**Positivas:** una sola base que respaldar; las tareas persisten ante un reinicio.

**Negativas / pendientes**
- Biblioteca menos conocida; **validar en `SPK-05`** la cancelación, los límites y la recuperación tras reinicio.
- **Plan alterno:** Celery o Dramatiq con Redis.

## Aceptación

Pendiente de registrar en el acta del Release.
