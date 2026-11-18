"""Generación de mensajes de lectura según el contrato MQTT v1."""

from __future__ import annotations

import math
import random
import zlib
from datetime import datetime, timezone
from typing import Any

from .catalog import DEFAULT_SENSORS, SENSORS, VARIABLES

CONTRACT_VERSION = 1
TOPIC_TEMPLATE = "idi-fr-05/v{version}/stations/{station}/readings"
STATUS_TOPIC_TEMPLATE = "idi-fr-05/v{version}/stations/{station}/status"


def readings_topic(station: str, version: int = CONTRACT_VERSION) -> str:
    return TOPIC_TEMPLATE.format(version=version, station=station)


def status_topic(station: str, version: int = CONTRACT_VERSION) -> str:
    return STATUS_TOPIC_TEMPLATE.format(version=version, station=station)


def format_ts(moment: datetime) -> str:
    """ISO 8601 en UTC con sufijo Z y segundos, como pide el contrato."""
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class SimStation:
    """Una estación simulada que genera lecturas plausibles.

    Cada variable sigue un recorrido aleatorio con retorno a su valor típico
    (para que no se salga de rango) y la temperatura tiene un ciclo diario.
    Con ``seed`` el resultado es reproducible.
    """

    def __init__(
        self,
        code: str,
        sensors: tuple[str, ...] = DEFAULT_SENSORS,
        seed: int | None = None,
    ) -> None:
        unknown = [s for s in sensors if s not in SENSORS]
        if unknown:
            raise ValueError(f"Sensores desconocidos: {unknown}")
        self.code = code
        self.sensors = tuple(sensors)
        base_seed = 0 if seed is None else seed
        # Semilla distinta y estable por estación.
        self._rng = random.Random(base_seed + zlib.crc32(code.encode("utf-8")))
        # Cada (sensor, variable) tiene su propio estado.
        self._state: dict[tuple[str, str], float] = {}
        for sensor in self.sensors:
            for variable in SENSORS[sensor]:
                spec = VARIABLES[variable]
                # Desviación inicial parecida a la del régimen estable del recorrido.
                self._state[(sensor, variable)] = spec.clamp(
                    spec.mean + self._rng.gauss(0, spec.noise * 2)
                )
        # Forzar un valor por variable (por ejemplo, para superar un umbral).
        self.overrides: dict[str, float] = {}

    def set_override(self, variable: str, value: float | None) -> None:
        """Fija (o quita, con None) el valor de una variable en todos los sensores."""
        if variable not in VARIABLES:
            raise ValueError(f"Variable desconocida: {variable}")
        if value is None:
            self.overrides.pop(variable, None)
        else:
            self.overrides[variable] = float(value)

    def _next_value(self, sensor: str, variable: str, moment: datetime) -> float:
        spec = VARIABLES[variable]
        if variable in self.overrides:
            return self.overrides[variable]
        current = self._state[(sensor, variable)]
        target = spec.mean
        if variable == "temperature":
            hour = moment.astimezone(timezone.utc).hour + moment.minute / 60
            # Ciclo diario simple de ±3 °C con máximo a las 15:00 UTC.
            target += 3.0 * math.sin((hour - 9.0) / 24.0 * 2.0 * math.pi)
        # Retorno parcial al valor típico más ruido.
        current += 0.1 * (target - current) + self._rng.gauss(0, spec.noise)
        current = spec.clamp(current)
        self._state[(sensor, variable)] = current
        return current

    def reading(self, moment: datetime) -> dict[str, Any]:
        """Construye un mensaje del contrato v1 con las lecturas de ``moment``."""
        sensors: dict[str, dict[str, float]] = {}
        for sensor in self.sensors:
            values: dict[str, float] = {}
            for variable in SENSORS[sensor]:
                spec = VARIABLES[variable]
                value = self._next_value(sensor, variable, moment)
                rounded = round(value, spec.decimals)
                values[variable] = int(rounded) if spec.decimals == 0 else rounded
            sensors[sensor] = values
        return {
            "v": CONTRACT_VERSION,
            "station": self.code,
            "ts": format_ts(moment),
            "sensors": sensors,
        }


def default_station_codes(count: int) -> list[str]:
    """est-001, est-002, … (códigos que cumplen el patrón del contrato)."""
    if count < 1:
        raise ValueError("Debe haber al menos una estación")
    return [f"est-{i:03d}" for i in range(1, count + 1)]
