"""Persistencia del catálogo y de la asignación de sensores (SQLAlchemy Core)."""

from __future__ import annotations

from datetime import UTC, datetime

import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from app.catalog.models import NewVariable, SensorRecord, VariableInfo, VariableSummary
from app.core.exceptions import ResourceConflictError
from app.db import tables as t
from app.ingestion.models import StationState


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)


class SqlCatalogRepository:
    def __init__(self, engine: sa.Engine) -> None:
        self._engine = engine

    # -- consultas del catálogo ------------------------------------------------------

    def _station_counts(self, conn: sa.Connection) -> dict[int, int]:
        rows = conn.execute(
            sa.select(
                t.estacion_sensor.c.sensor_id,
                sa.func.count(sa.distinct(t.estacion_sensor.c.estacion_id)),
            )
            .select_from(
                t.estacion_sensor.join(
                    t.estacion, t.estacion.c.id == t.estacion_sensor.c.estacion_id
                )
            )
            .where(
                t.estacion_sensor.c.retirado_en.is_(None),
                t.estacion.c.estado != StationState.DELETED.value,
            )
            .group_by(t.estacion_sensor.c.sensor_id)
        )
        return {sensor_id: n for sensor_id, n in rows}

    def list_sensors(self, only_active: bool = False) -> list[SensorRecord]:
        with self._engine.connect() as conn:
            return self._sensors(conn, only_active=only_active)

    def get_sensor(self, key: str) -> SensorRecord | None:
        with self._engine.connect() as conn:
            found = self._sensors(conn, key=key)
        return found[0] if found else None

    def _sensors(
        self, conn: sa.Connection, key: str | None = None, only_active: bool = False
    ) -> list[SensorRecord]:
        query = sa.select(t.sensor_catalogo).order_by(t.sensor_catalogo.c.id)
        if key is not None:
            query = query.where(t.sensor_catalogo.c.clave == key)
        if only_active:
            query = query.where(t.sensor_catalogo.c.activo.is_(True))
        sensors = conn.execute(query).all()
        counts = self._station_counts(conn)
        result: list[SensorRecord] = []
        for s in sensors:
            variables = tuple(
                VariableInfo(
                    key=r.clave,
                    name=r.nombre,
                    symbol=r.simbolo,
                    unit=r.unidad,
                    minimum=r.sv_min if r.sv_min is not None else r.minimo_fisico,
                    maximum=r.sv_max if r.sv_max is not None else r.maximo_fisico,
                )
                for r in conn.execute(
                    sa.select(
                        t.variable.c.clave,
                        t.variable.c.nombre,
                        t.variable.c.simbolo,
                        t.variable.c.unidad,
                        t.variable.c.minimo_fisico,
                        t.variable.c.maximo_fisico,
                        t.sensor_variable.c.minimo_fisico.label("sv_min"),
                        t.sensor_variable.c.maximo_fisico.label("sv_max"),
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
            result.append(
                SensorRecord(
                    key=s.clave,
                    short_name=s.nombre_corto,
                    manufacturer=s.fabricante,
                    model=s.modelo,
                    datasheet_url=s.hoja_tecnica_url,
                    active=bool(s.activo),
                    variables=variables,
                    station_count=counts.get(s.id, 0),
                )
            )
        return result

    def list_variables(self) -> list[VariableSummary]:
        with self._engine.connect() as conn:
            return [
                VariableSummary(r.clave, r.nombre, r.simbolo, r.unidad)
                for r in conn.execute(sa.select(t.variable).order_by(t.variable.c.id))
            ]

    def variable_unit(self, key: str) -> str | None:
        with self._engine.connect() as conn:
            return conn.execute(
                sa.select(t.variable.c.unidad).where(t.variable.c.clave == key)
            ).scalar()

    def name_taken(self, short_name: str, except_key: str | None = None) -> bool:
        with self._engine.connect() as conn:
            query = sa.select(t.sensor_catalogo.c.clave).where(
                sa.func.lower(t.sensor_catalogo.c.nombre_corto) == short_name.strip().lower()
            )
            if except_key:
                query = query.where(t.sensor_catalogo.c.clave != except_key)
            return conn.execute(query).first() is not None

    def key_taken(self, key: str) -> bool:
        with self._engine.connect() as conn:
            return (
                conn.execute(
                    sa.select(t.sensor_catalogo.c.id).where(t.sensor_catalogo.c.clave == key)
                ).first()
                is not None
            )

    # -- escritura del catálogo -----------------------------------------------------------

    @staticmethod
    def _link_variables(conn: sa.Connection, sensor_id: int, variables: list[NewVariable]) -> None:
        for v in variables:
            variable_id = conn.execute(
                sa.select(t.variable.c.id).where(t.variable.c.clave == v.key)
            ).scalar()
            if variable_id is None:
                variable_id = conn.execute(
                    sa.insert(t.variable).values(
                        clave=v.key,
                        nombre=(v.name or v.key),
                        simbolo=(v.symbol or v.key),
                        unidad=v.unit,
                    )
                ).inserted_primary_key[0]
            link = conn.execute(
                sa.select(t.sensor_variable.c.sensor_id).where(
                    t.sensor_variable.c.sensor_id == sensor_id,
                    t.sensor_variable.c.variable_id == variable_id,
                )
            ).first()
            ranges = {"minimo_fisico": v.minimum, "maximo_fisico": v.maximum}
            if link:
                conn.execute(
                    sa.update(t.sensor_variable)
                    .where(
                        t.sensor_variable.c.sensor_id == sensor_id,
                        t.sensor_variable.c.variable_id == variable_id,
                    )
                    .values(**ranges)
                )
            else:
                conn.execute(
                    sa.insert(t.sensor_variable).values(
                        sensor_id=sensor_id, variable_id=variable_id, **ranges
                    )
                )

    def create_sensor(
        self,
        key: str,
        short_name: str,
        manufacturer: str | None,
        model: str,
        datasheet_url: str | None,
        variables: list[NewVariable],
    ) -> None:
        try:
            with self._engine.begin() as conn:
                sensor_id = conn.execute(
                    sa.insert(t.sensor_catalogo).values(
                        clave=key,
                        nombre_corto=short_name,
                        fabricante=manufacturer,
                        modelo=model,
                        hoja_tecnica_url=datasheet_url,
                    )
                ).inserted_primary_key[0]
                self._link_variables(conn, sensor_id, variables)
        except IntegrityError as exc:
            raise ResourceConflictError("Ya existe un sensor con esa clave") from exc

    def update_sensor(
        self, key: str, values: dict, variables: list[NewVariable], remove_variables: list[str]
    ) -> None:
        with self._engine.begin() as conn:
            sensor_id = conn.execute(
                sa.select(t.sensor_catalogo.c.id).where(t.sensor_catalogo.c.clave == key)
            ).scalar_one()
            if values:
                conn.execute(
                    sa.update(t.sensor_catalogo)
                    .where(t.sensor_catalogo.c.id == sensor_id)
                    .values(**values)
                )
            self._link_variables(conn, sensor_id, variables)
            for var_key in remove_variables:
                variable_id = conn.execute(
                    sa.select(t.variable.c.id).where(t.variable.c.clave == var_key)
                ).scalar()
                if variable_id is not None:
                    conn.execute(
                        sa.delete(t.sensor_variable).where(
                            t.sensor_variable.c.sensor_id == sensor_id,
                            t.sensor_variable.c.variable_id == variable_id,
                        )
                    )

    def delete_sensor(self, key: str) -> None:
        with self._engine.begin() as conn:
            sensor_id = conn.execute(
                sa.select(t.sensor_catalogo.c.id).where(t.sensor_catalogo.c.clave == key)
            ).scalar_one()
            conn.execute(
                sa.delete(t.sensor_variable).where(t.sensor_variable.c.sensor_id == sensor_id)
            )
            conn.execute(sa.delete(t.sensor_catalogo).where(t.sensor_catalogo.c.id == sensor_id))

    # -- reglas de integridad ----------------------------------------------------------------

    def has_assignment_history(self, key: str) -> bool:
        """El sensor alguna vez estuvo asignado a una estación (aunque ya se haya retirado)."""
        with self._engine.connect() as conn:
            return (
                conn.execute(
                    sa.select(t.estacion_sensor.c.estacion_id)
                    .select_from(
                        t.estacion_sensor.join(
                            t.sensor_catalogo,
                            t.sensor_catalogo.c.id == t.estacion_sensor.c.sensor_id,
                        )
                    )
                    .where(t.sensor_catalogo.c.clave == key)
                    .limit(1)
                ).first()
                is not None
            )

    def has_readings(self, sensor_key: str, variable_key: str | None = None) -> bool:
        source = t.lectura.join(t.sensor_catalogo, t.sensor_catalogo.c.id == t.lectura.c.sensor_id)
        conditions = [t.sensor_catalogo.c.clave == sensor_key]
        if variable_key is not None:
            source = source.join(t.variable, t.variable.c.id == t.lectura.c.variable_id)
            conditions.append(t.variable.c.clave == variable_key)
        with self._engine.connect() as conn:
            return (
                conn.execute(
                    sa.select(t.lectura.c.estacion_id)
                    .select_from(source)
                    .where(*conditions)
                    .limit(1)
                ).first()
                is not None
            )

    # -- asignación a estaciones (V-26) --------------------------------------------------------

    def assigned_sensor_keys(self, station_id: int) -> list[str]:
        with self._engine.connect() as conn:
            return [
                r[0]
                for r in conn.execute(
                    sa.select(t.sensor_catalogo.c.clave)
                    .select_from(
                        t.estacion_sensor.join(
                            t.sensor_catalogo,
                            t.sensor_catalogo.c.id == t.estacion_sensor.c.sensor_id,
                        )
                    )
                    .where(
                        t.estacion_sensor.c.estacion_id == station_id,
                        t.estacion_sensor.c.retirado_en.is_(None),
                    )
                    .order_by(t.sensor_catalogo.c.clave)
                )
            ]

    def assign_sensors(self, station_id: int, keys: list[str], now: datetime) -> None:
        """Agrega sensores; uno retirado antes se reactiva."""
        with self._engine.begin() as conn:
            for key in keys:
                sensor_id = conn.execute(
                    sa.select(t.sensor_catalogo.c.id).where(t.sensor_catalogo.c.clave == key)
                ).scalar_one()
                existing = conn.execute(
                    sa.select(t.estacion_sensor.c.retirado_en).where(
                        t.estacion_sensor.c.estacion_id == station_id,
                        t.estacion_sensor.c.sensor_id == sensor_id,
                    )
                ).first()
                if existing is None:
                    conn.execute(
                        sa.insert(t.estacion_sensor).values(
                            estacion_id=station_id, sensor_id=sensor_id, asignado_en=_utc(now)
                        )
                    )
                elif existing.retirado_en is not None:
                    conn.execute(
                        sa.update(t.estacion_sensor)
                        .where(
                            t.estacion_sensor.c.estacion_id == station_id,
                            t.estacion_sensor.c.sensor_id == sensor_id,
                        )
                        .values(
                            retirado_en=None,
                            asignado_en=_utc(now),
                            estado="Offline",
                            ultimo_dato_en=None,
                        )
                    )

    def retire_sensor(self, station_id: int, key: str, now: datetime) -> None:
        """Retira el sensor conservando la fila (y sus lecturas): RF-251."""
        with self._engine.begin() as conn:
            sensor_id = conn.execute(
                sa.select(t.sensor_catalogo.c.id).where(t.sensor_catalogo.c.clave == key)
            ).scalar_one()
            conn.execute(
                sa.update(t.estacion_sensor)
                .where(
                    t.estacion_sensor.c.estacion_id == station_id,
                    t.estacion_sensor.c.sensor_id == sensor_id,
                    t.estacion_sensor.c.retirado_en.is_(None),
                )
                .values(retirado_en=_utc(now))
            )
