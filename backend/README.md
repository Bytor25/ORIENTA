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

Los routers solo manejan HTTP; los servicios contienen la lógica de aplicación
y los providers aíslan la procedencia de los datos. Ejecuta pruebas con `pytest`.
