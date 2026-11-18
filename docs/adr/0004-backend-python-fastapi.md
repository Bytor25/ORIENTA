# ADR-0004: Backend en Python 3.12 con FastAPI

- Estado: Propuesta (en uso: el repositorio ya tiene un backend FastAPI con pruebas)
- Fecha: 2026-11-18
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `ADR-0006`, `ADR-0010`, `ADR-0016`, `RNF-03`, `RNF-11`, criterios C5 y C7 de `contextualizacion.md` §7.3

## Contexto

- El backend debe cubrir una API REST, una ingesta MQTT, tareas en segundo plano, un simulador y el entrenamiento de modelos de aprendizaje automático.
- El repositorio ya contiene un backend FastAPI con `api/v1`, `services`, `schemas`, `providers` y pruebas (`pytest`, `httpx`).
- Un equipo de dos personas se beneficia de usar **un solo lenguaje** en todos los componentes.

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **A. Python 3.12 + FastAPI** | Un solo lenguaje para API, ingesta, simulador y ML (scikit-learn); Pydantic valida los mensajes; OpenAPI automático; soporte asíncrono; ya existe el prototipo | No trae tareas en segundo plano robustas (se resuelve en `ADR-0010`) |
| **B. Node.js (NestJS)** | Mismo lenguaje que el frontend | El aprendizaje automático y el simulador seguirían en Python; dos lenguajes en el backend |
| **C. Django** | Administración y autenticación incluidas | Más pesado; la ingesta asíncrona y la API de lecturas encajan peor |

## Decisión

**Python 3.12 con FastAPI**, SQLAlchemy 2 para el acceso a datos, Alembic para las migraciones y Pydantic para validar mensajes y respuestas. Herramientas de calidad: `ruff`, `mypy`, `pytest` y `pytest-asyncio`.

## Justificación y fuentes

1. **Criterio C5 y C7** de `contextualizacion.md` §7.3: bibliotecas de aprendizaje automático compatibles con la máquina de Oracle y conocimiento previo del equipo (el prototipo ya está escrito en FastAPI).
2. **Coste de cambio:** reescribir un backend que ya funciona consume horas que el cronograma no tiene (`cronograma_proyecto.md` §4).
3. **Documentación de FastAPI** sobre validación con Pydantic y soporte asíncrono; **scikit-learn** como biblioteca de referencia para regresión lineal y redes neuronales pequeñas (`ADR-0011`, pendiente).

## Consecuencias

**Positivas:** una sola base de código para API, ingesta, *worker* y simulador; contrato OpenAPI para generar los tipos del frontend.

**Negativas / pendientes**
- Hay que agregar SQLAlchemy y Alembic a las dependencias. El cliente MQTT es `paho-mqtt` con su propio hilo de red (ya agregado en F2.1, `backend/app/ingestion/`): se prefirió a una biblioteca asíncrona porque el desarrollo es en Windows, donde el bucle de eventos por defecto de `asyncio` no es compatible con ellas.
- La ingesta y el entrenamiento deben correr en procesos aparte (`ADR-0016`).
- El prototipo expone estados `online/offline/warning`; deben reemplazarse por los de `RN-15`.

## Aceptación

Pendiente de registrar en el acta del Release.
