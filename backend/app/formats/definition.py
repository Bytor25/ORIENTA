"""Definición de un formato del mensaje (V-27, RF-261).

Forma (JSON guardado en ``formato_version.definicion``)::

    {
      "station":   {"path": "id"},                         # opcional
      "timestamp": {"path": "fecha", "format": "auto"},    # "auto" o un patrón strptime
      "values": [
        {"sensor": "honeywell", "variable": "pm25", "path": "sensores.hw.pm25"}
      ],
      "errors": [                                           # opcional
        {"sensor": "honeywell", "path": "sensores.hw.err"}
      ]
    }

Este módulo valida la **estructura** de la definición. Que cada sensor y variable
existan en el catálogo lo valida ``FormatService`` (necesita la base de datos).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.formats.paths import PathError, Segment, parse_path

SENSOR_KEY = re.compile(r"^[a-z][a-z0-9_]{1,31}$")
VARIABLE_KEY = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
MAX_VALUES = 128
MAX_ERRORS = 32
ALLOWED_KEYS = {"station", "timestamp", "values", "errors"}


class DefinitionError(ValueError):
    """La definición no es válida. ``problems`` asigna un mensaje a cada campo con error."""

    def __init__(self, problems: dict[str, str]) -> None:
        super().__init__("; ".join(f"{k}: {v}" for k, v in problems.items()))
        self.problems = problems


@dataclass(frozen=True)
class ValueRule:
    sensor: str
    variable: str
    path: str
    segments: tuple[Segment, ...]


@dataclass(frozen=True)
class ErrorRule:
    sensor: str
    path: str
    segments: tuple[Segment, ...]


@dataclass(frozen=True)
class FormatDefinition:
    timestamp_path: str
    timestamp_segments: tuple[Segment, ...]
    timestamp_format: str  # "auto" o un patrón strptime
    values: tuple[ValueRule, ...]
    errors: tuple[ErrorRule, ...] = ()
    station_path: str | None = None
    station_segments: tuple[Segment, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "timestamp": {"path": self.timestamp_path, "format": self.timestamp_format},
            "values": [
                {"sensor": v.sensor, "variable": v.variable, "path": v.path} for v in self.values
            ],
        }
        if self.station_path:
            result["station"] = {"path": self.station_path}
        if self.errors:
            result["errors"] = [{"sensor": e.sensor, "path": e.path} for e in self.errors]
        return result


def _path(
    problems: dict[str, str], field: str, value: Any
) -> tuple[str, tuple[Segment, ...]] | None:
    try:
        return str(value).strip(), parse_path(value)
    except PathError as exc:
        problems[field] = str(exc)
        return None


def parse_definition(raw: Any) -> FormatDefinition:
    """Valida y convierte la definición. Lanza ``DefinitionError`` con todos los problemas."""
    problems: dict[str, str] = {}
    if not isinstance(raw, dict):
        raise DefinitionError({"definition": "debe ser un objeto JSON"})
    for key in set(raw) - ALLOWED_KEYS:
        problems[key] = "campo desconocido (use station, timestamp, values y errors)"

    # -- marca de tiempo ----------------------------------------------------------------
    timestamp_path, timestamp_segments, timestamp_format = "", (), "auto"
    ts = raw.get("timestamp")
    if not isinstance(ts, dict) or "path" not in ts:
        problems["timestamp"] = "es obligatorio y debe tener 'path'"
    else:
        parsed = _path(problems, "timestamp.path", ts["path"])
        if parsed:
            timestamp_path, timestamp_segments = parsed
        fmt = ts.get("format", "auto")
        if not isinstance(fmt, str) or not fmt.strip():
            problems["timestamp.format"] = "debe ser 'auto' o un patrón de fecha"
        elif fmt != "auto":
            if "%" not in fmt or len(fmt) > 64:
                problems["timestamp.format"] = "use 'auto' o un patrón como %d/%m/%Y %H:%M:%S"
            else:
                try:  # el patrón debe poder leer lo que él mismo escribe
                    sample = datetime(2026, 1, 2, 3, 4, 5)
                    datetime.strptime(sample.strftime(fmt), fmt)
                except ValueError:
                    problems["timestamp.format"] = "el patrón de fecha no es válido"
        if not problems.get("timestamp.format"):
            timestamp_format = fmt.strip() if isinstance(fmt, str) else "auto"

    # -- estación (opcional) ----------------------------------------------------------------
    station_path, station_segments = None, ()
    if "station" in raw:
        st = raw["station"]
        if not isinstance(st, dict) or "path" not in st:
            problems["station"] = "debe tener 'path'"
        else:
            parsed = _path(problems, "station.path", st["path"])
            if parsed:
                station_path, station_segments = parsed

    # -- valores ---------------------------------------------------------------------------------
    values: list[ValueRule] = []
    raw_values = raw.get("values")
    if not isinstance(raw_values, list) or not raw_values:
        problems["values"] = "debe ser una lista con al menos un valor"
    elif len(raw_values) > MAX_VALUES:
        problems["values"] = f"no puede tener más de {MAX_VALUES} valores"
    else:
        seen: set[tuple[str, str]] = set()
        for i, item in enumerate(raw_values):
            field = f"values[{i}]"
            if not isinstance(item, dict) or not {"sensor", "variable", "path"} <= set(item):
                problems[field] = "debe tener sensor, variable y path"
                continue
            sensor, variable = str(item["sensor"]), str(item["variable"])
            if not SENSOR_KEY.match(sensor):
                problems[f"{field}.sensor"] = "clave de sensor inválida"
            if not VARIABLE_KEY.match(variable):
                problems[f"{field}.variable"] = "clave de variable inválida"
            if (sensor, variable) in seen:
                problems[field] = f"{sensor}.{variable} está repetido"
            seen.add((sensor, variable))
            parsed = _path(problems, f"{field}.path", item["path"])
            if parsed and f"{field}.sensor" not in problems and f"{field}.variable" not in problems:
                values.append(ValueRule(sensor, variable, parsed[0], parsed[1]))

    # -- códigos de error (opcional) -----------------------------------------------------------------
    errors: list[ErrorRule] = []
    raw_errors = raw.get("errors", [])
    if not isinstance(raw_errors, list) or len(raw_errors) > MAX_ERRORS:
        problems["errors"] = f"debe ser una lista de hasta {MAX_ERRORS} elementos"
    else:
        seen_sensors: set[str] = set()
        for i, item in enumerate(raw_errors):
            field = f"errors[{i}]"
            if not isinstance(item, dict) or not {"sensor", "path"} <= set(item):
                problems[field] = "debe tener sensor y path"
                continue
            sensor = str(item["sensor"])
            if not SENSOR_KEY.match(sensor):
                problems[f"{field}.sensor"] = "clave de sensor inválida"
            if sensor in seen_sensors:
                problems[field] = f"el sensor {sensor} ya tiene un código de error"
            seen_sensors.add(sensor)
            parsed = _path(problems, f"{field}.path", item["path"])
            if parsed and f"{field}.sensor" not in problems:
                errors.append(ErrorRule(sensor, parsed[0], parsed[1]))

    if problems:
        raise DefinitionError(problems)
    return FormatDefinition(
        timestamp_path=timestamp_path,
        timestamp_segments=timestamp_segments,
        timestamp_format=timestamp_format,
        values=tuple(values),
        errors=tuple(errors),
        station_path=station_path,
        station_segments=station_segments,
    )
