# Backend de Monitoreo Ambiental UCO

API FastAPI desacoplada de la fuente IoT mediante `SensorDataProvider`.

## Endpoints

- `GET /health`
- `GET /api/v1/stations`
- `GET /api/v1/stations/{station_id}`
- `GET /api/v1/stations/{station_id}/latest`
- `GET /api/v1/stations/{station_id}/measurements?range=24h|7d|30d`
- `GET /api/v1/dashboard/summary`
- `GET /api/v1/alerts`

Instala `requirements.txt`, copia `.env.example` a `.env` y ejecuta desde esta
carpeta:

```powershell
uvicorn app.main:app --reload
```

## Ingesta MQTT (F2.1)

`app/ingestion/` conecta la plataforma al bróker (TLS, credenciales por variables
de entorno `MQTT_*`, reconexión y nueva suscripción automáticas). Para probarla
con el simulador, configure `MQTT_HOST` (y `MQTT_USE_TLS=false` si el bróker es
local) y ejecute desde esta carpeta:

```powershell
python -m app.ingestion
```

Cada mensaje se valida (estructura, estación registrada y escuchada, sensores
asignados, marca de tiempo, valores) y se almacena (F2.2); un monitor detecta
las estaciones que dejan de enviar. Con `DATABASE_URL` usa la base de datos
(antes: `alembic upgrade head` desde esta carpeta); sin ella usa un almacén **en
memoria** con `est-001` a `est-005`, solo para probar con el simulador. Detalle,
decisiones y pendientes: `docs/arquitectura/f2_2_recepcion_validacion.md`. El
contrato está en `docs/arquitectura/contrato_mqtt.md` y el simulador en
`simulator/`.

## Administración de estaciones y acceso (F2.3)

Requiere `DATABASE_URL`. Aplicar las migraciones y crear el primer administrador
(la contraseña se pide por consola; no hay una por defecto):

```powershell
alembic upgrade head
python -m app.auth.create_admin --name "Nombre Apellido" --email persona@ejemplo.org
```

`/api/v1/auth/*` (inicio y cierre de sesión) y `/api/v1/admin/*` (estaciones y
geocodificación) exigen una sesión de administrador **en el servidor**; las
acciones que cambian datos exigen además el encabezado `X-Requested-With`. En
desarrollo con `http` use `SESSION_COOKIE_SECURE=false`. Detalle, decisiones y
pendientes: `docs/arquitectura/f2_3_administracion_estaciones.md`.

## Catálogo, credenciales y formatos (F2.4 y F2.5)

* `/api/v1/admin/sensors` y `/admin/stations/{id}/sensors`: catálogo de sensores y
  asignación a estaciones. `/api/v1/catalog/variables` es público (filtros).
* `/api/v1/admin/formats/*` y `PUT /admin/stations/{id}/format`: formato del mensaje
  MQTT por estación, con prueba previa y versiones.
* `POST /api/v1/admin/stations/{id}/credentials/regenerate`: regenerar credenciales.
* `BROKER_ADMIN=local` (por defecto) **no se comunica con ningún bróker**: las estaciones
  creadas no pueden publicar. `BROKER_ADMIN=dynsec` usa Mosquitto con *dynamic security*
  (guía sin probar en `infra/mosquitto/README.md`).

Detalle y pendientes: `docs/arquitectura/f2_4_catalogo_y_asignacion.md` y
`docs/arquitectura/f2_5_credenciales_y_formatos.md`.

## Estados, alertas y configuración (F2.6)

* `/api/v1/admin/alerts` (lista, filtros, contador, marca de vista y detalle) y
  `/api/v1/admin/thresholds` y `/admin/settings` (umbrales y parámetros).
* Sin umbrales definidos **no hay alertas por umbral**: defínalos con
  `PUT /api/v1/admin/thresholds/{variable}`.
* `GET /api/v1/config/refresh` (público) da el intervalo de actualización de la interfaz.

Detalle y pendientes: `docs/arquitectura/f2_6_estados_y_alertas.md`.

## Estaciones eliminadas (F2.7)

`GET /api/v1/admin/stations/deleted` lista las estaciones eliminadas con fecha, administrador
y motivo. Detalle: `docs/arquitectura/f2_7_estaciones_eliminadas.md`.

Los routers solo manejan HTTP; los servicios contienen la lógica de aplicación
y los providers aíslan la procedencia de los datos. Ejecuta pruebas con `pytest`.

## Calidad y pruebas

Antes de abrir un PR: `python scripts/ci_local.py` (desde la raíz) ejecuta los mismos pasos del pipeline
(secretos, Ruff, migraciones, pruebas con cobertura, simulador y frontend). Detalle y configuración de
Azure DevOps en `docs/gestion/integracion_continua.md`. Dependencias de desarrollo:
`pip install -r backend/requirements-dev.txt`.
