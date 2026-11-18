"""Servicios del catálogo de sensores (V-25) y de la asignación a estaciones (V-26).

Reglas:

* Un sensor se identifica por una **clave** (la que va en el mensaje MQTT) deducida
  de su nombre corto. No puede repetirse el nombre ni la clave (HU-2.4.2).
* Una variable nueva queda disponible de inmediato para filtros, archivos,
  umbrales y analítica porque todo lee el catálogo (``RF-242``). Una variable ya
  existente se reutiliza **con su misma unidad**: para otra unidad hay que crear
  otra variable (``RQ-81``).
* No se puede quitar a un sensor una variable que ya tiene lecturas (``RQ-81``).
* No se puede eliminar un sensor asignado a una estación (``RF-243``); si solo
  tiene historial (asignado antes, o con lecturas), tampoco: se **desactiva**
  (``RQ-83``).
* Asignar o retirar un sensor de una estación genera una alerta *Informative* con
  el administrador (``RF-252``). Retirar conserva las lecturas (``RF-251``) y una
  estación conserva al menos un sensor (``RQ-58``).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Protocol

from app.auth.service import AdminPrincipal
from app.catalog.models import (
    NewSensor,
    NewVariable,
    SensorChanges,
    SensorRecord,
    VariableSummary,
)
from app.catalog.repository import SqlCatalogRepository
from app.core.exceptions import (
    InvalidValidationError,
    ResourceConflictError,
    ResourceNotFoundError,
)
from app.ingestion.models import AlertKind
from app.stations import state_machine as sm
from app.stations.models import ValidationReport
from app.stations.repository import SqlStationRepository

SENSOR_KEY = re.compile(r"^[a-z][a-z0-9_]{1,31}$")  # mismo patrón que el contrato MQTT
VARIABLE_KEY = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
MAX_TEXT = 128


def slugify(text: str) -> str:
    """'Honeywell HPM' -> 'honeywell_hpm' (sin tildes, minúsculas, guion bajo)."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "_", ascii_text.lower()).strip("_")
    return slug[:32]


class AlertEvents(Protocol):
    def record_event(
        self, kind: AlertKind, station_id: int | None, admin_id, description: str
    ) -> None: ...


class CatalogService:
    def __init__(self, repository: SqlCatalogRepository) -> None:
        self._repo = repository

    # -- consulta -----------------------------------------------------------------------

    def list_sensors(self) -> list[SensorRecord]:
        return self._repo.list_sensors()

    def get_sensor(self, key: str) -> SensorRecord:
        sensor = self._repo.get_sensor(key)
        if sensor is None:
            raise ResourceNotFoundError("Sensor no encontrado")
        return sensor

    def list_variables(self) -> list[VariableSummary]:
        """Variables disponibles para filtros, archivos y umbrales (RF-242)."""
        return self._repo.list_variables()

    # -- validación ------------------------------------------------------------------------

    def _check_variables(
        self, report: ValidationReport, variables: list[NewVariable], required: bool
    ) -> None:
        if required and not variables:
            report.add("variables", "El sensor debe medir al menos una variable")
        seen: set[str] = set()
        for index, v in enumerate(variables):
            field = f"variables[{index}]"
            if not VARIABLE_KEY.match(v.key or ""):
                report.add(
                    field,
                    "La clave de la variable usa minúsculas, números y guion bajo (empieza por letra)",
                )
                continue
            if v.key in seen:
                report.add(field, f"La variable {v.key} está repetida")
            seen.add(v.key)
            if not (v.unit or "").strip():
                report.add(field, f"La variable {v.key} necesita una unidad")
            if v.minimum is not None and v.maximum is not None and v.minimum >= v.maximum:
                report.add(field, f"El rango mínimo de {v.key} debe ser menor que el máximo")
            existing_unit = self._repo.variable_unit(v.key)
            if existing_unit is not None and v.unit and existing_unit != v.unit.strip():
                report.add(
                    field,
                    f"La variable {v.key} ya existe con la unidad {existing_unit}; para otra unidad cree otra variable",
                )

    @staticmethod
    def _raise(report: ValidationReport) -> None:
        if report.errors:
            raise InvalidValidationError("Hay campos con errores", {"fields": report.errors})

    @staticmethod
    def _clean(v: NewVariable) -> NewVariable:
        return NewVariable(
            key=v.key,
            unit=v.unit.strip(),
            name=(v.name or "").strip() or None,
            symbol=(v.symbol or "").strip() or None,
            minimum=v.minimum,
            maximum=v.maximum,
        )

    # -- registrar ----------------------------------------------------------------------------

    def create_sensor(self, data: NewSensor) -> SensorRecord:
        report = ValidationReport()
        short_name = (data.short_name or "").strip()
        model = (data.model or "").strip()
        if not short_name:
            report.add("short_name", "El nombre corto es obligatorio")
        elif len(short_name) > MAX_TEXT:
            report.add("short_name", f"El nombre corto no puede pasar de {MAX_TEXT} caracteres")
        elif self._repo.name_taken(short_name):
            report.add("short_name", "Ya existe un sensor con ese nombre")
        if not model:
            report.add("model", "El modelo es obligatorio")
        key = data.key or slugify(short_name)
        if short_name and not SENSOR_KEY.match(key):
            report.add(
                "key",
                "La clave usa minúsculas, números y guion bajo (2 a 32 caracteres, empieza por letra)",
            )
        elif short_name and self._repo.key_taken(key):
            report.add("short_name" if not data.key else "key", "Ya existe un sensor con esa clave")
        self._check_variables(report, data.variables, required=True)
        self._raise(report)
        self._repo.create_sensor(
            key,
            short_name,
            (data.manufacturer or "").strip() or None,
            model,
            (data.datasheet_url or "").strip() or None,
            [self._clean(v) for v in data.variables],
        )
        return self.get_sensor(key)

    # -- editar ------------------------------------------------------------------------------------

    def update_sensor(self, key: str, changes: SensorChanges) -> SensorRecord:
        current = self.get_sensor(key)
        report = ValidationReport()
        values: dict = {}
        if changes.short_name is not None:
            name = changes.short_name.strip()
            if not name:
                report.add("short_name", "El nombre corto es obligatorio")
            elif self._repo.name_taken(name, except_key=key):
                report.add("short_name", "Ya existe un sensor con ese nombre")
            else:
                values["nombre_corto"] = name
        if changes.model is not None:
            if not changes.model.strip():
                report.add("model", "El modelo es obligatorio")
            else:
                values["modelo"] = changes.model.strip()
        if changes.manufacturer is not None:
            values["fabricante"] = changes.manufacturer.strip() or None
        if changes.datasheet_url is not None:
            values["hoja_tecnica_url"] = changes.datasheet_url.strip() or None
        if changes.active is not None:
            values["activo"] = changes.active
        self._check_variables(report, changes.variables, required=False)
        current_vars = {v.key for v in current.variables}
        for var_key in changes.remove_variables:
            if var_key not in current_vars:
                report.add("remove_variables", f"El sensor no mide {var_key}")
            elif self._repo.has_readings(key, var_key):
                report.add(
                    "remove_variables",
                    f"{var_key} ya tiene lecturas de este sensor; no se puede quitar (se perdería su significado)",
                )
        self._raise(report)
        if not values and not changes.variables and not changes.remove_variables:
            raise InvalidValidationError("No hay cambios que guardar")
        self._repo.update_sensor(
            key, values, [self._clean(v) for v in changes.variables], changes.remove_variables
        )
        return self.get_sensor(key)

    # -- eliminar ------------------------------------------------------------------------------------

    def delete_sensor(self, key: str) -> None:
        sensor = self.get_sensor(key)
        if sensor.station_count > 0:
            raise ResourceConflictError(
                f"No se puede eliminar: lo usan {sensor.station_count} estación(es)",
                {"station_count": sensor.station_count},
            )
        if self._repo.has_assignment_history(key) or self._repo.has_readings(key):
            raise ResourceConflictError(
                "El sensor tiene historial (estaciones o lecturas anteriores); no se elimina, solo se desactiva",
                {"hint": "deactivate"},
            )
        self._repo.delete_sensor(key)


class SensorAssignmentService:
    def __init__(
        self,
        catalog: SqlCatalogRepository,
        stations: SqlStationRepository,
        events: AlertEvents,
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._catalog = catalog
        self._stations = stations
        self._events = events
        self._now = now_fn

    def _station(self, station_id: int):
        station = self._stations.get(station_id)
        if station is None or not sm.visible_to_admin_list(station.state):
            raise ResourceNotFoundError("Estación no encontrada")
        return station

    def list_for_station(self, station_id: int) -> list[SensorRecord]:
        self._station(station_id)
        assigned = set(self._catalog.assigned_sensor_keys(station_id))
        return [s for s in self._catalog.list_sensors() if s.key in assigned]

    def assign(self, admin: AdminPrincipal, station_id: int, keys: list[str]) -> list[SensorRecord]:
        station = self._station(station_id)
        keys = list(dict.fromkeys(keys or []))
        if not keys:
            raise InvalidValidationError(
                "Seleccione al menos un sensor",
                {"fields": {"sensors": "Seleccione al menos un sensor"}},
            )
        available = {s.key: s for s in self._catalog.list_sensors(only_active=True)}
        unknown = [k for k in keys if k not in available]
        if unknown:
            raise InvalidValidationError(
                "Hay sensores que no existen o están desactivados",
                {"fields": {"sensors": f"No disponibles en el catálogo: {', '.join(unknown)}"}},
            )
        already = set(self._catalog.assigned_sensor_keys(station_id))
        new = [k for k in keys if k not in already]
        if not new:
            raise ResourceConflictError("La estación ya tiene esos sensores")
        self._catalog.assign_sensors(station_id, new, self._now())
        self._events.record_event(
            AlertKind.STATION_SENSORS,
            station_id,
            admin.id,
            f"Se agregaron sensores a la estación {station.code}: {', '.join(new)}",
        )
        return self.list_for_station(station_id)

    def retire(self, admin: AdminPrincipal, station_id: int, key: str) -> list[SensorRecord]:
        station = self._station(station_id)
        assigned = self._catalog.assigned_sensor_keys(station_id)
        if key not in assigned:
            raise ResourceNotFoundError("La estación no tiene ese sensor")
        if len(assigned) == 1:
            raise InvalidValidationError(
                "Una estación debe conservar al menos un sensor",
                {"fields": {"sensors": "Una estación debe conservar al menos un sensor"}},
            )
        self._catalog.retire_sensor(station_id, key, self._now())  # las lecturas se conservan
        self._events.record_event(
            AlertKind.STATION_SENSORS,
            station_id,
            admin.id,
            f"Se retiró el sensor {key} de la estación {station.code}",
        )
        return self.list_for_station(station_id)
