"""Modelos del servicio de administración de estaciones."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime

from app.ingestion.models import StationState
from app.stations.broker import StationCredentials


@dataclass(frozen=True)
class StationRecord:
    id: int
    code: str
    name: str
    description: str | None
    address: str | None
    latitude: float | None
    longitude: float | None
    state: StationState
    version: int
    created_at: datetime | None
    created_by: uuid.UUID | None
    last_message_at: datetime | None
    alert_level: str = "Ninguno"
    deleted_at: datetime | None = None
    deleted_by: uuid.UUID | None = None
    delete_reason: str | None = None
    sensors: tuple[str, ...] = ()


@dataclass(frozen=True)
class DeletedStationRecord:
    """Una estación eliminada con quién la eliminó (V-18, RF-170)."""

    station: StationRecord
    deleted_by_name: str | None  # None si la cuenta se anonimizó (RN-20, PA-40)


@dataclass(frozen=True)
class NewStation:
    name: str
    latitude: float
    longitude: float
    sensors: list[str]
    description: str | None = None
    address: str | None = None
    code: str | None = (
        None  # opcional: por ejemplo, una estación casera; si no, la asigna la plataforma
    )
    network: str = "wifi"  # LoRa llega en fases futuras (PA-51)


@dataclass(frozen=True)
class StationChanges:
    """Campos editables de una estación (PA-07): nombre, ubicación y descripción."""

    version: int  # versión que el administrador estaba viendo (RQ-37)
    name: str | None = None
    description: str | None = None
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None


@dataclass(frozen=True)
class CreatedStation:
    station: StationRecord
    credentials: StationCredentials  # se muestran una sola vez (RN-28)


@dataclass(frozen=True)
class AreaBounds:
    """Zona en la que se espera encontrar las estaciones (RQ-39). Propuesta: ajustar
    si el investigador indica otra."""

    lat_min: float = 5.9
    lat_max: float = 6.4
    lon_min: float = -75.7
    lon_max: float = -75.1

    def contains(self, latitude: float, longitude: float) -> bool:
        return (
            self.lat_min <= latitude <= self.lat_max and self.lon_min <= longitude <= self.lon_max
        )


@dataclass
class ValidationReport:
    errors: dict[str, str] = field(default_factory=dict)

    def add(self, field_name: str, message: str) -> None:
        self.errors.setdefault(field_name, message)
