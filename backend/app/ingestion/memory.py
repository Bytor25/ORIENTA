"""Almacén en memoria: sirve para las pruebas y para ejecutar la ingesta con el
simulador antes de tener la base de datos. **No persiste nada.**"""

from __future__ import annotations

import threading
from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime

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


@dataclass
class StoredAlert:
    kind: AlertKind
    station_id: int | None
    description: str
    evidence: dict
    closed: bool = False
    # Solo en las alertas por umbral:
    level: AlertLevel | None = None
    sensor: str | None = None
    variable: str | None = None


@dataclass
class Rejection:
    station_code: str | None
    station_id: int | None
    received_at: datetime
    reason: str
    fragment: str
    topic: str


class MemoryStore:
    """Implementa ``StationDirectory``, ``IngestionStore`` y ``AlertEpisodes``."""

    def __init__(
        self, limits: Mapping[str | tuple[str, str], VariableLimits] | None = None
    ) -> None:
        self._lock = threading.RLock()
        self._stations: dict[str, StationInfo] = {}
        self._limits = dict(limits or {})
        self.readings: dict[tuple, ReadingRow] = {}
        self.receptions: list[tuple[int, datetime, bool, bool]] = []
        self.rejections: list[Rejection] = []
        self.alerts: list[StoredAlert] = []
        self.sensor_states: dict[int, dict[str, SensorState]] = {}
        self.first_message_at: dict[int, datetime] = {}
        self.alert_levels: dict[int, str] = {}
        self._thresholds: dict[tuple[int | None, str], Threshold] = {}

    # -- configuración (pruebas y demostración) ------------------------------

    def add_station(
        self,
        station_id: int,
        code: str,
        sensors: Mapping[str, frozenset[str]],
        state: StationState = StationState.NO_DATA,
        last_message_at: datetime | None = None,
        format=None,
        format_name: str | None = None,
    ) -> StationInfo:
        station = StationInfo(
            station_id, code, state, dict(sensors), last_message_at, format, format_name
        )
        with self._lock:
            self._stations[code] = station
        return station

    @classmethod
    def demo(cls, count: int = 5) -> MemoryStore:
        """Estaciones ``est-001``… con los tres sensores iniciales, en *NoData*."""
        winsen = frozenset(
            [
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
            ]
        )
        sensors = {
            "winsen": winsen,
            "honeywell": frozenset({"pm10", "pm25", "pm1"}),
            "am2305b": frozenset({"temperature", "humidity"}),
        }
        store = cls()
        for i in range(1, count + 1):
            store.add_station(i, f"est-{i:03d}", sensors)
        return store

    # -- StationDirectory ----------------------------------------------------

    def get_station(self, code: str) -> StationInfo | None:
        with self._lock:
            return self._stations.get(code)

    def list_stations(self) -> list[StationInfo]:
        with self._lock:
            return list(self._stations.values())

    def set_threshold(
        self, variable: str, warning: float, critical: float, station_id: int | None = None
    ) -> None:
        """Define un umbral global (``station_id`` None) o de una estación."""
        self._thresholds[(station_id, variable)] = Threshold(warning, critical)

    def thresholds(self, station_id: int) -> Mapping[str, Threshold]:
        with self._lock:
            merged = {v: th for (sid, v), th in self._thresholds.items() if sid is None}
            merged.update({v: th for (sid, v), th in self._thresholds.items() if sid == station_id})
            return merged

    def variable_limits(self) -> Mapping[str | tuple[str, str], VariableLimits]:
        return self._limits

    # -- IngestionStore ------------------------------------------------------

    def save_readings(self, rows: list[ReadingRow]) -> None:
        with self._lock:
            for row in rows:
                key = (row.station_id, row.sensor, row.variable, row.instant)
                self.readings.setdefault(key, row)  # una lectura repetida se ignora

    def record_reception(
        self, station_id: int, received_at: datetime, corrected: bool, valid: bool
    ) -> None:
        with self._lock:
            self.receptions.append((station_id, received_at, corrected, valid))

    def record_rejection(
        self, station_code, station_id, received_at, reason, fragment, topic
    ) -> None:
        with self._lock:
            self.rejections.append(
                Rejection(station_code, station_id, received_at, reason, fragment, topic)
            )

    def update_station(
        self,
        station_id: int,
        *,
        state: StationState,
        last_message_at: datetime | None = None,
        sensor_states: Mapping[str, SensorState] | None = None,
        alert_level: str | None = None,
    ) -> None:
        with self._lock:
            if alert_level is not None:
                self.alert_levels[station_id] = alert_level
            for code, station in self._stations.items():
                if station.id != station_id:
                    continue
                updated = replace(
                    station,
                    state=state,
                    last_message_at=last_message_at or station.last_message_at,
                )
                self._stations[code] = updated
                if last_message_at is not None:
                    self.first_message_at.setdefault(station_id, last_message_at)
                if sensor_states is not None:
                    self.sensor_states[station_id] = dict(sensor_states)
                return

    def recent_readings(self, station_id, sensor, variable, above, up_to, limit):
        with self._lock:
            matching = [
                (r.instant, r.value)
                for r in self.readings.values()
                if (r.station_id, r.sensor, r.variable) == (station_id, sensor, variable)
                and r.value is not None
                and r.value > above
                and (up_to is None or r.value <= up_to)
            ]
        return sorted(matching, key=lambda item: item[0], reverse=True)[:limit]

    # -- AlertEpisodes -------------------------------------------------------

    def open_episode(
        self, kind: AlertKind, station_id: int | None, description: str, evidence: dict
    ) -> bool:
        with self._lock:
            for alert in self.alerts:
                if alert.kind == kind and alert.station_id == station_id and not alert.closed:
                    return False
            self.alerts.append(StoredAlert(kind, station_id, description, dict(evidence)))
            return True

    def close_episode(self, kind: AlertKind, station_id: int | None) -> bool:
        with self._lock:
            closed = False
            for alert in self.alerts:
                if alert.kind == kind and alert.station_id == station_id and not alert.closed:
                    alert.closed = True
                    closed = True
            return closed

    def open_threshold_levels(self, station_id: int) -> Mapping[tuple[str, str], AlertLevel]:
        with self._lock:
            return {
                (a.sensor, a.variable): a.level
                for a in self.alerts
                if a.station_id == station_id and a.level is not None and not a.closed
            }

    def sync_threshold_alert(
        self, station_id, sensor, variable, level, description, evidence_factory
    ) -> bool:
        with self._lock:
            current = next(
                (
                    a
                    for a in self.alerts
                    if a.station_id == station_id
                    and a.sensor == sensor
                    and a.variable == variable
                    and a.level is not None
                    and not a.closed
                ),
                None,
            )
            if current is not None and current.level == level:
                return False
            if current is not None:
                current.closed = True
            if level is None:
                return False
            kind = (
                AlertKind.THRESHOLD_CRITICAL
                if level is AlertLevel.CRITICAL
                else AlertKind.THRESHOLD_WARNING
            )
            self.alerts.append(
                StoredAlert(
                    kind,
                    station_id,
                    description,
                    evidence_factory(),
                    level=level,
                    sensor=sensor,
                    variable=variable,
                )
            )
            return True

    # -- consultas de ayuda para las pruebas ---------------------------------

    def open_alerts(self, kind: AlertKind | None = None) -> list[StoredAlert]:
        with self._lock:
            return [a for a in self.alerts if not a.closed and (kind is None or a.kind == kind)]

    def arrivals(self, station_id: int, valid_only: bool = False) -> list[datetime]:
        with self._lock:
            return [
                t
                for sid, t, _, ok in self.receptions
                if sid == station_id and (ok or not valid_only)
            ]
