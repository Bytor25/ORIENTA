"""Consulta pública sin sesión (F3.1 y F3.2). Solo lectura; nunca muestra estaciones ocultas
ni eliminadas (RN-39)."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import PublicServiceDep
from app.public.repository import StationView
from app.schemas.public import (
    PublicAlertOut,
    PublicSensorCatalogOut,
    PublicSensorOut,
    PublicStationOut,
    PublicValueOut,
    PublicVariableOut,
    ReadingOut,
    SeriesOut,
    SeriesPointOut,
    StationSeriesOut,
)

router = APIRouter(prefix="/public", tags=["public"])


def to_public_station(v: StationView) -> PublicStationOut:
    return PublicStationOut(
        code=v.code,
        name=v.name,
        description=v.description,
        address=v.address,
        latitude=v.latitude,
        longitude=v.longitude,
        state=v.state,
        alert_level=v.alert_level,
        last_message_at=v.last_message_at,
        sensors=[
            PublicSensorOut(
                key=s.key,
                name=s.name,
                state=s.state,
                last_data_at=s.last_data_at,
                values=[
                    PublicValueOut(
                        variable=x.variable,
                        name=x.name,
                        symbol=x.symbol,
                        unit=x.unit,
                        value=x.value,
                        time=x.time,
                    )
                    for x in s.values
                ],
            )
            for s in v.sensors
        ],
        alerts=[
            PublicAlertOut(sensor=a.sensor, variable=a.variable, level=a.level) for a in v.alerts
        ],
    )


@router.get("/stations", response_model=list[PublicStationOut])
def list_stations(service: PublicServiceDep) -> list[PublicStationOut]:
    """Mapa y listado (V-02, V-03): estaciones visibles con estado, nivel de alerta y sensores."""
    return [to_public_station(v) for v in service.stations()]


@router.get("/stations/{code}", response_model=PublicStationOut)
def get_station(code: str, service: PublicServiceDep) -> PublicStationOut:
    """Detalle (V-04) con el último valor de cada variable. Una estación oculta responde 404."""
    found = service.station(code)
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estación no encontrada")
    return to_public_station(found)


@router.get("/catalog", response_model=list[PublicSensorCatalogOut])
def catalog(service: PublicServiceDep) -> list[PublicSensorCatalogOut]:
    """Sensores y variables para los filtros (la lista de variables depende del sensor)."""
    return [
        PublicSensorCatalogOut(
            key=s.key,
            name=s.name,
            variables=[
                PublicVariableOut(key=v.key, name=v.name, symbol=v.symbol, unit=v.unit)
                for v in s.variables
            ],
        )
        for s in service.catalog()
    ]


@router.get("/series", response_model=SeriesOut)
def series(
    service: PublicServiceDep,
    sensor: Annotated[str, Query(min_length=1, max_length=32)],
    variable: Annotated[str, Query(min_length=1, max_length=32)],
    station: Annotated[
        list[str] | None, Query(description="Repetir para varias; omitir para todas")
    ] = None,
    time_range: Annotated[str, Query(alias="range", description="24h, 7d, 30d, 1y o 2y")] = "24h",
) -> SeriesOut:
    """Gráfico histórico (C-03): promedio, mínimo y máximo por intervalo. Los periodos sin datos
    no aparecen: son huecos que el gráfico no debe interpolar (RN-34)."""
    result = service.series(station, sensor, variable, time_range)
    info = service.variable_info(variable)
    return SeriesOut(
        sensor=sensor,
        variable=variable,
        variable_name=info[0] if info else None,
        unit=info[1] if info else None,
        range=time_range,
        interval_seconds=service.bucket_seconds(time_range),
        series=[
            StationSeriesOut(
                station_code=s.code,
                station_name=s.name,
                points=[
                    SeriesPointOut(
                        time=p.time,
                        average=p.average,
                        minimum=p.minimum,
                        maximum=p.maximum,
                        count=p.count,
                    )
                    for p in s.points
                ],
            )
            for s in result
        ],
    )


@router.get("/readings", response_model=list[ReadingOut])
def readings(
    service: PublicServiceDep,
    limit: Annotated[int, Query(description="10, 20, 50 o 100")] = 10,
    station: str | None = None,
    sensor: str | None = None,
    variable: str | None = None,
) -> list[ReadingOut]:
    """Tabla de últimos registros (C-04), de la más reciente a la más antigua."""
    return [
        ReadingOut(
            time=r.time,
            station_code=r.station_code,
            station_name=r.station_name,
            sensor=r.sensor,
            variable=r.variable,
            variable_name=r.variable_name,
            unit=r.unit,
            value=r.value,
            corrected=r.corrected,
        )
        for r in service.readings(limit, station, sensor, variable)
    ]
