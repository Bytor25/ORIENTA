"""Servicio de formatos del mensaje (HU-2.5.3, 2.5.4 y 2.5.5).

* **Guardar** un formato valida su estructura y que cada sensor y variable existan
  en el catálogo (``RG-13``): un formato inválido no se aplica. Cada guardado crea
  una **versión nueva** (con fecha y administrador); las anteriores no se editan y
  se puede **restaurar** una (crea otra versión con su contenido).
* **Probar** un formato interpreta un mensaje de ejemplo y muestra qué se reconoció,
  qué falta y qué falla, **sin guardar nada** (``RF-262``).
* Cada estación usa **un** formato (o el base, si ninguno) y sus mensajes se
  interpretan con la versión vigente (``RN-29``, ``RF-266``).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from app.auth.service import AdminPrincipal
from app.catalog.repository import SqlCatalogRepository
from app.core.exceptions import InvalidValidationError, ResourceNotFoundError
from app.formats.definition import DefinitionError, FormatDefinition, parse_definition
from app.formats.interpreter import interpret
from app.formats.repository import FormatRecord, SqlFormatRepository, VersionRecord
from app.ingestion.timestamps import DEFAULT_TOLERANCE, parse_timestamp
from app.stations import state_machine as sm
from app.stations.repository import SqlStationRepository

MAX_NAME = 64
MAX_DESCRIPTION = 1000
MAX_SAMPLE_BYTES = 8192


class FormatService:
    def __init__(
        self,
        formats: SqlFormatRepository,
        catalog: SqlCatalogRepository,
        stations: SqlStationRepository,
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._formats = formats
        self._catalog = catalog
        self._stations = stations
        self._now = now_fn

    # -- plantilla ---------------------------------------------------------------------------

    def base_template(self) -> dict[str, Any]:
        """Definición equivalente al formato base del contrato, a partir del catálogo.
        Sirve de punto de partida para escribir un formato propio."""
        sensors = self._catalog.list_sensors(only_active=True)
        return {
            "station": {"path": "station"},
            "timestamp": {"path": "ts", "format": "auto"},
            "values": [
                {"sensor": s.key, "variable": v.key, "path": f"sensors.{s.key}.{v.key}"}
                for s in sensors
                for v in s.variables
            ],
            "errors": [{"sensor": s.key, "path": f"sensors.{s.key}.error_code"} for s in sensors],
        }

    # -- validación ----------------------------------------------------------------------------

    def _validate(self, raw: Any) -> FormatDefinition:
        """Estructura + catálogo. Lanza ``InvalidValidationError`` con un mensaje por campo."""
        try:
            definition = parse_definition(raw)
        except DefinitionError as exc:
            raise InvalidValidationError(
                "El formato no es válido", {"fields": exc.problems}
            ) from exc
        catalog = {s.key: {v.key for v in s.variables} for s in self._catalog.list_sensors()}
        problems: dict[str, str] = {}
        for index, rule in enumerate(definition.values):
            if rule.sensor not in catalog:
                problems[f"values[{index}].sensor"] = (
                    f"el sensor {rule.sensor} no existe en el catálogo"
                )
            elif rule.variable not in catalog[rule.sensor]:
                problems[f"values[{index}].variable"] = (
                    f"el sensor {rule.sensor} no mide {rule.variable}"
                )
        for index, rule in enumerate(definition.errors):
            if rule.sensor not in catalog:
                problems[f"errors[{index}].sensor"] = (
                    f"el sensor {rule.sensor} no existe en el catálogo"
                )
        if problems:
            raise InvalidValidationError("El formato no es válido", {"fields": problems})
        return definition

    @staticmethod
    def _check_text(
        name: str | None, description: str | None, require_name: bool = True
    ) -> dict[str, str]:
        problems: dict[str, str] = {}
        if require_name and not (name or "").strip():
            problems["name"] = "El nombre es obligatorio"
        elif name and len(name.strip()) > MAX_NAME:
            problems["name"] = f"El nombre no puede pasar de {MAX_NAME} caracteres"
        if description and len(description) > MAX_DESCRIPTION:
            problems["description"] = (
                f"La descripción no puede pasar de {MAX_DESCRIPTION} caracteres"
            )
        return problems

    # -- crear, versionar y restaurar -----------------------------------------------------------------

    def create(
        self, admin: AdminPrincipal, name: str, description: str | None, definition: Any
    ) -> FormatRecord:
        problems = self._check_text(name, description)
        if not problems and self._formats.name_taken(name):
            problems["name"] = "Ya existe un formato con ese nombre"
        if problems:
            raise InvalidValidationError("Hay campos con errores", {"fields": problems})
        parsed = self._validate(definition)
        format_id = self._formats.create(
            name.strip(),
            (description or "").strip() or None,
            parsed.to_dict(),
            admin.id,
            self._now(),
        )
        return self.get(format_id)

    def new_version(self, admin: AdminPrincipal, format_id: int, definition: Any) -> FormatRecord:
        self.get(format_id)
        parsed = self._validate(definition)
        current = self._formats.get(format_id)
        if current and current.definition == parsed.to_dict():
            raise InvalidValidationError("No hay cambios respecto de la versión vigente")
        self._formats.add_version(format_id, parsed.to_dict(), admin.id, self._now())
        return self.get(format_id)

    def restore(self, admin: AdminPrincipal, format_id: int, number: int) -> FormatRecord:
        """Vuelve al contenido de una versión anterior creando una versión nueva (RG-13)."""
        self.get(format_id)
        version = next((v for v in self._formats.versions(format_id) if v.number == number), None)
        if version is None:
            raise ResourceNotFoundError("Versión no encontrada")
        self._validate(version.definition)  # el catálogo pudo cambiar desde entonces
        self._formats.add_version(format_id, version.definition, admin.id, self._now())
        return self.get(format_id)

    # -- consulta ----------------------------------------------------------------------------------------

    def get(self, format_id: int) -> FormatRecord:
        record = self._formats.get(format_id)
        if record is None:
            raise ResourceNotFoundError("Formato no encontrado")
        return record

    def list_formats(self) -> list[FormatRecord]:
        return self._formats.list_formats()

    def history(self, format_id: int) -> list[VersionRecord]:
        self.get(format_id)
        return self._formats.versions(format_id)

    # -- asignar a una estación ------------------------------------------------------------------------------

    def assign_to_station(self, station_id: int, format_id: int | None) -> None:
        station = self._stations.get(station_id)
        if station is None or not sm.visible_to_admin_list(station.state):
            raise ResourceNotFoundError("Estación no encontrada")
        if format_id is not None:
            self.get(format_id)
        self._formats.set_station_format(station_id, format_id)

    # -- probar -------------------------------------------------------------------------------------------------

    def test(
        self,
        sample: Any,
        definition: Any = None,
        format_id: int | None = None,
        station_code: str | None = None,
    ) -> dict[str, Any]:
        """Interpreta un mensaje de ejemplo. No guarda ninguna lectura (RF-262)."""
        result: dict[str, Any] = {
            "valid_definition": False,
            "definition_errors": {},
            "sample_error": None,
            "station": None,
            "timestamp": None,
            "recognized": [],
            "missing": [],
            "problems": [],
            "unassigned": [],
        }
        if definition is None:
            definition = self.get(format_id).definition if format_id is not None else None
        if definition is None:
            raise InvalidValidationError(
                "Indique el formato (definition) o su identificador (format_id)"
            )
        try:
            parsed = self._validate(definition)
        except InvalidValidationError as exc:
            result["definition_errors"] = exc.details.get("fields", {})
            return result
        result["valid_definition"] = True

        data = sample
        if isinstance(sample, str):
            if len(sample.encode("utf-8")) > MAX_SAMPLE_BYTES:
                result["sample_error"] = (
                    f"El mensaje de ejemplo es demasiado grande (máximo {MAX_SAMPLE_BYTES} bytes)"
                )
                return result
            try:
                data = json.loads(sample)
            except json.JSONDecodeError as exc:
                result["sample_error"] = (
                    f"El mensaje no es JSON válido: {exc.msg} (línea {exc.lineno}, columna {exc.colno})"
                )
                return result
        if not isinstance(data, dict):
            result["sample_error"] = "El mensaje de ejemplo debe ser un objeto JSON"
            return result

        topic_station = station_code or "est-prueba"
        interpretation = interpret(parsed, data, topic_station)
        result["recognized"] = [
            {"sensor": s, "variable": v, "value": value}
            for s, v, value in interpretation.recognized
        ]
        result["missing"] = [
            {"sensor": s, "variable": v, "path": p} for s, v, p in interpretation.missing
        ]
        result["problems"] = list(interpretation.problems)

        station_value = interpretation.message["station"]
        result["station"] = {
            "value": station_value,
            "found": interpretation.station_found,
            "matches_station": (station_value == station_code) if station_code else None,
        }
        instant, exact = parse_timestamp(interpretation.timestamp_raw)
        now = self._now()
        result["timestamp"] = {
            "raw": interpretation.timestamp_raw,
            "readable": instant is not None,
            "instant": instant.isoformat() if instant else None,
            "contract_format": bool(exact),  # ISO 8601 UTC con Z: no se marcaría como corregida
            "within_tolerance_of_now": bool(instant and abs(instant - now) <= DEFAULT_TOLERANCE),
        }
        if station_code:
            record = self._stations.get_by_code(station_code)
            if record is None:
                result["problems"].append(f"La estación {station_code} no existe")
            else:
                assigned = self._assigned_variables(record.id)
                for item in result["recognized"]:
                    if item["variable"] not in assigned.get(item["sensor"], set()):
                        result["unassigned"].append(f"{item['sensor']}.{item['variable']}")
        return result

    def _assigned_variables(self, station_id: int) -> dict[str, set[str]]:
        assigned_keys = set(self._catalog.assigned_sensor_keys(station_id))
        return {
            s.key: {v.key for v in s.variables}
            for s in self._catalog.list_sensors()
            if s.key in assigned_keys
        }
