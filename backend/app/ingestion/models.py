"""Modelos de dominio de la ingesta (F2.2). No dependen de la base de datos."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from app.formats.definition import FormatDefinition


class StationState(StrEnum):
    """Estados de una estación (especificación §2.2)."""

    NO_DATA = "NoData"
    ACTIVE = "Active"
    WARNING = "Warning"
    ERROR = "Error"
    INACTIVE = "Inactive"
    HIDDEN = "Hidden"
    DELETED = "Deleted"


# Solo se escuchan y almacenan los mensajes de estas estaciones (RN-38).
LISTENING_STATES = frozenset(
    {StationState.NO_DATA, StationState.ACTIVE, StationState.WARNING, StationState.ERROR}
)


class SensorState(StrEnum):
    """Estados de un sensor (especificación §2.4)."""

    OK = "Ok"
    WARNING = "Warning"
    OFFLINE = "Offline"


class AlertKind(StrEnum):
    """Tipos de alerta informativa que genera la ingesta (especificación §2.6)."""

    INVALID_MESSAGE = "Mensaje inválido"
    INVALID_TIMESTAMP = "Marca de tiempo inválida"
    OFFLINE = "Tiempo sin conexión"
    # Eventos de administración (RN-26): una alerta por acción, con el administrador.
    STATION_CREATED = "Creación de estación"
    STATION_EDITED = "Edición de estación"
    STATION_ENABLED = "Habilitación de estación"
    STATION_DISABLED = "Deshabilitación de estación"
    STATION_SHOWN = "Visualización de estación"
    STATION_DELETED = "Eliminación de estación"
    # Alertas por umbral (RN-10): su estado es Warning o Critical, no Informative.
    THRESHOLD_WARNING = "Umbral de advertencia superado"
    THRESHOLD_CRITICAL = "Umbral crítico superado"
    BROKER_DISCONNECTED = "Desconexión con el bróker"
    STATION_SENSORS = "Asignación o retiro de sensor"
    STATION_CREDENTIALS = "Regeneración de credenciales"


class AlertLevel(StrEnum):
    """Nivel de una alerta por umbral (RN-10)."""

    WARNING = "Warning"
    CRITICAL = "Critical"


@dataclass(frozen=True)
class Threshold:
    """Umbrales de una variable. Un valor los supera si es **mayor** que ellos (RN-10)."""

    warning: float
    critical: float


class Outcome(StrEnum):
    ACCEPTED = "accepted"  # se almacenó (total o parcialmente)
    REJECTED = "rejected"  # no se almacenó nada
    DISCARDED = "discarded"  # ni siquiera se registra: tópico inválido


class Reason(StrEnum):
    """Motivos de rechazo o descarte (se guardan como texto)."""

    TOPIC_INVALID = "topic_invalid"
    STATION_NOT_REGISTERED = "station_not_registered"
    STATION_NOT_LISTENING = "station_not_listening"
    TOO_LARGE = "too_large"
    INVALID_JSON = "invalid_json"
    SCHEMA_INVALID = "schema_invalid"
    IDENTITY_MISMATCH = "identity_mismatch"
    NO_ASSIGNED_SENSORS = "no_assigned_sensors"
    UNASSIGNED_SENSORS = "unassigned_sensors"  # parcial: solo se descartan esos valores
    OUT_OF_RANGE = "out_of_range"  # parcial


@dataclass(frozen=True)
class StationInfo:
    """Lo que la ingesta necesita saber de una estación registrada."""

    id: int
    code: str
    state: StationState
    # sensor -> variables asignadas (identificadores del catálogo)
    sensors: Mapping[str, frozenset[str]]
    last_message_at: datetime | None = None
    # Formato del mensaje de esta estación (V-27); None = formato base del contrato.
    format: FormatDefinition | None = None
    format_name: str | None = None

    @property
    def listening(self) -> bool:
        return self.state in LISTENING_STATES


@dataclass(frozen=True)
class VariableLimits:
    """Rango físico y valores centinela de una variable (catálogo, PA-04/PA-32).

    Con ``low`` y ``high`` en ``None`` no se valida el rango. Los valores
    centinela (por ejemplo ``-1`` en una variable donde no es un valor real)
    se tratan como falla del sensor (RN-16, PA-32).
    """

    low: float | None = None
    high: float | None = None
    sentinels: frozenset[float] = frozenset()


@dataclass(frozen=True)
class ReadingRow:
    station_id: int
    sensor: str
    variable: str
    instant: datetime  # UTC
    value: float | None
    error_code: int | None = None
    corrected: bool = False


@dataclass(frozen=True)
class ProcessingResult:
    outcome: Outcome
    reason: Reason | None = None
    stored: int = 0
    corrected: bool = False
    dropped: tuple[str, ...] = ()  # sensores o variables descartados
    failed_sensors: tuple[str, ...] = ()
    station_state: StationState | None = None
    detail: str = ""
    sensor_states: Mapping[str, SensorState] = field(default_factory=dict)
