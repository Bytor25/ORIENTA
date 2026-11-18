"""Implementación SQL de los puertos de la ingesta (``StationDirectory``,
``IngestionStore`` y ``AlertEpisodes``) con SQLAlchemy Core.

Probada con SQLite en memoria; **pendiente de probar contra PostgreSQL con
TimescaleDB** (``SPK-03``). Las diferencias entre ambos están aisladas en
``_insert_ignore`` y en el manejo de las fechas.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Mapping
from datetime import UTC, datetime

import sqlalchemy as sa
from sqlalchemy.pool import StaticPool

from app.db import tables as t
from app.formats.definition import DefinitionError, FormatDefinition, parse_definition
from app.ingestion.gaps import DEFAULT_GAP_THRESHOLD, Gap, find_gaps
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

LOGGER = logging.getLogger(__name__)


def normalize_url(url: str) -> str:
    """Acepta ``postgresql://`` y lo lleva al controlador psycopg 3."""
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    return url


def create_engine_from_url(url: str) -> sa.Engine:
    url = normalize_url(url)
    if url.startswith("sqlite") and ":memory:" in url:
        return sa.create_engine(
            url, connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
    return sa.create_engine(url, pool_pre_ping=True)


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)


def _aware(moment: datetime | None) -> datetime | None:
    """SQLite devuelve fechas sin zona horaria; todas se guardan en UTC."""
    if moment is None:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


class SqlStore:
    def __init__(
        self,
        engine: sa.Engine,
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._engine = engine
        self._now = now_fn
        self._lock = threading.Lock()
        self._variable_ids: dict[str, int] = {}
        self._sensor_ids: dict[str, int] = {}

    # -- utilidades -----------------------------------------------------------

    def _insert_ignore(self, table: sa.Table):
        """INSERT … ON CONFLICT DO NOTHING (PostgreSQL y SQLite)."""
        name = self._engine.dialect.name
        if name == "postgresql":
            from sqlalchemy.dialects.postgresql import insert
        elif name == "sqlite":
            from sqlalchemy.dialects.sqlite import insert
        else:  # pragma: no cover
            raise NotImplementedError(f"Dialecto no soportado: {name}")
        return insert(table).on_conflict_do_nothing()

    def _ids(self, conn: sa.Connection) -> tuple[dict[str, int], dict[str, int]]:
        with self._lock:
            if not self._variable_ids or not self._sensor_ids:
                self._variable_ids = {
                    r.clave: r.id
                    for r in conn.execute(sa.select(t.variable.c.id, t.variable.c.clave))
                }
                self._sensor_ids = {
                    r.clave: r.id
                    for r in conn.execute(
                        sa.select(t.sensor_catalogo.c.id, t.sensor_catalogo.c.clave)
                    )
                }
            return self._variable_ids, self._sensor_ids

    # -- StationDirectory -----------------------------------------------------

    def _assigned(
        self, conn: sa.Connection, station_ids: list[int]
    ) -> dict[int, dict[str, set[str]]]:
        if not station_ids:
            return {}
        rows = conn.execute(
            sa.select(
                t.estacion_sensor.c.estacion_id, t.sensor_catalogo.c.clave, t.variable.c.clave
            )
            .select_from(
                t.estacion_sensor.join(
                    t.sensor_catalogo, t.sensor_catalogo.c.id == t.estacion_sensor.c.sensor_id
                )
                .join(t.sensor_variable, t.sensor_variable.c.sensor_id == t.sensor_catalogo.c.id)
                .join(t.variable, t.variable.c.id == t.sensor_variable.c.variable_id)
            )
            .where(
                t.estacion_sensor.c.estacion_id.in_(station_ids),
                t.estacion_sensor.c.retirado_en.is_(None),
            )
        )
        result: dict[int, dict[str, set[str]]] = {sid: {} for sid in station_ids}
        for station_id, sensor, variable in rows:
            result[station_id].setdefault(sensor, set()).add(variable)
        # Un sensor asignado sin variables en el catálogo igual cuenta como asignado.
        for sid, sensor in conn.execute(
            sa.select(t.estacion_sensor.c.estacion_id, t.sensor_catalogo.c.clave)
            .select_from(
                t.estacion_sensor.join(
                    t.sensor_catalogo, t.sensor_catalogo.c.id == t.estacion_sensor.c.sensor_id
                )
            )
            .where(
                t.estacion_sensor.c.estacion_id.in_(station_ids),
                t.estacion_sensor.c.retirado_en.is_(None),
            )
        ):
            result[sid].setdefault(sensor, set())
        return result

    def _stations(self, conn: sa.Connection, where=None) -> list[StationInfo]:
        query = sa.select(
            t.estacion.c.id,
            t.estacion.c.codigo,
            t.estacion.c.estado,
            t.estacion.c.ultimo_mensaje_en,
            t.estacion.c.formato_id,
        )
        if where is not None:
            query = query.where(where)
        rows = conn.execute(query).all()
        assigned = self._assigned(conn, [r.id for r in rows])
        formats = self._formats(conn, {r.formato_id for r in rows if r.formato_id})
        return [
            StationInfo(
                id=r.id,
                code=r.codigo,
                state=StationState(r.estado),
                sensors={s: frozenset(v) for s, v in assigned.get(r.id, {}).items()},
                last_message_at=_aware(r.ultimo_mensaje_en),
                format=formats.get(r.formato_id, (None, None))[0] if r.formato_id else None,
                format_name=formats.get(r.formato_id, (None, None))[1] if r.formato_id else None,
            )
            for r in rows
        ]

    @staticmethod
    def _formats(
        conn: sa.Connection, format_ids: set[int]
    ) -> dict[int, tuple[FormatDefinition, str]]:
        """Versión vigente de cada formato en uso. Una definición guardada que ya no se pueda
        leer se registra y se ignora (la estación vuelve al formato base y sus mensajes se
        rechazarán, en lugar de interpretarse mal)."""
        if not format_ids:
            return {}
        found: dict[int, tuple[FormatDefinition, str]] = {}
        for row in conn.execute(
            sa.select(
                t.formato_mensaje.c.id, t.formato_mensaje.c.nombre, t.formato_version.c.definicion
            )
            .select_from(
                t.formato_mensaje.join(
                    t.formato_version, t.formato_version.c.formato_id == t.formato_mensaje.c.id
                )
            )
            .where(t.formato_mensaje.c.id.in_(format_ids), t.formato_version.c.activa.is_(True))
        ):
            try:
                found[row.id] = (parse_definition(row.definicion), row.nombre)
            except DefinitionError:
                LOGGER.exception("La versión vigente del formato %s no es válida", row.nombre)
        return found

    def get_station(self, code: str) -> StationInfo | None:
        with self._engine.connect() as conn:
            found = self._stations(conn, t.estacion.c.codigo == code)
        return found[0] if found else None

    def list_stations(self) -> list[StationInfo]:
        with self._engine.connect() as conn:
            return self._stations(conn, t.estacion.c.estado != StationState.DELETED.value)

    def variable_limits(self) -> Mapping[str | tuple[str, str], VariableLimits]:
        """Rango y valor centinela por variable y, cuando el sensor define el suyo, por
        ``(sensor, variable)`` (V-25). La ingesta busca primero el del sensor."""
        with self._engine.connect() as conn:
            rows = conn.execute(
                sa.select(
                    t.variable.c.clave,
                    t.variable.c.minimo_fisico,
                    t.variable.c.maximo_fisico,
                    t.variable.c.valor_centinela,
                )
            ).all()
            limits: dict[str | tuple[str, str], VariableLimits] = {
                r.clave: VariableLimits(
                    r.minimo_fisico,
                    r.maximo_fisico,
                    frozenset() if r.valor_centinela is None else frozenset({r.valor_centinela}),
                )
                for r in rows
            }
            for r in conn.execute(
                sa.select(
                    t.sensor_catalogo.c.clave.label("sensor"),
                    t.variable.c.clave.label("variable"),
                    t.sensor_variable.c.minimo_fisico.label("lo"),
                    t.sensor_variable.c.maximo_fisico.label("hi"),
                )
                .select_from(
                    t.sensor_variable.join(
                        t.sensor_catalogo, t.sensor_catalogo.c.id == t.sensor_variable.c.sensor_id
                    ).join(t.variable, t.variable.c.id == t.sensor_variable.c.variable_id)
                )
                .where(
                    sa.or_(
                        t.sensor_variable.c.minimo_fisico.is_not(None),
                        t.sensor_variable.c.maximo_fisico.is_not(None),
                    )
                )
            ):
                base = limits.get(r.variable, VariableLimits())
                limits[(r.sensor, r.variable)] = VariableLimits(
                    r.lo if r.lo is not None else base.low,
                    r.hi if r.hi is not None else base.high,
                    base.sentinels,
                )
            return limits

    def thresholds(self, station_id: int) -> Mapping[str, Threshold]:
        """Umbral global de cada variable, sobrescrito por el de la estación si existe (PA-24)."""
        with self._engine.connect() as conn:
            rows = conn.execute(
                sa.select(
                    t.variable.c.clave,
                    t.umbral.c.estacion_id,
                    t.umbral.c.advertencia,
                    t.umbral.c.critico,
                )
                .select_from(t.umbral.join(t.variable, t.variable.c.id == t.umbral.c.variable_id))
                .where(
                    sa.or_(t.umbral.c.estacion_id.is_(None), t.umbral.c.estacion_id == station_id)
                )
            ).all()
        merged: dict[str, Threshold] = {}
        for row in sorted(rows, key=lambda r: r.estacion_id is not None):  # primero los globales
            merged[row.clave] = Threshold(row.advertencia, row.critico)
        return merged

    # -- IngestionStore --------------------------------------------------------

    def save_readings(self, rows: list[ReadingRow]) -> None:
        if not rows:
            return
        with self._engine.begin() as conn:
            variable_ids, sensor_ids = self._ids(conn)
            values = [
                {
                    "tiempo": _utc(r.instant),
                    "estacion_id": r.station_id,
                    "sensor_id": sensor_ids[r.sensor],
                    "variable_id": variable_ids[r.variable],
                    "valor": r.value,
                    "codigo_error": r.error_code,
                    "corregida": r.corrected,
                }
                for r in rows
            ]
            conn.execute(self._insert_ignore(t.lectura), values)

    def record_reception(
        self, station_id: int, received_at: datetime, corrected: bool, valid: bool
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                self._insert_ignore(t.recepcion),
                {
                    "recibido_en": _utc(received_at),
                    "estacion_id": station_id,
                    "corregida": corrected,
                    "valida": valid,
                },
            )

    def record_rejection(
        self, station_code, station_id, received_at, reason, fragment, topic
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.insert(t.mensaje_rechazado).values(
                    estacion_codigo=station_code,
                    estacion_id=station_id,
                    recibido_en=_utc(received_at),
                    motivo=reason,
                    fragmento=fragment,
                    topico=topic,
                )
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
        with self._engine.begin() as conn:
            values: dict = {"estado": state.value}
            if alert_level is not None:
                values["nivel_alerta"] = alert_level
            if last_message_at is not None:
                arrival = _utc(last_message_at)
                values["ultimo_mensaje_en"] = arrival
                values["primer_mensaje_en"] = sa.func.coalesce(
                    t.estacion.c.primer_mensaje_en, arrival
                )
            conn.execute(
                sa.update(t.estacion).where(t.estacion.c.id == station_id).values(**values)
            )
            if sensor_states:
                _, sensor_ids = self._ids(conn)
                for sensor, sensor_state in sensor_states.items():
                    sensor_id = sensor_ids.get(sensor)
                    if sensor_id is None:
                        continue
                    sensor_values: dict = {"estado": sensor_state.value}
                    if last_message_at is not None and sensor_state is not SensorState.OFFLINE:
                        sensor_values["ultimo_dato_en"] = _utc(last_message_at)
                    conn.execute(
                        sa.update(t.estacion_sensor)
                        .where(
                            t.estacion_sensor.c.estacion_id == station_id,
                            t.estacion_sensor.c.sensor_id == sensor_id,
                        )
                        .values(**sensor_values)
                    )

    def recent_readings(
        self,
        station_id: int,
        sensor: str,
        variable: str,
        above: float,
        up_to: float | None,
        limit: int,
    ) -> list[tuple[datetime, float]]:
        with self._engine.connect() as conn:
            variable_ids, sensor_ids = self._ids(conn)
            conditions = [
                t.lectura.c.estacion_id == station_id,
                t.lectura.c.sensor_id == sensor_ids[sensor],
                t.lectura.c.variable_id == variable_ids[variable],
                t.lectura.c.valor > above,
            ]
            if up_to is not None:
                conditions.append(t.lectura.c.valor <= up_to)
            rows = conn.execute(
                sa.select(t.lectura.c.tiempo, t.lectura.c.valor)
                .where(*conditions)
                .order_by(t.lectura.c.tiempo.desc())
                .limit(limit)
            ).all()
        return [(_aware(r.tiempo), r.valor) for r in rows]

    # -- AlertEpisodes ---------------------------------------------------------

    @staticmethod
    def _open_filter(kind: AlertKind, station_id: int | None):
        station_clause = (
            t.alerta.c.estacion_id.is_(None)
            if station_id is None
            else t.alerta.c.estacion_id == station_id
        )
        return sa.and_(
            t.alerta.c.tipo == kind.value, station_clause, t.alerta.c.cerrada_en.is_(None)
        )

    def open_episode(
        self, kind: AlertKind, station_id: int | None, description: str, evidence: dict
    ) -> bool:
        with self._engine.begin() as conn:
            already = conn.execute(
                sa.select(t.alerta.c.id).where(self._open_filter(kind, station_id)).limit(1)
            ).first()
            if already:
                return False
            conn.execute(
                sa.insert(t.alerta).values(
                    tipo=kind.value,
                    estado="Informative",
                    estacion_id=station_id,
                    abierta_en=_utc(self._now()),
                    descripcion=description,
                    evidencia=evidence,
                )
            )
            return True

    def close_episode(self, kind: AlertKind, station_id: int | None) -> bool:
        with self._engine.begin() as conn:
            result = conn.execute(
                sa.update(t.alerta)
                .where(self._open_filter(kind, station_id))
                .values(cerrada_en=_utc(self._now()))
            )
            return result.rowcount > 0

    def open_threshold_levels(self, station_id: int) -> Mapping[tuple[str, str], AlertLevel]:
        with self._engine.connect() as conn:
            rows = conn.execute(
                sa.select(
                    t.sensor_catalogo.c.clave.label("sensor"),
                    t.variable.c.clave.label("variable"),
                    t.alerta.c.estado,
                )
                .select_from(
                    t.alerta.join(
                        t.sensor_catalogo, t.sensor_catalogo.c.id == t.alerta.c.sensor_id
                    ).join(t.variable, t.variable.c.id == t.alerta.c.variable_id)
                )
                .where(
                    t.alerta.c.estacion_id == station_id,
                    t.alerta.c.cerrada_en.is_(None),
                    t.alerta.c.estado.in_([AlertLevel.WARNING.value, AlertLevel.CRITICAL.value]),
                )
            ).all()
        return {(r.sensor, r.variable): AlertLevel(r.estado) for r in rows}

    def sync_threshold_alert(
        self, station_id, sensor, variable, level, description, evidence_factory
    ) -> bool:
        with self._engine.begin() as conn:
            variable_ids, sensor_ids = self._ids(conn)
            sensor_id, variable_id = sensor_ids[sensor], variable_ids[variable]
            open_filter = sa.and_(
                t.alerta.c.estacion_id == station_id,
                t.alerta.c.sensor_id == sensor_id,
                t.alerta.c.variable_id == variable_id,
                t.alerta.c.cerrada_en.is_(None),
                t.alerta.c.estado.in_([AlertLevel.WARNING.value, AlertLevel.CRITICAL.value]),
            )
            current = conn.execute(
                sa.select(t.alerta.c.estado).where(open_filter).limit(1)
            ).scalar()
            if current is not None and level is not None and current == level.value:
                return False
            now = _utc(self._now())
            if current is not None:
                conn.execute(sa.update(t.alerta).where(open_filter).values(cerrada_en=now))
            if level is None:
                return False
            kind = (
                AlertKind.THRESHOLD_CRITICAL
                if level is AlertLevel.CRITICAL
                else AlertKind.THRESHOLD_WARNING
            )
            conn.execute(
                sa.insert(t.alerta).values(
                    tipo=kind.value,
                    estado=level.value,
                    estacion_id=station_id,
                    sensor_id=sensor_id,
                    variable_id=variable_id,
                    abierta_en=now,
                    descripcion=description,
                    evidencia=evidence_factory(),
                )
            )
            return True

    def record_event(
        self, kind: AlertKind, station_id: int | None, admin_id, description: str
    ) -> None:
        """Alerta *Informative* de una acción de administración, con el administrador
        involucrado (RN-26). No es un episodio: se crea una por acción y queda cerrada."""
        now = _utc(self._now())
        with self._engine.begin() as conn:
            conn.execute(
                sa.insert(t.alerta).values(
                    tipo=kind.value,
                    estado="Informative",
                    estacion_id=station_id,
                    administrador_id=admin_id,
                    abierta_en=now,
                    cerrada_en=now,
                    descripcion=description,
                    evidencia=None,
                )
            )

    # -- consultas de ayuda ----------------------------------------------------

    def arrivals(
        self, station_id: int, start: datetime, end: datetime, valid_only: bool = True
    ) -> list[datetime]:
        query = (
            sa.select(t.recepcion.c.recibido_en)
            .where(
                t.recepcion.c.estacion_id == station_id,
                t.recepcion.c.recibido_en >= _utc(start),
                t.recepcion.c.recibido_en <= _utc(end),
            )
            .order_by(t.recepcion.c.recibido_en)
        )
        if valid_only:
            query = query.where(t.recepcion.c.valida.is_(True))
        with self._engine.connect() as conn:
            return [_aware(r[0]) for r in conn.execute(query)]  # type: ignore[misc]

    def gaps(self, station_id: int, start: datetime, end: datetime) -> list[Gap]:
        """Huecos "sin datos" de un rango, con la hora de llegada (RN-34)."""
        return find_gaps(self.arrivals(station_id, start, end), DEFAULT_GAP_THRESHOLD)
