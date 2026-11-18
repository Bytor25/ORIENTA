"""Persistencia de umbrales y parámetros (SQLAlchemy Core)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

import sqlalchemy as sa

from app.db import tables as t
from app.ingestion.models import StationState


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)


@dataclass(frozen=True)
class StationOverride:
    station_id: int
    station_code: str
    warning: float
    critical: float


@dataclass(frozen=True)
class ThresholdRecord:
    variable: str
    name: str
    unit: str
    warning: float | None  # umbral global (None = sin definir: no genera alertas)
    critical: float | None
    overrides: tuple[StationOverride, ...] = field(default_factory=tuple)


class SqlConfigRepository:
    def __init__(self, engine: sa.Engine) -> None:
        self._engine = engine

    # -- umbrales ------------------------------------------------------------------------

    def variable_id(self, key: str) -> int | None:
        with self._engine.connect() as conn:
            return conn.execute(
                sa.select(t.variable.c.id).where(t.variable.c.clave == key)
            ).scalar()

    def list_thresholds(self) -> list[ThresholdRecord]:
        with self._engine.connect() as conn:
            variables = conn.execute(sa.select(t.variable).order_by(t.variable.c.id)).all()
            rows = conn.execute(
                sa.select(
                    t.umbral.c.variable_id,
                    t.umbral.c.estacion_id,
                    t.umbral.c.advertencia,
                    t.umbral.c.critico,
                    t.estacion.c.codigo,
                )
                .select_from(
                    t.umbral.outerjoin(t.estacion, t.estacion.c.id == t.umbral.c.estacion_id)
                )
                .where(
                    sa.or_(
                        t.estacion.c.id.is_(None), t.estacion.c.estado != StationState.DELETED.value
                    )
                )
            ).all()
        global_by_var = {r.variable_id: r for r in rows if r.estacion_id is None}
        overrides: dict[int, list[StationOverride]] = {}
        for r in rows:
            if r.estacion_id is not None:
                overrides.setdefault(r.variable_id, []).append(
                    StationOverride(r.estacion_id, r.codigo, r.advertencia, r.critico)
                )
        result = []
        for v in variables:
            g = global_by_var.get(v.id)
            result.append(
                ThresholdRecord(
                    v.clave,
                    v.nombre,
                    v.unidad,
                    g.advertencia if g else None,
                    g.critico if g else None,
                    tuple(sorted(overrides.get(v.id, []), key=lambda o: o.station_code)),
                )
            )
        return result

    def upsert_threshold(
        self,
        variable_id: int,
        station_id: int | None,
        warning: float,
        critical: float,
        admin_id: uuid.UUID,
        now: datetime,
    ) -> None:
        station_clause = (
            t.umbral.c.estacion_id.is_(None)
            if station_id is None
            else t.umbral.c.estacion_id == station_id
        )
        with self._engine.begin() as conn:
            existing = conn.execute(
                sa.select(t.umbral.c.id).where(
                    t.umbral.c.variable_id == variable_id, station_clause
                )
            ).scalar()
            values = {
                "advertencia": warning,
                "critico": critical,
                "actualizado_en": _utc(now),
                "actualizado_por": admin_id,
            }
            if existing is None:
                conn.execute(
                    sa.insert(t.umbral).values(
                        variable_id=variable_id, estacion_id=station_id, **values
                    )
                )
            else:
                conn.execute(sa.update(t.umbral).where(t.umbral.c.id == existing).values(**values))

    def delete_threshold(self, variable_id: int, station_id: int | None) -> bool:
        station_clause = (
            t.umbral.c.estacion_id.is_(None)
            if station_id is None
            else t.umbral.c.estacion_id == station_id
        )
        with self._engine.begin() as conn:
            return (
                conn.execute(
                    sa.delete(t.umbral).where(t.umbral.c.variable_id == variable_id, station_clause)
                ).rowcount
                > 0
            )

    # -- parámetros --------------------------------------------------------------------------------

    def all_settings(self) -> dict[str, str]:
        with self._engine.connect() as conn:
            return {r.clave: r.valor for r in conn.execute(sa.select(t.configuracion))}

    def set_setting(self, key: str, value: str, admin_id: uuid.UUID, now: datetime) -> None:
        with self._engine.begin() as conn:
            exists = conn.execute(
                sa.select(t.configuracion.c.clave).where(t.configuracion.c.clave == key)
            ).first()
            if exists:
                conn.execute(
                    sa.update(t.configuracion)
                    .where(t.configuracion.c.clave == key)
                    .values(
                        valor=value,
                        actualizado_en=_utc(now),
                        actualizado_por=admin_id,
                        version=t.configuracion.c.version + 1,
                    )
                )
            else:
                conn.execute(
                    sa.insert(t.configuracion).values(
                        clave=key, valor=value, actualizado_en=_utc(now), actualizado_por=admin_id
                    )
                )
