"""Catálogo de sensores y variables que usa el simulador.

IMPORTANTE: estos valores son **de simulación**, no el catálogo oficial de la
plataforma. Sirven para generar lecturas plausibles y para producir valores
fuera de rango en los escenarios de fallo. Los rangos físicos reales salen de
las hojas técnicas (PA-04) y se cargan en la tabla ``variable`` de la base de
datos; mientras no estén validados, estos límites son un supuesto.

Las claves de sensores y variables siguen el contrato MQTT (en inglés,
minúsculas) y corresponden a las variables de la sección 2.3 de la
especificación funcional.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VariableSpec:
    """Comportamiento simulado de una variable."""

    unit: str
    low: float  # límite inferior de simulación (no del catálogo)
    high: float  # límite superior de simulación (no del catálogo)
    mean: float  # valor típico
    noise: float  # desviación de la variación entre mensajes
    decimals: int = 2

    def clamp(self, value: float) -> float:
        return max(self.low, min(self.high, value))


# Variables del catálogo inicial (especificación, sección 2.3).
VARIABLES: dict[str, VariableSpec] = {
    "temperature": VariableSpec("°C", -20.0, 60.0, 22.0, 0.15, 1),
    "humidity": VariableSpec("% HR", 0.0, 100.0, 65.0, 0.4, 1),
    "co2": VariableSpec("ppm", 400.0, 5000.0, 600.0, 8.0, 0),
    "co": VariableSpec("ppm", 0.0, 500.0, 0.5, 0.05, 2),
    "o3": VariableSpec("ppm", 0.0, 10.0, 0.02, 0.003, 3),
    "ch2o": VariableSpec("mg/m³", 0.0, 5.0, 0.02, 0.003, 3),
    "no2": VariableSpec("ppm", 0.0, 10.0, 0.03, 0.004, 3),
    "tvoc": VariableSpec("mg/m³", 0.0, 5.0, 0.12, 0.01, 3),
    "pm10": VariableSpec("µg/m³", 0.0, 1000.0, 14.0, 1.2, 0),
    "pm25": VariableSpec("µg/m³", 0.0, 1000.0, 9.0, 0.9, 0),
    "pm1": VariableSpec("µg/m³", 0.0, 1000.0, 6.0, 0.7, 0),
}

# Variables que mide cada sensor inicial (matriz de la especificación, §2.3).
SENSORS: dict[str, tuple[str, ...]] = {
    "winsen": (
        "temperature",
        "humidity",
        "co2",
        "co",
        "o3",
        "ch2o",
        "no2",
        "tvoc",
        "pm10",
        "pm25",
        "pm1",
    ),
    "honeywell": ("pm10", "pm25", "pm1"),
    "am2305b": ("temperature", "humidity"),
}

DEFAULT_SENSORS: tuple[str, ...] = tuple(SENSORS)


def values_per_message(sensors: tuple[str, ...] = DEFAULT_SENSORS) -> int:
    """Número de valores de un mensaje con esos sensores (16 con los tres iniciales)."""
    return sum(len(SENSORS[s]) for s in sensors)
