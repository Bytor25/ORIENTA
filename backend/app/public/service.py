"""Reglas de la consulta pública: rangos de tiempo, tamaño de intervalo y límites (sección 2.7)."""

from __future__ import annotations

from datetime import datetime, timedelta

from app.core.exceptions import AppBaseException
from app.public.repository import SqlPublicRepository, StationSeries

# rango -> (duración, tamaño del intervalo en segundos). Los rangos largos se agregan para
# cargar en un tiempo razonable (RNF-04): como máximo ~730 puntos por serie.
RANGES: dict[str, tuple[timedelta, int]] = {
    "24h": (timedelta(hours=24), 600),
    "7d": (timedelta(days=7), 3600),
    "30d": (timedelta(days=30), 6 * 3600),
    "1y": (timedelta(days=365), 86400),
    "2y": (timedelta(days=730), 86400),
}
ROW_LIMITS = (10, 20, 50, 100)
MAX_STATIONS_PER_CHART = 50


class PublicQueryError(AppBaseException):
    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=422)


class PublicService:
    def __init__(self, repo: SqlPublicRepository, clock=None) -> None:
        self._repo = repo
        self._clock = clock or (lambda: datetime.now().astimezone())

    def series(
        self, stations: list[str] | None, sensor: str, variable: str, time_range: str
    ) -> list[StationSeries]:
        if time_range not in RANGES:
            raise PublicQueryError(f"Rango no válido; use uno de {', '.join(RANGES)}")
        if stations is not None and len(stations) > MAX_STATIONS_PER_CHART:
            raise PublicQueryError("Demasiadas estaciones en un mismo gráfico")
        duration, bucket = RANGES[time_range]
        return self._repo.series(stations, sensor, variable, self._clock() - duration, bucket)

    def bucket_seconds(self, time_range: str) -> int:
        return RANGES[time_range][1]

    def readings(self, limit: int, station: str | None, sensor: str | None, variable: str | None):
        if limit not in ROW_LIMITS:
            raise PublicQueryError(f"La cantidad debe ser una de {', '.join(map(str, ROW_LIMITS))}")
        return self._repo.readings(limit, station, sensor, variable)

    def stations(self):
        return self._repo.list_stations()

    def hidden_stations(self):
        return self._repo.list_hidden_stations()

    def station(self, code: str):
        return self._repo.get_station(code)

    def catalog(self):
        return self._repo.catalog()

    def variable_info(self, variable: str):
        return self._repo.variable_unit(variable)
