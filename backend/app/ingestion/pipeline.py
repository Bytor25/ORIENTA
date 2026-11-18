"""Recepción y validación de lecturas (F2.2).

Orden de las comprobaciones (``docs/arquitectura/contrato_mqtt.md`` §6):

1. El tópico cumple el contrato.
2. La estación está registrada y se escucha (RN-38).
3. Tamaño y JSON.
4. Estructura según el esquema del contrato.
5. Identidad: el código del tópico y el del mensaje coinciden.
6. Sensores y variables asignados a la estación (los demás se descartan).
7. Marca de tiempo: se acepta, se convierte o se corrige (RN-33).
8. Valores: falla del sensor, valores centinela y rango físico.
9. Almacenamiento, estado de sensores y de la estación.

Reglas de alertas: los problemas del mensaje y de la marca de tiempo generan
**una alerta Informative por episodio**; una estación no registrada o que no se
escucha no genera alertas (RN-38) pero sí un registro de rechazo.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from datetime import timedelta
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from app.formats.interpreter import interpret
from app.ingestion.models import (
    AlertKind,
    AlertLevel,
    Outcome,
    ProcessingResult,
    ReadingRow,
    Reason,
    SensorState,
    StationInfo,
    Threshold,
    VariableLimits,
)
from app.ingestion.mqtt_client import IncomingMessage
from app.ingestion.ports import AlertEpisodes, IngestionStore, StationDirectory
from app.ingestion.states import compute_station_state
from app.ingestion.thresholds import level_for, station_alert_level
from app.ingestion.timestamps import DEFAULT_TOLERANCE, resolve_timestamp

LOGGER = logging.getLogger(__name__)

DEFAULT_MAX_BYTES = 4096
FRAGMENT_BYTES = 512
DEFAULT_SCHEMA_PATH = (
    Path(__file__).resolve().parents[3] / "contracts" / "mqtt" / "reading.schema.json"
)


def load_validator(path: str | Path = DEFAULT_SCHEMA_PATH) -> Draft202012Validator:
    schema = json.loads(Path(path).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def _fragment(payload: bytes) -> str:
    return payload[:FRAGMENT_BYTES].decode("utf-8", errors="replace")


class IngestionPipeline:
    def __init__(
        self,
        directory: StationDirectory,
        store: IngestionStore,
        alerts: AlertEpisodes,
        validator: Draft202012Validator | None = None,
        tolerance: timedelta = DEFAULT_TOLERANCE,
        max_bytes: int = DEFAULT_MAX_BYTES,
    ) -> None:
        self._directory = directory
        self._store = store
        self._alerts = alerts
        self._validator = validator or load_validator()
        self._tolerance = tolerance
        self._max_bytes = max_bytes

    # -- punto de entrada ----------------------------------------------------

    def handle(self, message: IncomingMessage) -> ProcessingResult:
        if message.station is None:
            LOGGER.warning("Tópico fuera del contrato: %s", message.topic)
            return ProcessingResult(Outcome.DISCARDED, Reason.TOPIC_INVALID)

        station = self._directory.get_station(message.station)
        if station is None:
            self._store.record_rejection(
                message.station,
                None,
                message.received_at,
                Reason.STATION_NOT_REGISTERED,
                _fragment(message.payload),
                message.topic,
            )
            return ProcessingResult(Outcome.REJECTED, Reason.STATION_NOT_REGISTERED)
        if not station.listening:
            # RN-38: no se almacenan sus datos ni se generan alertas.
            self._store.record_rejection(
                message.station,
                station.id,
                message.received_at,
                Reason.STATION_NOT_LISTENING,
                _fragment(message.payload),
                message.topic,
            )
            return ProcessingResult(Outcome.REJECTED, Reason.STATION_NOT_LISTENING)

        data, failure = self._parse(message, station)
        if failure is not None:
            reason, detail = failure
            return self._reject(message, station, reason, detail)
        assert data is not None  # noqa: S101

        if data["station"] != message.station:
            return self._reject(
                message,
                station,
                Reason.IDENTITY_MISMATCH,
                f"el mensaje dice {data['station']!r} y el tópico {message.station!r}",
            )
        return self._process(message, station, data)

    # -- pasos ----------------------------------------------------------------

    def _parse(
        self, message: IncomingMessage, station: StationInfo
    ) -> tuple[dict | None, tuple[Reason, str] | None]:
        if len(message.payload) > self._max_bytes:
            return None, (
                Reason.TOO_LARGE,
                f"{len(message.payload)} bytes (máximo {self._max_bytes})",
            )
        try:
            data = json.loads(message.payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            return None, (Reason.INVALID_JSON, str(exc))
        if station.format is not None:
            # Formato propio de la estación (V-27): se interpreta y se normaliza al contrato v1;
            # desde aquí la validación es la misma para cualquier formato.
            if not isinstance(data, dict):
                return None, (Reason.SCHEMA_INVALID, "el mensaje debe ser un objeto JSON")
            interpretation = interpret(station.format, data, message.station or "")
            data = interpretation.message
            if not data["sensors"]:
                detail = (
                    f"el formato '{station.format_name}' no encontró ningún valor en el mensaje"
                )
                if interpretation.missing:
                    detail += (
                        " (faltan: "
                        + ", ".join(path for _, _, path in interpretation.missing[:5])
                        + ")"
                    )
                if interpretation.problems:
                    detail += "; " + "; ".join(interpretation.problems[:3])
                return None, (Reason.SCHEMA_INVALID, detail)
        errors = sorted(self._validator.iter_errors(data), key=lambda e: list(e.path))
        if errors:
            first = errors[0]
            where = "/".join(str(p) for p in first.path) or "(raíz)"
            return None, (Reason.SCHEMA_INVALID, f"{where}: {first.message}")
        return data, None

    def _reject(
        self, message: IncomingMessage, station: StationInfo, reason: Reason, detail: str
    ) -> ProcessingResult:
        fragment = _fragment(message.payload)
        self._store.record_rejection(
            station.code,
            station.id,
            message.received_at,
            f"{reason}: {detail}",
            fragment,
            message.topic,
        )
        self._store.record_reception(station.id, message.received_at, False, False)
        self._alerts.open_episode(
            AlertKind.INVALID_MESSAGE,
            station.id,
            f"Mensaje rechazado de {station.code}: {detail}",
            {"reason": str(reason), "fragment": fragment[:200]},
        )
        return ProcessingResult(Outcome.REJECTED, reason, detail=detail)

    def _process(
        self, message: IncomingMessage, station: StationInfo, data: dict[str, Any]
    ) -> ProcessingResult:
        limits = self._directory.variable_limits()
        received_at = message.received_at

        # 6. Sensores y variables asignados: lo demás se descarta (HU-2.2.2).
        sensors_in: Mapping[str, Mapping[str, Any]] = data["sensors"]
        kept: dict[str, dict[str, Any]] = {}
        dropped: list[str] = []
        for sensor, values in sensors_in.items():
            assigned = station.sensors.get(sensor)
            if assigned is None:
                dropped.append(sensor)
                continue
            kept[sensor] = {}
            for variable, value in values.items():
                if variable == "error_code" or variable in assigned:
                    kept[sensor][variable] = value
                else:
                    dropped.append(f"{sensor}.{variable}")
        if not kept:
            return self._reject(
                message,
                station,
                Reason.NO_ASSIGNED_SENSORS,
                f"ningún sensor asignado a la estación; descartados: {sorted(dropped)}",
            )

        # 7. Marca de tiempo.
        stamp = resolve_timestamp(data["ts"], received_at, self._tolerance)

        # 8. Valores.
        rows: list[ReadingRow] = []
        failed: list[str] = []
        out_of_range: list[str] = []
        for sensor, values in kept.items():
            error_code = values.get("error_code") or 0
            # Un sensor sin ninguna variable asignada en el mensaje no entregó datos.
            sensor_failed = error_code > 0 or not any(k != "error_code" for k in values)
            for variable, value in values.items():
                if variable == "error_code":
                    continue
                if value is None:
                    sensor_failed = True  # no entrega la variable
                    continue
                # El rango del sensor tiene prioridad sobre el de la variable (V-25).
                rule: VariableLimits = (
                    limits.get((sensor, variable)) or limits.get(variable) or VariableLimits()
                )
                if value in rule.sentinels:
                    sensor_failed = True  # valor centinela = falla (PA-32)
                    continue
                if (rule.low is not None and value < rule.low) or (
                    rule.high is not None and value > rule.high
                ):
                    out_of_range.append(f"{sensor}.{variable}={value}")
                    continue  # regla provisional: no se almacena (PC-09)
                rows.append(
                    ReadingRow(
                        station.id,
                        sensor,
                        variable,
                        stamp.instant,
                        float(value),
                        corrected=stamp.corrected,
                    )
                )
            if sensor_failed:
                failed.append(sensor)

        # Umbrales (RN-10): nivel de cada valor, estado de los sensores y nivel de la estación.
        thresholds = self._directory.thresholds(station.id)
        row_levels: list[tuple[ReadingRow, Threshold | None, AlertLevel | None]] = []
        warning_sensors: set[str] = set()
        for row in rows:
            threshold = thresholds.get(row.variable)
            level = level_for(row.value, threshold) if row.value is not None else None
            row_levels.append((row, threshold, level))
            if level is not None:
                warning_sensors.add(row.sensor)

        # Offline si no envió datos o falló (RN-16); Warning si algún valor supera un umbral; si no, Ok.
        sensor_states: dict[str, SensorState] = {}
        for sensor in station.sensors:
            if sensor in failed or sensor not in kept:
                sensor_states[sensor] = SensorState.OFFLINE
            elif sensor in warning_sensors:
                sensor_states[sensor] = SensorState.WARNING
            else:
                sensor_states[sensor] = SensorState.OK
        alert_level = station_alert_level(level for _, _, level in row_levels)

        # 9. Almacenamiento y estado.
        self._store.save_readings(rows)
        self._store.record_reception(station.id, received_at, stamp.corrected, True)
        state = compute_station_state(sensor_states.values(), has_data=True)
        self._store.update_station(
            station.id,
            state=state,
            last_message_at=received_at,
            sensor_states=sensor_states,
            alert_level=alert_level,
        )
        self._sync_threshold_alerts(station, row_levels)

        # Alertas por episodio.
        if stamp.corrected:
            self._alerts.open_episode(
                AlertKind.INVALID_TIMESTAMP,
                station.id,
                f"Marca de tiempo inválida en {station.code}: {stamp.raw!r} ({stamp.reason}); "
                "se usó la hora de recepción"
                if stamp.reason != "converted"
                else f"Marca de tiempo en formato distinto en {station.code}: {stamp.raw!r}; se convirtió",
                {"received_ts": stamp.raw, "reason": stamp.reason},
            )
        else:
            self._alerts.close_episode(AlertKind.INVALID_TIMESTAMP, station.id)

        problems = dropped or out_of_range
        if dropped:
            self._store.record_rejection(
                station.code,
                station.id,
                received_at,
                f"{Reason.UNASSIGNED_SENSORS}: {sorted(dropped)}",
                _fragment(message.payload),
                message.topic,
            )
        if out_of_range:
            self._store.record_rejection(
                station.code,
                station.id,
                received_at,
                f"{Reason.OUT_OF_RANGE}: {sorted(out_of_range)}",
                _fragment(message.payload),
                message.topic,
            )
        if dropped:
            self._alerts.open_episode(
                AlertKind.INVALID_MESSAGE,
                station.id,
                f"{station.code} envió sensores o variables no asignados: {', '.join(sorted(dropped))}",
                {"reason": str(Reason.UNASSIGNED_SENSORS), "dropped": sorted(dropped)},
            )
        elif not problems:
            self._alerts.close_episode(AlertKind.INVALID_MESSAGE, station.id)

        # Llegó un mensaje válido: termina la desconexión, si la había.
        self._alerts.close_episode(AlertKind.OFFLINE, station.id)

        return ProcessingResult(
            Outcome.ACCEPTED,
            reason=Reason.UNASSIGNED_SENSORS
            if dropped
            else (Reason.OUT_OF_RANGE if out_of_range else None),
            stored=len(rows),
            corrected=stamp.corrected,
            dropped=tuple(sorted(dropped)),
            failed_sensors=tuple(sorted(failed)),
            station_state=state,
            detail="; ".join(out_of_range),
            sensor_states=sensor_states,
        )

    # -- alertas por umbral (HU-2.6.2) --------------------------------------------------------

    def _sync_threshold_alerts(
        self,
        station: StationInfo,
        row_levels: list[tuple[ReadingRow, Threshold | None, AlertLevel | None]],
    ) -> None:
        """Una alerta por episodio y por (sensor, variable): se abre al superar un umbral y se cierra
        al normalizarse; si el nivel cambia, se cierra la anterior y se abre la nueva (PA-34).
        Solo se consulta o se escribe cuando algo cambió respecto de lo que hay abierto."""
        open_levels = self._alerts.open_threshold_levels(station.id)
        for row, threshold, level in row_levels:
            key = (row.sensor, row.variable)
            if open_levels.get(key) == level:
                continue  # nada cambió
            if level is None:
                self._alerts.sync_threshold_alert(
                    station.id, row.sensor, row.variable, None, "", lambda: {}
                )
                continue
            assert threshold is not None  # noqa: S101
            limit = threshold.critical if level is AlertLevel.CRITICAL else threshold.warning
            name = "crítico" if level is AlertLevel.CRITICAL else "de advertencia"
            self._alerts.sync_threshold_alert(
                station.id,
                row.sensor,
                row.variable,
                level,
                f"{row.variable} del sensor {row.sensor} en {station.code}: {row.value:g} supera el umbral {name} ({limit:g})",
                lambda r=row, t=threshold, lv=level: self._threshold_evidence(station, r, t, lv),
            )

    def _threshold_evidence(
        self, station: StationInfo, row: ReadingRow, threshold: Threshold, level: AlertLevel
    ) -> dict[str, Any]:
        """Foto fija de los últimos 10 registros del sensor en la banda de la alerta (RQ-76, V-17):
        entre el umbral de advertencia y el crítico (*Warning*) o sobre el crítico (*Critical*)."""
        above, up_to = (
            (threshold.warning, threshold.critical)
            if level is AlertLevel.WARNING
            else (threshold.critical, None)
        )
        readings = self._store.recent_readings(
            station.id, row.sensor, row.variable, above, up_to, 10
        )
        return {
            "sensor": row.sensor,
            "variable": row.variable,
            "level": level.value,
            "value": row.value,
            "threshold": threshold.critical if level is AlertLevel.CRITICAL else threshold.warning,
            "readings": [
                {"time": instant.isoformat(), "value": value} for instant, value in readings
            ],
        }
