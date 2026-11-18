"""Escenarios de fallo del simulador (HU-2.1.4).

Cada fallo se describe con un texto ``estacion:modo:opcion=valor:...``:

    est-002:offline:start=30:duration=120
    est-001:bad_timestamp:variant=future
    est-003:invalid_message
    est-004:sensor_fault:sensor=honeywell:kind=error_code:code=2
    all:bad_timestamp:start=60:duration=90

``start`` y ``duration`` están en segundos desde el inicio de la ejecución;
sin ``duration`` el fallo dura hasta el final. ``all`` (o ``*``) aplica a
todas las estaciones.

Modos:

* ``offline``: la estación deja de publicar (no hay mensajes).
* ``bad_timestamp``: la marca de tiempo trae un formato alterno, es ilegible,
  está en el futuro o muy atrasada (RN-33).
* ``invalid_message``: el mensaje es JSON incompleto o malformado, trae
  sensores o variables no asignados, o valores fuera de rango (RN-29).
* ``sensor_fault``: un sensor reporta ``null`` o un código de error.
"""

from __future__ import annotations

import copy
import json
import logging
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping

from .payloads import format_ts

LOGGER = logging.getLogger(__name__)

MODES = ("offline", "bad_timestamp", "invalid_message", "sensor_fault")
BAD_TIMESTAMP_VARIANTS = ("no_timezone", "offset", "unreadable", "future", "past")
INVALID_MESSAGE_VARIANTS = (
    "truncated",
    "missing_field",
    "unassigned_sensor",
    "unknown_variable",
    "out_of_range",
    "not_json",
)
SENSOR_FAULT_KINDS = ("null", "error_code")
UNREADABLE_TIMESTAMPS = ("ayer a las tres", "not-a-date", "31/31/2026")


@dataclass(frozen=True)
class Fault:
    station: str
    mode: str
    start: float = 0.0
    duration: float | None = None
    options: Mapping[str, str] = field(default_factory=dict)

    def matches(self, station: str) -> bool:
        return self.station in ("all", "*") or self.station == station

    def is_active(self, elapsed: float) -> bool:
        if elapsed < self.start:
            return False
        return self.duration is None or elapsed < self.start + self.duration


def parse_fault(spec: str) -> Fault:
    parts = [p.strip() for p in spec.split(":")]
    if len(parts) < 2 or not parts[0] or not parts[1]:
        raise ValueError(
            f"Fallo inválido '{spec}': use estacion:modo[:opcion=valor ...]"
        )
    station, mode = parts[0], parts[1]
    if mode not in MODES:
        raise ValueError(f"Modo '{mode}' desconocido; opciones: {', '.join(MODES)}")
    options: dict[str, str] = {}
    for item in parts[2:]:
        if "=" not in item:
            raise ValueError(f"Opción '{item}' inválida en '{spec}': use clave=valor")
        key, value = item.split("=", 1)
        options[key.strip()] = value.strip()
    start = float(options.pop("start", 0.0))
    duration = float(options.pop("duration")) if "duration" in options else None
    if start < 0 or (duration is not None and duration <= 0):
        raise ValueError(f"start debe ser >= 0 y duration > 0 en '{spec}'")
    _validate_options(mode, options, spec)
    return Fault(station, mode, start, duration, options)


def _validate_options(mode: str, options: Mapping[str, str], spec: str) -> None:
    allowed: dict[str, set[str]] = {
        "offline": set(),
        "bad_timestamp": {"variant"},
        "invalid_message": {"variant"},
        "sensor_fault": {"sensor", "kind", "code"},
    }
    unknown = set(options) - allowed[mode]
    if unknown:
        raise ValueError(f"Opciones no válidas para {mode} en '{spec}': {sorted(unknown)}")
    variant = options.get("variant")
    if mode == "bad_timestamp" and variant and variant not in BAD_TIMESTAMP_VARIANTS:
        raise ValueError(f"variant '{variant}' desconocida: {BAD_TIMESTAMP_VARIANTS}")
    if mode == "invalid_message" and variant and variant not in INVALID_MESSAGE_VARIANTS:
        raise ValueError(f"variant '{variant}' desconocida: {INVALID_MESSAGE_VARIANTS}")
    kind = options.get("kind")
    if mode == "sensor_fault" and kind and kind not in SENSOR_FAULT_KINDS:
        raise ValueError(f"kind '{kind}' desconocido: {SENSOR_FAULT_KINDS}")


def _pick(options: Mapping[str, str], variants: tuple[str, ...], tick: int) -> str:
    chosen = options.get("variant")
    return chosen if chosen else variants[tick % len(variants)]


def _bad_timestamp(variant: str, now: datetime, tick: int) -> str:
    utc = now.astimezone(timezone.utc)
    if variant == "no_timezone":
        return utc.strftime("%Y-%m-%d %H:%M:%S")
    if variant == "offset":
        local = utc - timedelta(hours=5)
        return local.strftime("%Y-%m-%dT%H:%M:%S-05:00")
    if variant == "unreadable":
        return UNREADABLE_TIMESTAMPS[tick % len(UNREADABLE_TIMESTAMPS)]
    if variant == "future":
        return format_ts(utc + timedelta(hours=2))
    if variant == "past":
        return format_ts(utc - timedelta(days=3))
    raise ValueError(variant)


def _sensor_fault(message: dict[str, Any], options: Mapping[str, str]) -> None:
    sensors: dict[str, dict[str, Any]] = message["sensors"]
    sensor = options.get("sensor") or next(iter(sensors))
    if sensor not in sensors:
        LOGGER.warning("sensor_fault: el sensor '%s' no está en el mensaje", sensor)
        return
    for variable in list(sensors[sensor]):
        if variable != "error_code":
            sensors[sensor][variable] = None
    if options.get("kind", "null") == "error_code":
        sensors[sensor]["error_code"] = int(options.get("code", 2))


def _invalid_message(
    message: dict[str, Any], variant: str
) -> str:
    """Devuelve el texto a publicar (puede no ser JSON válido)."""
    broken = copy.deepcopy(message)
    sensors: dict[str, dict[str, Any]] = broken["sensors"]
    first = next(iter(sensors))
    if variant == "truncated":
        text = json.dumps(broken)
        return text[: len(text) // 2]
    if variant == "not_json":
        return "!!! no es JSON !!!"
    if variant == "missing_field":
        broken.pop("ts", None)
    elif variant == "unassigned_sensor":
        sensors["fantasma"] = {"pm25": 10}
    elif variant == "unknown_variable":
        sensors[first]["pm99"] = 1.0
    elif variant == "out_of_range":
        for variable in list(sensors[first]):
            if variable == "error_code":
                continue
            sensors[first][variable] = 500 if variable == "temperature" else -999
    else:  # pragma: no cover - validado al interpretar el texto del fallo
        raise ValueError(variant)
    return json.dumps(broken)


def apply_faults(
    message: dict[str, Any],
    active: list[Fault],
    tick: int,
    now: datetime,
    rng: random.Random | None = None,
) -> list[str]:
    """Aplica los fallos activos de una estación a un mensaje.

    Devuelve la lista de textos a publicar: vacía si la estación está sin
    conexión; un texto en los demás casos. El ``message`` original no se
    modifica.
    """
    if any(f.mode == "offline" for f in active):
        return []
    working = copy.deepcopy(message)
    for fault in active:
        if fault.mode == "sensor_fault":
            _sensor_fault(working, fault.options)
    for fault in active:
        if fault.mode == "bad_timestamp":
            variant = _pick(fault.options, BAD_TIMESTAMP_VARIANTS, tick)
            working["ts"] = _bad_timestamp(variant, now, tick)
    for fault in active:
        if fault.mode == "invalid_message":
            variant = _pick(fault.options, INVALID_MESSAGE_VARIANTS, tick)
            return [_invalid_message(working, variant)]
    return [json.dumps(working)]
