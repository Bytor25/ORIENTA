"""Interfaces (puertos) que usa la ingesta. Las implementan la base de datos
(``app.db.store``) y el almacén en memoria (``app.ingestion.memory``)."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Protocol

from app.ingestion.models import (
    AlertKind,
    AlertLevel,
    ReadingRow,
    SensorState,
    StationInfo,
    StationState,
    Threshold,
    VariableLimits,
)


class StationDirectory(Protocol):
    def get_station(self, code: str) -> StationInfo | None: ...

    def list_stations(self) -> list[StationInfo]: ...

    def variable_limits(self) -> Mapping[str | tuple[str, str], VariableLimits]: ...

    def thresholds(self, station_id: int) -> Mapping[str, Threshold]:
        """Umbrales vigentes de la estación por variable: el global, sobrescrito por el de la estación."""


class IngestionStore(Protocol):
    def save_readings(self, rows: list[ReadingRow]) -> None:
        """Guarda las lecturas; una lectura repetida (misma estación, sensor,
        variable y marca de tiempo) se ignora (QoS 1 puede duplicar)."""

    def record_reception(
        self, station_id: int, received_at: datetime, corrected: bool, valid: bool
    ) -> None:
        """Una fila por mensaje recibido: base de los huecos y de la desconexión."""

    def record_rejection(
        self,
        station_code: str | None,
        station_id: int | None,
        received_at: datetime,
        reason: str,
        fragment: str,
        topic: str,
    ) -> None: ...

    def update_station(
        self,
        station_id: int,
        *,
        state: StationState,
        last_message_at: datetime | None = None,
        sensor_states: Mapping[str, SensorState] | None = None,
        alert_level: str | None = None,
    ) -> None:
        """Actualiza el estado y, si se indica, la hora del último mensaje válido,
        el estado de los sensores y el nivel de alerta (color del mapa, RN-37).
        Fija el primer mensaje si aún no existe."""

    def recent_readings(
        self,
        station_id: int,
        sensor: str,
        variable: str,
        above: float,
        up_to: float | None,
        limit: int,
    ) -> list[tuple[datetime, float]]:
        """Últimas lecturas (de la más reciente a la más antigua) con ``above < valor <= up_to``
        (sin tope si ``up_to`` es None). Es la evidencia de una alerta por umbral (V-17)."""


class AlertEpisodes(Protocol):
    """Alertas *Informative* por episodio: una sola mientras dure el problema."""

    def open_episode(
        self, kind: AlertKind, station_id: int | None, description: str, evidence: dict
    ) -> bool:
        """Abre la alerta si no hay una abierta del mismo tipo y estación.
        Devuelve True solo si la creó."""

    def close_episode(self, kind: AlertKind, station_id: int | None) -> bool:
        """Cierra la alerta abierta, si existe. Devuelve True si cerró alguna."""

    def open_threshold_levels(self, station_id: int) -> Mapping[tuple[str, str], AlertLevel]:
        """Alertas por umbral abiertas de la estación, por ``(sensor, variable)``."""

    def sync_threshold_alert(
        self,
        station_id: int,
        sensor: str,
        variable: str,
        level: AlertLevel | None,
        description: str,
        evidence_factory,
    ) -> bool:
        """Deja abierta, para ese sensor y variable, una sola alerta del nivel indicado.

        Sin nivel (el valor volvió a lo normal) cierra la que haya. Si el nivel cambió
        (de *Warning* a *Critical* o al revés), cierra la anterior y abre la nueva. La
        evidencia se calcula solo cuando se abre una alerta. Devuelve True si abrió una."""
