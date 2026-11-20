"""Alineación en el tiempo de series de varias estaciones (HU-4.2.2, ``RN-36``).

Cada serie se promedia por **minuto** y solo se conservan los minutos en que **todas** las series
tienen datos. Un periodo sin datos en alguna se excluye: **no se interpola** (``RN-34``). La parte
pura (``align``) no conoce la base de datos, para probarla con casos conocidos.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

BUCKET_SECONDS = 60  # RN-36: promedios por minuto (propuesto, a confirmar en PC-10)


@dataclass(frozen=True)
class SeriesSpec:
    """Qué serie se toma: una variable de un sensor de una estación. ``label`` la nombra en el resultado."""

    label: str
    station_code: str
    sensor_key: str
    variable_key: str


@dataclass(frozen=True)
class MinuteMean:
    mean: float
    readings: int  # lecturas que entraron en el promedio de ese minuto


@dataclass(frozen=True)
class SeriesReport:
    """Qué pasó con cada serie, para mostrarlo en pantalla en lugar de descartar datos en silencio."""

    label: str
    minutes_with_data: int
    minutes_used: int  # los que quedaron tras exigir datos de todas las series
    excluded_corrected_readings: int  # lecturas con marca de tiempo corregida que se dejaron fuera


@dataclass(frozen=True)
class AlignedRow:
    minute: datetime  # inicio del minuto, en UTC
    values: dict[str, float]  # etiqueta de la serie -> promedio del minuto


@dataclass(frozen=True)
class AlignedData:
    rows: list[AlignedRow]
    reports: list[SeriesReport] = field(default_factory=list)
    start: datetime | None = None
    end: datetime | None = None

    @property
    def count(self) -> int:
        return len(self.rows)

    def column(self, label: str) -> list[float]:
        return [r.values[label] for r in self.rows]


def minute_start(moment: datetime, seconds: int = BUCKET_SECONDS) -> int:
    """Segundos desde 1970 del inicio del intervalo que contiene ``moment`` (la hora sin zona se toma como UTC)."""
    stamp = moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)
    epoch = int(stamp.timestamp())
    return epoch - epoch % seconds


def bucket_readings(
    readings: list[tuple[datetime, float | None]], seconds: int = BUCKET_SECONDS
) -> dict[int, MinuteMean]:
    """Promedia lecturas por intervalo. Ignora los valores vacíos. Útil en pruebas y para series pequeñas."""
    sums: dict[int, list[float]] = {}
    for moment, value in readings:
        if value is None:
            continue
        sums.setdefault(minute_start(moment, seconds), []).append(float(value))
    return {k: MinuteMean(sum(v) / len(v), len(v)) for k, v in sums.items()}


def align(
    series: dict[str, dict[int, MinuteMean]],
    excluded_corrected: dict[str, int] | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
) -> AlignedData:
    """Intersección por minuto de varias series ya promediadas. Sin interpolar ni rellenar."""
    excluded_corrected = excluded_corrected or {}
    if not series:
        return AlignedData([], [], start, end)
    common = set.intersection(*(set(s) for s in series.values()))
    rows = [
        AlignedRow(
            datetime.fromtimestamp(minute, UTC),
            {label: s[minute].mean for label, s in series.items()},
        )
        for minute in sorted(common)
    ]
    reports = [
        SeriesReport(label, len(s), len(common), excluded_corrected.get(label, 0))
        for label, s in series.items()
    ]
    return AlignedData(rows, reports, start, end)
