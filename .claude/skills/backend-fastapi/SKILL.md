---
name: backend-fastapi
description: Patrones de FastAPI, Pydantic v2, SQLAlchemy 2, Alembic y TimescaleDB del proyecto. Usar al crear o revisar endpoints, modelos, consultas, migraciones o ingesta.
user-invocable: false
---

# Backend

Si el proyecto tiene instalada la skill oficial de FastAPI (`uvx library-skills`), sus indicaciones por versión prevalecen sobre las de este archivo. Versiones verificadas: `docs/ai/stack.md`.

## Estructura

Organiza por dominio, no por tipo de archivo:

    backend/app/
      core/            configuración, base de datos, seguridad, errores
      estaciones/      router.py, schemas.py, models.py, service.py, repository.py
      mediciones/
      alertas/

El router traduce HTTP, el servicio decide y el repositorio consulta. Omite una capa si solo reenvía llamadas.

## FastAPI y Pydantic

- Dependencias con `Annotated[T, Depends(...)]`. Recursos compartidos en `lifespan`, no en eventos de inicio.
- Esquemas separados para entrada, salida y persistencia. La entrada usa `extra="forbid"`; la salida declara su tipo para no filtrar campos.
- `async def` solo si todo lo que espera es asíncrono. Una llamada bloqueante en `async def` detiene a todos los clientes; para código síncrono usa `def`.
- Configuración con `pydantic-settings`; secretos como `SecretStr`. La aplicación debe fallar al iniciar si falta uno.
- Errores con formato uniforme (RFC 9457) y un identificador de petición. Nunca devuelvas trazas.
- Toda lista tiene paginación y límite máximo. Las series temporales exigen rango de fechas.
- `BackgroundTasks` no sobrevive a un reinicio: no lo uses para trabajo que no se puede perder.

## Datos

- SQLAlchemy 2 con `Mapped`, `select()` y una sesión por petición. La transacción la delimita el servicio.
- Declara las cargas relacionadas con `selectinload` o `joinedload`; evita consultas en bucle.
- En TimescaleDB, la clave única de una hypertable debe incluir la columna de partición temporal.
- Columnas de tiempo siempre `timestamptz`; en Python, `datetime` con zona.
- Migraciones compatibles con la versión anterior: agregar, migrar datos, cambiar el código y retirar en otro despliegue. Revisa a mano lo que Alembic genera, en especial índices de hypertables.

## Ingesta

- Autentica a cada estación por separado. El identificador del mensaje debe coincidir con la credencial.
- Inserta por lotes con `ON CONFLICT DO NOTHING` sobre la clave natural.
- Limita el tamaño del cuerpo, la cantidad de lecturas y el desfase de la hora aceptado.
- Rechaza la lectura inválida sin perder las válidas del mismo mensaje; registra el motivo y cuéntalo en una métrica.
- Evalúa alertas después de confirmar la escritura. Una alerta fallida no debe bloquear la ingesta.

## Seguridad

- Comprueba permisos sobre el objeto, no solo que haya sesión: `estacion_id` válido no significa permitido.
- Usa una librería mantenida para contraseñas (Argon2) y tokens. Fija algoritmo, emisor, audiencia y expiración.
- CORS con orígenes explícitos. Límite de peticiones en autenticación e ingesta.
- Nada de SQL concatenado. En filtros y ordenamientos dinámicos usa una lista permitida de columnas.

## Antes de terminar

`ruff check .` y `ruff format --check .` desde la raíz, y `python -m pytest -q` desde `backend/`, sobre lo afectado. (Pyright aún no está configurado.)
