"""Servicio de configuración: umbrales (RF-140, RF-144) y parámetros (RF-141, RF-142).

* Un umbral de advertencia debe ser **menor** que el crítico (``RF-144``). Se definen los dos
  o ninguno; sin umbrales una variable no genera alertas (``HU-2.6.2``).
* El umbral es **por variable**, con la posibilidad de sobrescribirlo **por estación**: es la
  propuesta por defecto de ``PA-24``, que sigue abierto.
* Parámetros: ``update_interval_seconds`` (intervalo de actualización de los datos mostrados) y
  ``max_silence_seconds`` (tiempo máximo sin mensajes antes de dar la estación por desconectada,
  ``RN-34``). Los valores permitidos son propuestos (``PA-25``): el mínimo del tiempo sin mensajes
  es de 120 s, cuatro envíos de los 30 s de la primera fase (``RQ-127``).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.auth.service import AdminPrincipal
from app.core.exceptions import InvalidValidationError, ResourceNotFoundError
from app.stations import state_machine as sm
from app.stations.repository import SqlStationRepository
from app.system_config.repository import SqlConfigRepository, ThresholdRecord


@dataclass(frozen=True)
class SettingSpec:
    key: str
    default: int
    minimum: int
    maximum: int
    label: str


SETTINGS: dict[str, SettingSpec] = {
    "update_interval_seconds": SettingSpec(
        "update_interval_seconds",
        30,
        5,
        3600,
        "Intervalo de actualización de los datos mostrados (s)",
    ),
    "max_silence_seconds": SettingSpec(
        "max_silence_seconds",
        600,
        120,
        86400,
        "Tiempo máximo sin mensajes antes de la desconexión (s)",
    ),
}


class ConfigService:
    def __init__(
        self,
        repository: SqlConfigRepository,
        stations: SqlStationRepository,
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._repo = repository
        self._stations = stations
        self._now = now_fn

    # -- parámetros -----------------------------------------------------------------------

    def get_settings(self) -> list[dict]:
        stored = self._repo.all_settings()
        result = []
        for spec in SETTINGS.values():
            try:
                value = int(stored[spec.key]) if spec.key in stored else spec.default
            except ValueError:
                value = spec.default
            result.append(
                {
                    "key": spec.key,
                    "label": spec.label,
                    "value": value,
                    "default": spec.default,
                    "minimum": spec.minimum,
                    "maximum": spec.maximum,
                }
            )
        return result

    def update_settings(self, admin: AdminPrincipal, values: dict[str, int]) -> list[dict]:
        problems: dict[str, str] = {}
        for key, value in values.items():
            spec = SETTINGS.get(key)
            if spec is None:
                problems[key] = "parámetro desconocido"
            elif isinstance(value, bool) or not isinstance(value, int):
                problems[key] = "debe ser un número entero"
            elif not spec.minimum <= value <= spec.maximum:
                problems[key] = f"debe estar entre {spec.minimum} y {spec.maximum}"
        if problems:
            raise InvalidValidationError("Hay valores no válidos", {"fields": problems})
        if not values:
            raise InvalidValidationError("No hay cambios que guardar")
        for key, value in values.items():
            self._repo.set_setting(key, str(value), admin.id, self._now())
        return self.get_settings()

    def max_silence(self) -> timedelta:
        """Tiempo máximo sin mensajes vigente, para el monitor de desconexión (RN-34)."""
        for item in self.get_settings():
            if item["key"] == "max_silence_seconds":
                return timedelta(seconds=item["value"])
        return timedelta(seconds=SETTINGS["max_silence_seconds"].default)

    # -- umbrales -------------------------------------------------------------------------------

    def list_thresholds(self) -> list[ThresholdRecord]:
        return self._repo.list_thresholds()

    def _variable(self, key: str) -> int:
        variable_id = self._repo.variable_id(key)
        if variable_id is None:
            raise ResourceNotFoundError("Variable no encontrada")
        return variable_id

    def _station(self, station_id: int | None) -> int | None:
        if station_id is None:
            return None
        station = self._stations.get(station_id)
        if station is None or not sm.visible_to_admin_list(station.state):
            raise ResourceNotFoundError("Estación no encontrada")
        return station_id

    @staticmethod
    def _check(warning: float | None, critical: float | None) -> None:
        problems: dict[str, str] = {}
        for name, value in (("warning", warning), ("critical", critical)):
            if value is None or isinstance(value, bool):
                problems[name] = "es obligatorio"
            elif not math.isfinite(value):
                problems[name] = "debe ser un número válido"
        if not problems and warning >= critical:  # RF-144
            problems["warning"] = "el umbral de advertencia debe ser menor que el crítico"
        if problems:
            raise InvalidValidationError("Los umbrales no son válidos", {"fields": problems})

    def set_threshold(
        self,
        admin: AdminPrincipal,
        variable: str,
        warning: float | None,
        critical: float | None,
        station_id: int | None = None,
    ) -> ThresholdRecord:
        variable_id = self._variable(variable)
        station_id = self._station(station_id)
        self._check(warning, critical)
        self._repo.upsert_threshold(
            variable_id, station_id, warning, critical, admin.id, self._now()
        )
        return next(r for r in self._repo.list_thresholds() if r.variable == variable)

    def clear_threshold(self, variable: str, station_id: int | None = None) -> None:
        variable_id = self._variable(variable)
        station_id = self._station(station_id)
        if not self._repo.delete_threshold(variable_id, station_id):
            raise ResourceNotFoundError("No había un umbral definido")
