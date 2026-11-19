"""Consultas públicas (SQLAlchemy Core). Probadas con SQLite; el agrupamiento por intervalo usa
aritmética de época para que sea igual en PostgreSQL y en SQLite."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

import sqlalchemy as sa

from app.db import tables as t
from app.ingestion.models import StationState

# Estados que **no** se muestran al público (RN-03, RN-04, RN-39).
HIDDEN_FROM_PUBLIC = (StationState.HIDDEN.value, StationState.DELETED.value)


def _aware(moment: datetime | None) -> datetime | None:
    if moment is None:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


@dataclass(frozen=True)
class LatestValue:
    variable: str
    name: str
    symbol: str
    unit: str
    value: float
    time: datetime


@dataclass(frozen=True)
class SensorView:
    key: str
    name: str
    state: str  # Ok, Warning u Offline
    last_data_at: datetime | None
    values: tuple[LatestValue, ...] = ()


@dataclass(frozen=True)
class VariableAlert:
    sensor: str
    variable: str
    level: str  # Warning o Critical


@dataclass(frozen=True)
class StationView:
    id: int
    code: str
    name: str
    description: str | None
    address: str | None
    latitude: float | None
    longitude: float | None
    state: str
    alert_level: str
    last_message_at: datetime | None
    sensors: tuple[SensorView, ...] = ()
    alerts: tuple[VariableAlert, ...] = ()


@dataclass(frozen=True)
class SeriesPoint:
    time: datetime  # inicio del intervalo (UTC)
    average: float
    minimum: float
    maximum: float
    count: int


@dataclass(frozen=True)
class StationSeries:
    code: str
    name: str
    points: tuple[SeriesPoint, ...] = ()


@dataclass(frozen=True)
class ReadingRow:
    time: datetime
    station_code: str
    station_name: str
    sensor: str
    variable: str
    variable_name: str
    unit: str
    value: float
    corrected: bool


@dataclass(frozen=True)
class CatalogVariable:
    key: str
    name: str
    symbol: str
    unit: str


@dataclass(frozen=True)
class CatalogSensor:
    key: str
    name: str
    variables: tuple[CatalogVariable, ...] = field(default_factory=tuple)


class SqlPublicRepository:
    def __init__(self, engine: sa.Engine) -> None:
        self._engine = engine

    # -- estaciones ----------------------------------------------------------------------------

    def _visible(self):
        return t.estacion.c.estado.not_in(HIDDEN_FROM_PUBLIC)

    def list_stations(self) -> list[StationView]:
        with self._engine.connect() as conn:
            return self._stations(conn, self._visible())

    def list_hidden_stations(self) -> list[StationView]:
        """Solo las ocultas: las ve el administrador en el listado (HU-3.2.1). Nunca se usa en lo público."""
        with self._engine.connect() as conn:
            return self._stations(conn, t.estacion.c.estado == StationState.HIDDEN.value)

    def get_station(self, code: str, with_values: bool = True) -> StationView | None:
        with self._engine.connect() as conn:
            found = self._stations(
                conn, sa.and_(self._visible(), t.estacion.c.codigo == code), with_values
            )
        return found[0] if found else None

    def _stations(self, conn: sa.Connection, where, with_values: bool = False) -> list[StationView]:
        rows = conn.execute(sa.select(t.estacion).where(where).order_by(t.estacion.c.id)).all()
        if not rows:
            return []
        ids = [r.id for r in rows]

        sensors: dict[int, list[SensorView]] = {i: [] for i in ids}
        sensor_rows = conn.execute(
            sa.select(
                t.estacion_sensor.c.estacion_id,
                t.sensor_catalogo.c.id.label("sensor_id"),
                t.sensor_catalogo.c.clave,
                t.sensor_catalogo.c.nombre_corto,
                t.estacion_sensor.c.estado,
                t.estacion_sensor.c.ultimo_dato_en,
            )
            .select_from(
                t.estacion_sensor.join(
                    t.sensor_catalogo, t.sensor_catalogo.c.id == t.estacion_sensor.c.sensor_id
                )
            )
            .where(
                t.estacion_sensor.c.estacion_id.in_(ids), t.estacion_sensor.c.retirado_en.is_(None)
            )
            .order_by(t.sensor_catalogo.c.id)
        ).all()

        latest: dict[tuple[int, int], list[LatestValue]] = {}
        if with_values:
            newest = (
                sa.select(
                    t.lectura.c.estacion_id,
                    t.lectura.c.sensor_id,
                    t.lectura.c.variable_id,
                    sa.func.max(t.lectura.c.tiempo).label("tiempo"),
                )
                .where(t.lectura.c.estacion_id.in_(ids), t.lectura.c.valor.is_not(None))
                .group_by(t.lectura.c.estacion_id, t.lectura.c.sensor_id, t.lectura.c.variable_id)
                .subquery()
            )
            for r in conn.execute(
                sa.select(
                    t.lectura.c.estacion_id,
                    t.lectura.c.sensor_id,
                    t.lectura.c.valor,
                    t.lectura.c.tiempo,
                    t.variable.c.clave,
                    t.variable.c.nombre,
                    t.variable.c.simbolo,
                    t.variable.c.unidad,
                )
                .select_from(
                    t.lectura.join(
                        newest,
                        sa.and_(
                            t.lectura.c.estacion_id == newest.c.estacion_id,
                            t.lectura.c.sensor_id == newest.c.sensor_id,
                            t.lectura.c.variable_id == newest.c.variable_id,
                            t.lectura.c.tiempo == newest.c.tiempo,
                        ),
                    ).join(t.variable, t.variable.c.id == t.lectura.c.variable_id)
                )
                .order_by(t.variable.c.id)
            ):
                latest.setdefault((r.estacion_id, r.sensor_id), []).append(
                    LatestValue(r.clave, r.nombre, r.simbolo, r.unidad, r.valor, _aware(r.tiempo))
                )
        for r in sensor_rows:
            sensors[r.estacion_id].append(
                SensorView(
                    r.clave,
                    r.nombre_corto,
                    r.estado,
                    _aware(r.ultimo_dato_en),
                    tuple(latest.get((r.estacion_id, r.sensor_id), [])),
                )
            )

        alerts: dict[int, list[VariableAlert]] = {i: [] for i in ids}
        for r in conn.execute(
            sa.select(
                t.alerta.c.estacion_id,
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
                t.alerta.c.estacion_id.in_(ids),
                t.alerta.c.cerrada_en.is_(None),
                t.alerta.c.estado.in_(["Warning", "Critical"]),
            )
            .order_by(t.alerta.c.id)
        ):
            alerts[r.estacion_id].append(VariableAlert(r.sensor, r.variable, r.estado))

        return [
            StationView(
                id=r.id,
                code=r.codigo,
                name=r.nombre,
                description=r.descripcion,
                address=r.direccion,
                latitude=None if r.latitud is None else float(r.latitud),
                longitude=None if r.longitud is None else float(r.longitud),
                state=r.estado,
                alert_level=r.nivel_alerta,
                last_message_at=_aware(r.ultimo_mensaje_en),
                sensors=tuple(sensors[r.id]),
                alerts=tuple(alerts[r.id]),
            )
            for r in rows
        ]

    # -- catálogo público -------------------------------------------------------------------------

    def catalog(self) -> list[CatalogSensor]:
        with self._engine.connect() as conn:
            sensors = conn.execute(
                sa.select(t.sensor_catalogo)
                .where(t.sensor_catalogo.c.activo.is_(True))
                .order_by(t.sensor_catalogo.c.id)
            ).all()
            result = []
            for s in sensors:
                variables = tuple(
                    CatalogVariable(r.clave, r.nombre, r.simbolo, r.unidad)
                    for r in conn.execute(
                        sa.select(
                            t.variable.c.clave,
                            t.variable.c.nombre,
                            t.variable.c.simbolo,
                            t.variable.c.unidad,
                        )
                        .select_from(
                            t.sensor_variable.join(
                                t.variable, t.variable.c.id == t.sensor_variable.c.variable_id
                            )
                        )
                        .where(t.sensor_variable.c.sensor_id == s.id)
                        .order_by(t.variable.c.id)
                    )
                )
                result.append(CatalogSensor(s.clave, s.nombre_corto, variables))
            return result

    def variable_unit(self, variable: str) -> tuple[str, str] | None:
        """(nombre, unidad) de una variable, o None si no existe."""
        with self._engine.connect() as conn:
            row = conn.execute(
                sa.select(t.variable.c.nombre, t.variable.c.unidad).where(
                    t.variable.c.clave == variable
                )
            ).first()
        return (row.nombre, row.unidad) if row else None

    # -- series agregadas --------------------------------------------------------------------------

    def _bucket(self, seconds: int):
        """Inicio del intervalo como segundos desde 1970, igual en PostgreSQL y en SQLite."""
        if self._engine.dialect.name == "postgresql":
            epoch = sa.func.extract("epoch", t.lectura.c.tiempo)
            return sa.cast(sa.func.floor(epoch / seconds) * seconds, sa.BigInteger)
        epoch = sa.cast(sa.func.strftime("%s", t.lectura.c.tiempo), sa.Integer)
        return (epoch // seconds) * seconds  # // = división entera (/ sería real)

    def series(
        self,
        codes: list[str] | None,
        sensor: str,
        variable: str,
        since: datetime,
        bucket_seconds: int,
    ) -> list[StationSeries]:
        """Promedio, mínimo, máximo y número de lecturas por intervalo, solo de estaciones visibles.
        Los intervalos sin lecturas no aparecen: son huecos y no se interpolan (RN-34)."""
        bucket = self._bucket(bucket_seconds).label("bucket")
        with self._engine.connect() as conn:
            stations_query = sa.select(
                t.estacion.c.id, t.estacion.c.codigo, t.estacion.c.nombre
            ).where(self._visible())
            if codes is not None:
                stations_query = stations_query.where(t.estacion.c.codigo.in_(codes))
            stations = conn.execute(stations_query.order_by(t.estacion.c.id)).all()
            if not stations:
                return []
            sensor_id = conn.execute(
                sa.select(t.sensor_catalogo.c.id).where(t.sensor_catalogo.c.clave == sensor)
            ).scalar()
            variable_id = conn.execute(
                sa.select(t.variable.c.id).where(t.variable.c.clave == variable)
            ).scalar()
            by_station: dict[int, list[SeriesPoint]] = {s.id: [] for s in stations}
            if sensor_id is not None and variable_id is not None:
                since_utc = since.astimezone(UTC) if since.tzinfo else since.replace(tzinfo=UTC)
                rows = conn.execute(
                    sa.select(
                        t.lectura.c.estacion_id,
                        bucket,
                        sa.func.avg(t.lectura.c.valor).label("avg"),
                        sa.func.min(t.lectura.c.valor).label("min"),
                        sa.func.max(t.lectura.c.valor).label("max"),
                        sa.func.count(t.lectura.c.valor).label("n"),
                    )
                    .where(
                        t.lectura.c.estacion_id.in_([s.id for s in stations]),
                        t.lectura.c.sensor_id == sensor_id,
                        t.lectura.c.variable_id == variable_id,
                        t.lectura.c.valor.is_not(None),
                        t.lectura.c.tiempo >= since_utc,
                    )
                    .group_by(t.lectura.c.estacion_id, bucket)
                    .order_by(t.lectura.c.estacion_id, bucket)
                ).all()
                for r in rows:
                    by_station[r.estacion_id].append(
                        SeriesPoint(
                            datetime.fromtimestamp(int(r.bucket), tz=UTC),
                            float(r.avg),
                            float(r.min),
                            float(r.max),
                            int(r.n),
                        )
                    )
        return [StationSeries(s.codigo, s.nombre, tuple(by_station[s.id])) for s in stations]

    # -- últimos registros ----------------------------------------------------------------------------

    def readings(
        self,
        limit: int,
        station_code: str | None = None,
        sensor: str | None = None,
        variable: str | None = None,
    ) -> list[ReadingRow]:
        conditions = [self._visible(), t.lectura.c.valor.is_not(None)]
        if station_code:
            conditions.append(t.estacion.c.codigo == station_code)
        if sensor:
            conditions.append(t.sensor_catalogo.c.clave == sensor)
        if variable:
            conditions.append(t.variable.c.clave == variable)
        with self._engine.connect() as conn:
            rows = conn.execute(
                sa.select(
                    t.lectura.c.tiempo,
                    t.estacion.c.codigo,
                    t.estacion.c.nombre,
                    t.sensor_catalogo.c.clave.label("sensor"),
                    t.variable.c.clave.label("variable"),
                    t.variable.c.nombre.label("variable_nombre"),
                    t.variable.c.unidad,
                    t.lectura.c.valor,
                    t.lectura.c.corregida,
                )
                .select_from(
                    t.lectura.join(t.estacion, t.estacion.c.id == t.lectura.c.estacion_id)
                    .join(t.sensor_catalogo, t.sensor_catalogo.c.id == t.lectura.c.sensor_id)
                    .join(t.variable, t.variable.c.id == t.lectura.c.variable_id)
                )
                .where(*conditions)
                .order_by(t.lectura.c.tiempo.desc(), t.estacion.c.id, t.variable.c.id)
                .limit(limit)
            ).all()
        return [
            ReadingRow(
                _aware(r.tiempo),
                r.codigo,
                r.nombre,
                r.sensor,
                r.variable,
                r.variable_nombre,
                r.unidad,
                r.valor,
                bool(r.corregida),
            )
            for r in rows
        ]
