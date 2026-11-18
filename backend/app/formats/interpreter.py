"""Interpreta un mensaje JSON según el formato de su estación y lo normaliza.

El resultado es el mensaje del contrato v1 (``contracts/mqtt/reading.schema.json``)
y lo que no se pudo leer, para la prueba del formato (V-27, ``RF-262``) y para el
diagnóstico. Desde la normalización, la validación y el almacenamiento son los
mismos para cualquier formato.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from app.formats.definition import FormatDefinition
from app.formats.paths import extract

ABSENT_TIMESTAMP = "ausente"  # texto ilegible: la plataforma usará la hora de llegada (RN-33)


@dataclass
class Interpretation:
    message: dict[str, Any]  # mensaje normalizado del contrato v1
    station_found: bool
    timestamp_raw: str
    recognized: list[tuple[str, str, float | None]] = field(
        default_factory=list
    )  # sensor, variable, valor
    missing: list[tuple[str, str, str]] = field(default_factory=list)  # sensor, variable, ruta
    problems: list[str] = field(default_factory=list)


def _timestamp_text(value: Any, fmt: str) -> str:
    if isinstance(value, bool) or value is None:
        return ABSENT_TIMESTAMP
    if isinstance(value, (int, float)):
        return str(int(value)) if float(value).is_integer() else str(value)
    text = str(value).strip()
    if fmt != "auto":
        try:  # el patrón indicado manda; sin zona horaria se toma como UTC
            parsed = datetime.strptime(text, fmt).replace(tzinfo=UTC)
            return parsed.strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            return text  # queda ilegible y la plataforma la corrige
    return text


def _number(value: Any) -> tuple[bool, float | None, str | None]:
    """(ok, número o None, problema). ``null`` es válido: la lectura no está disponible."""
    if value is None:
        return True, None, None
    if isinstance(value, bool):
        return False, None, "es verdadero/falso, no un número"
    if isinstance(value, (int, float)):
        return True, float(value), None
    if isinstance(value, str):
        try:
            return True, float(value.strip().replace(",", ".")), None
        except ValueError:
            return False, None, f"'{value}' no es un número"
    return False, None, "no es un número"


def interpret(definition: FormatDefinition, data: Any, topic_station: str) -> Interpretation:
    sensors: dict[str, dict[str, Any]] = {}
    result = Interpretation(message={}, station_found=True, timestamp_raw="")

    # Estación: de la ruta indicada o, si no hay, la del tópico.
    station = topic_station
    if definition.station_path:
        found, value = extract(data, definition.station_segments)
        result.station_found = found and value is not None
        station = str(value) if result.station_found else ""
        if not result.station_found:
            result.problems.append(f"no se encontró la estación en '{definition.station_path}'")

    # Marca de tiempo.
    found, value = extract(data, definition.timestamp_segments)
    if not found:
        result.problems.append(
            f"no se encontró la marca de tiempo en '{definition.timestamp_path}'"
        )
    result.timestamp_raw = _timestamp_text(value if found else None, definition.timestamp_format)

    # Valores.
    for rule in definition.values:
        found, value = extract(data, rule.segments)
        if not found:
            result.missing.append((rule.sensor, rule.variable, rule.path))
            continue
        ok, number, problem = _number(value)
        if not ok:
            result.problems.append(f"{rule.sensor}.{rule.variable} ('{rule.path}'): {problem}")
            continue
        sensors.setdefault(rule.sensor, {})[rule.variable] = number
        result.recognized.append((rule.sensor, rule.variable, number))

    # Códigos de error.
    for rule in definition.errors:
        found, value = extract(data, rule.segments)
        if not found or value is None:
            continue
        ok, number, problem = _number(value)
        if not ok or number is None or number < 0 or not float(number).is_integer():
            result.problems.append(
                f"{rule.sensor} código de error ('{rule.path}'): debe ser un entero mayor o igual a 0"
            )
            continue
        sensors.setdefault(rule.sensor, {})["error_code"] = int(number)

    result.message = {"v": 1, "station": station, "ts": result.timestamp_raw, "sensors": sensors}
    return result
