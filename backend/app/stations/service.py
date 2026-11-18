"""Servicio de administración de estaciones (HU-2.3.1, 2.3.3, 2.3.4 y 2.3.5).

Reglas que aplica:

* Crear: nombre, ubicación dentro de la zona esperada y al menos un sensor del
  catálogo (``RQ-58``, ``RQ-39``). La estación queda en *NoData* hasta su primer
  mensaje (``RF-133``, ``RN-15``) y se entregan **una sola vez** sus credenciales
  y su tópico (``RN-28``). *Nota:* la historia HU-2.3.1 dice "queda *Active*"; la
  especificación v6 dice *NoData*, que es lo que se implementa.
* Editar: nombre, ubicación y descripción (``PA-07``), con control de versión
  optimista (``RQ-37``).
* Deshabilitar, habilitar y mostrar: ver ``state_machine``. La plataforma deja de
  escuchar la estación y el bróker retira su permiso (``RN-38``, ``RQ-41``).
* Eliminar: motivo obligatorio y contraseña del administrador (``RN-13``); eliminación
  lógica: los datos se conservan (``RN-04``).
* Cada acción genera una alerta *Informative* con el administrador involucrado
  (``RN-26``). El texto de la alerta **no incluye el nombre** del administrador:
  solo su identificador, para que la anonimización de la cuenta no deje datos
  personales en las alertas (``RN-20``, ``RQ-52``).
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Protocol

from app.auth.service import AdminPrincipal
from app.core.exceptions import InvalidValidationError, ResourceNotFoundError
from app.ingestion.models import AlertKind
from app.stations import state_machine as sm
from app.stations.broker import BrokerAdmin, StationCredentials
from app.stations.models import (
    AreaBounds,
    CreatedStation,
    DeletedStationRecord,
    NewStation,
    StationChanges,
    StationRecord,
    ValidationReport,
)
from app.stations.repository import SqlStationRepository

LOGGER = logging.getLogger(__name__)

CODE_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{2,31}$")  # mismo patrón que el contrato MQTT
MAX_NAME = 128
MAX_DESCRIPTION = 2000
MAX_ADDRESS = 500
MAX_REASON = 1000


class AlertEvents(Protocol):
    def record_event(
        self, kind: AlertKind, station_id: int | None, admin_id, description: str
    ) -> None: ...


class PasswordVerifier(Protocol):
    def verify_password(self, admin_id, password: str) -> bool: ...


class StationAdminService:
    def __init__(
        self,
        repository: SqlStationRepository,
        broker: BrokerAdmin,
        events: AlertEvents,
        passwords: PasswordVerifier,
        area: AreaBounds | None = None,
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._repo = repository
        self._broker = broker
        self._events = events
        self._passwords = passwords
        self._area = area or AreaBounds()
        self._now = now_fn

    # -- validación -------------------------------------------------------------

    def _check_location(
        self, report: ValidationReport, latitude: float | None, longitude: float | None
    ) -> None:
        if latitude is None or longitude is None:
            report.add(
                "location",
                "La ubicación es obligatoria (dirección, coordenadas o punto en el mapa)",
            )
            return
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            report.add("location", "Las coordenadas están fuera de rango")
        elif not self._area.contains(latitude, longitude):
            report.add("location", "La ubicación está fuera de la zona esperada; verifíquela")

    @staticmethod
    def _raise(report: ValidationReport) -> None:
        if report.errors:
            raise InvalidValidationError("Hay campos con errores", {"fields": report.errors})

    # -- crear ---------------------------------------------------------------------

    def create(self, admin: AdminPrincipal, data: NewStation) -> CreatedStation:
        report = ValidationReport()
        name = (data.name or "").strip()
        if not name:
            report.add("name", "El nombre es obligatorio")
        elif len(name) > MAX_NAME:
            report.add("name", f"El nombre no puede pasar de {MAX_NAME} caracteres")
        if data.description and len(data.description) > MAX_DESCRIPTION:
            report.add(
                "description", f"La descripción no puede pasar de {MAX_DESCRIPTION} caracteres"
            )
        if data.address and len(data.address) > MAX_ADDRESS:
            report.add("address", f"La dirección no puede pasar de {MAX_ADDRESS} caracteres")
        self._check_location(report, data.latitude, data.longitude)
        if data.network != "wifi":
            report.add(
                "network",
                "En la primera fase todas las estaciones usan WiFi (LoRa llega en fases futuras)",
            )
        sensors = list(dict.fromkeys(data.sensors or []))  # sin repetidos, conserva el orden
        if not sensors:
            report.add("sensors", "Seleccione al menos un sensor")
        else:
            unknown = self._repo.unknown_sensors(sensors)
            if unknown:
                report.add(
                    "sensors", f"Sensores que no existen en el catálogo: {', '.join(unknown)}"
                )
        code = data.code
        if code is not None:
            if not CODE_PATTERN.match(code):
                report.add("code", "El código usa minúsculas, números y guion (3 a 32 caracteres)")
            elif self._repo.code_exists(code):
                report.add("code", "Ya existe una estación con ese código")
        self._raise(report)

        code = code or self._repo.next_code()
        # El bróker primero: si falla, no se crea nada. Si falla después el guardado,
        # se retira lo creado en el bróker (la operación es idempotente).
        credentials = self._broker.create_credentials(code)
        try:
            record = self._repo.create(
                code=code,
                name=name,
                description=(data.description or "").strip() or None,
                address=(data.address or "").strip() or None,
                latitude=data.latitude,
                longitude=data.longitude,
                sensors=sensors,
                created_by=admin.id,
                credential_user=credentials.username,
                credential_synced=credentials.broker_synced,
                now=self._now(),
            )
        except Exception:
            self._broker.revoke(code)
            raise
        self._events.record_event(
            AlertKind.STATION_CREATED, record.id, admin.id, f"Se creó la estación {record.code}"
        )
        return CreatedStation(record, credentials)

    # -- consultar -------------------------------------------------------------------

    def get(self, station_id: int) -> StationRecord:
        record = self._repo.get(station_id)
        if record is None or not sm.visible_to_admin_list(record.state):
            raise ResourceNotFoundError("Estación no encontrada")
        return record

    def list_for_admin(self) -> list[StationRecord]:
        """Todas menos las eliminadas; las ocultas se incluyen (V-03, RF-29)."""
        return self._repo.list_stations(include_hidden=True, include_deleted=False)

    def list_deleted(self) -> list[DeletedStationRecord]:
        """V-18: las estaciones eliminadas con su motivo, fecha y responsable (RF-170)."""
        return self._repo.list_deleted()

    # -- editar ------------------------------------------------------------------------

    def update(
        self, admin: AdminPrincipal, station_id: int, changes: StationChanges
    ) -> StationRecord:
        current = self.get(station_id)
        report = ValidationReport()
        values: dict = {}
        if changes.name is not None:
            name = changes.name.strip()
            if not name:
                report.add("name", "El nombre es obligatorio")
            elif len(name) > MAX_NAME:
                report.add("name", f"El nombre no puede pasar de {MAX_NAME} caracteres")
            else:
                values["nombre"] = name
        if changes.description is not None:
            if len(changes.description) > MAX_DESCRIPTION:
                report.add(
                    "description", f"La descripción no puede pasar de {MAX_DESCRIPTION} caracteres"
                )
            else:
                values["descripcion"] = changes.description.strip() or None
        if changes.address is not None:
            if len(changes.address) > MAX_ADDRESS:
                report.add("address", f"La dirección no puede pasar de {MAX_ADDRESS} caracteres")
            else:
                values["direccion"] = changes.address.strip() or None
        if changes.latitude is not None or changes.longitude is not None:
            lat = changes.latitude if changes.latitude is not None else current.latitude
            lon = changes.longitude if changes.longitude is not None else current.longitude
            self._check_location(report, lat, lon)
            values["latitud"], values["longitud"] = lat, lon
        self._raise(report)
        if not values:
            raise InvalidValidationError("No hay cambios que guardar")
        record = self._repo.update(station_id, changes.version, values)
        self._events.record_event(
            AlertKind.STATION_EDITED, station_id, admin.id, f"Se editó la estación {record.code}"
        )
        return record

    # -- estado -------------------------------------------------------------------------

    def disable(self, admin: AdminPrincipal, station_id: int, hide: bool = False) -> StationRecord:
        current = self.get(station_id)
        target = sm.after_disable(current.state, hide)
        record = self._repo.transition(station_id, current.state, target)
        self._broker.suspend(record.code)  # RN-38: deja de aceptar sus mensajes
        self._events.record_event(
            AlertKind.STATION_DISABLED,
            station_id,
            admin.id,
            f"Se deshabilitó la estación {record.code}" + (" y se ocultó del mapa" if hide else ""),
        )
        return record

    def enable(self, admin: AdminPrincipal, station_id: int) -> StationRecord:
        current = self.get(station_id)
        target = sm.after_enable(current.state)
        record = self._repo.transition(station_id, current.state, target)
        self._broker.resume(record.code)
        self._events.record_event(
            AlertKind.STATION_ENABLED,
            station_id,
            admin.id,
            f"Se habilitó la estación {record.code}",
        )
        return record

    def show(self, admin: AdminPrincipal, station_id: int) -> StationRecord:
        current = self.get(station_id)
        target = sm.after_show(current.state)
        record = self._repo.transition(station_id, current.state, target)
        self._events.record_event(
            AlertKind.STATION_SHOWN,
            station_id,
            admin.id,
            f"Se mostró en el mapa la estación {record.code} (sigue deshabilitada)",
        )
        return record

    # -- eliminar -----------------------------------------------------------------------

    def delete(
        self, admin: AdminPrincipal, station_id: int, reason: str, password: str
    ) -> StationRecord:
        report = ValidationReport()
        reason = (reason or "").strip()
        if not reason:
            report.add("reason", "El motivo de eliminación es obligatorio")
        elif len(reason) > MAX_REASON:
            report.add("reason", f"El motivo no puede pasar de {MAX_REASON} caracteres")
        if not password:
            report.add("password", "La contraseña es obligatoria")
        self._raise(report)
        current = self.get(station_id)
        target = sm.after_delete(current.state)
        if not self._passwords.verify_password(admin.id, password):
            raise InvalidValidationError(
                "Contraseña incorrecta", {"fields": {"password": "Contraseña incorrecta"}}
            )
        now = self._now()
        record = self._repo.transition(
            station_id,
            current.state,
            target,
            {"eliminada_en": now, "eliminada_por": admin.id, "motivo_eliminacion": reason},
        )
        # Los datos históricos se conservan (RN-04); solo se retira el acceso al bróker.
        self._broker.revoke(record.code)
        self._repo.revoke_credential(station_id, now)
        self._events.record_event(
            AlertKind.STATION_DELETED, station_id, admin.id, f"Se eliminó la estación {record.code}"
        )
        return record

    # -- regenerar credenciales (V-28) ---------------------------------------------------

    def regenerate_credentials(
        self, admin: AdminPrincipal, station_id: int, password: str
    ) -> StationCredentials:
        """Genera credenciales nuevas; las anteriores dejan de funcionar de inmediato
        (RF-271). Exige la contraseña del administrador y las muestra una sola vez."""
        if not password:
            raise InvalidValidationError(
                "La contraseña es obligatoria",
                {"fields": {"password": "La contraseña es obligatoria"}},
            )
        current = self.get(station_id)
        if not self._passwords.verify_password(admin.id, password):
            raise InvalidValidationError(
                "Contraseña incorrecta", {"fields": {"password": "Contraseña incorrecta"}}
            )
        credentials = self._broker.regenerate_credentials(current.code)
        self._repo.mark_credential_regenerated(station_id, credentials.broker_synced, self._now())
        self._events.record_event(
            AlertKind.STATION_CREDENTIALS,
            station_id,
            admin.id,
            f"Se regeneraron las credenciales de la estación {current.code}",
        )
        return credentials
