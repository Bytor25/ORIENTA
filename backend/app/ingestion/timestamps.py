"""Validación y corrección de la marca de tiempo (RN-33, HU-2.2.4).

* ISO 8601 en UTC con ``Z`` y dentro de la tolerancia: se acepta tal como viene.
* Formato distinto pero legible: se convierte y la lectura queda *corregida*.
* Ilegible, o desajustada (en el futuro o muy atrasada): se usa la hora de
  llegada al servidor y la lectura queda *corregida*.

Una marca sin zona horaria se interpreta como UTC (el contrato fija UTC); es
una suposición razonable pero ambigua, por eso cuenta como corregida.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

# Diferencia máxima entre la marca y la hora de llegada (propuesto, PC-02).
DEFAULT_TOLERANCE = timedelta(minutes=5)

_STRICT = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,3})?Z$")
_EXTRA_FORMATS = (
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%d-%m-%Y %H:%M:%S",
)
_MIN_YEAR, _MAX_YEAR = 2000, 2100


@dataclass(frozen=True)
class TimestampResult:
    instant: datetime  # UTC, con zona horaria
    corrected: bool
    reason: str | None  # None, "converted", "unreadable" o "out_of_tolerance"
    raw: str


def _as_utc(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def _parse(raw: str) -> tuple[datetime | None, bool]:
    """Devuelve (instante, exacto): ``exacto`` es True solo en el formato del contrato."""
    text = raw.strip()
    if not text:
        return None, False
    if _STRICT.match(text):
        try:
            return _as_utc(datetime.fromisoformat(text)), True
        except ValueError:
            return None, False
    # Segundos o milisegundos desde 1970.
    if text.isdigit() and len(text) in (10, 13):
        seconds = int(text) / (1000 if len(text) == 13 else 1)
        try:
            return datetime.fromtimestamp(seconds, tz=timezone.utc), False
        except (OverflowError, OSError, ValueError):
            return None, False
    try:
        return _as_utc(datetime.fromisoformat(text)), False
    except ValueError:
        pass
    for fmt in _EXTRA_FORMATS:
        try:
            return _as_utc(datetime.strptime(text, fmt)), False
        except ValueError:
            continue
    return None, False


def parse_timestamp(raw: str) -> tuple[datetime | None, bool]:
    """Interpreta una marca de tiempo sin compararla con la hora de llegada.
    Devuelve ``(instante o None, está en el formato del contrato)``."""
    return _parse(raw)


def resolve_timestamp(
    raw: str,
    received_at: datetime,
    tolerance: timedelta = DEFAULT_TOLERANCE,
) -> TimestampResult:
    """Decide el instante efectivo de una lectura a partir de la marca recibida."""
    arrival = _as_utc(received_at)
    parsed, exact = _parse(raw)
    if parsed is None or not (_MIN_YEAR <= parsed.year <= _MAX_YEAR):
        return TimestampResult(arrival, True, "unreadable", raw)
    if abs(parsed - arrival) > tolerance:
        return TimestampResult(arrival, True, "out_of_tolerance", raw)
    if exact:
        return TimestampResult(parsed, False, None, raw)
    return TimestampResult(parsed, True, "converted", raw)
