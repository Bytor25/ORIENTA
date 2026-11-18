"""Consultas de alertas por administrador (SQLAlchemy Core)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa

from app.db import tables as t
from app.ingestion.models import StationState


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)


def _aware(moment: datetime | None) -> datetime | None:
    if moment is None:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


@dataclass(frozen=True)
class AlertRecord:
    id: int
    type: str
    state: str  # Warning, Critical o Informative
    station_id: int | None
    station_code: str | None
    station_name: str | None
    station_deleted: bool
    sensor: str | None
    variable: str | None
    administrator_id: uuid.UUID | None
    administrator_name: str | None  # None si la cuenta se anonimizó (RN-20, PA-40)
    opened_at: datetime
    closed_at: datetime | None
    description: str
    seen: bool
    evidence: dict[str, Any] | None = None


@dataclass(frozen=True)
class AlertFilters:
    station_id: int | None = None
    states: tuple[str, ...] = ()
    seen: bool | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None


class SqlAlertRepository:
    def __init__(self, engine: sa.Engine) -> None:
        self._engine = engine

    def _seen(self, admin_id: uuid.UUID):
        return sa.exists().where(
            t.alerta_vista.c.alerta_id == t.alerta.c.id,
            t.alerta_vista.c.administrador_id == admin_id,
        )

    def _base(self, admin_id: uuid.UUID):
        a, e, ad = t.alerta, t.estacion, t.administrador
        return sa.select(
            a.c.id,
            a.c.tipo,
            a.c.estado,
            a.c.estacion_id,
            e.c.codigo.label("estacion_codigo"),
            e.c.nombre.label("estacion_nombre"),
            e.c.estado.label("estacion_estado"),
            t.sensor_catalogo.c.clave.label("sensor"),
            t.variable.c.clave.label("variable"),
            a.c.administrador_id,
            ad.c.nombre.label("admin_nombre"),
            ad.c.estado.label("admin_estado"),
            a.c.abierta_en,
            a.c.cerrada_en,
            a.c.descripcion,
            a.c.evidencia,
            self._seen(admin_id).label("vista"),
        ).select_from(
            a.outerjoin(e, e.c.id == a.c.estacion_id)
            .outerjoin(ad, ad.c.id == a.c.administrador_id)
            .outerjoin(t.sensor_catalogo, t.sensor_catalogo.c.id == a.c.sensor_id)
            .outerjoin(t.variable, t.variable.c.id == a.c.variable_id)
        )

    @staticmethod
    def _record(r, with_evidence: bool = False) -> AlertRecord:
        return AlertRecord(
            id=r.id,
            type=r.tipo,
            state=r.estado,
            station_id=r.estacion_id,
            station_code=r.estacion_codigo,
            station_name=r.estacion_nombre,
            station_deleted=r.estacion_estado == StationState.DELETED.value,
            sensor=r.sensor,
            variable=r.variable,
            administrator_id=r.administrador_id,
            administrator_name=None if r.admin_estado in (None, "Deleted") else r.admin_nombre,
            opened_at=_aware(r.abierta_en),
            closed_at=_aware(r.cerrada_en),
            description=r.descripcion,
            seen=bool(r.vista),
            evidence=r.evidencia if with_evidence else None,
        )

    def _conditions(self, admin_id: uuid.UUID, f: AlertFilters) -> list:
        conditions = []
        if f.station_id is not None:
            conditions.append(t.alerta.c.estacion_id == f.station_id)
        if f.states:
            conditions.append(t.alerta.c.estado.in_(f.states))
        if f.seen is True:
            conditions.append(self._seen(admin_id))
        elif f.seen is False:
            conditions.append(~self._seen(admin_id))
        if f.date_from is not None:
            conditions.append(t.alerta.c.abierta_en >= _utc(f.date_from))
        if f.date_to is not None:
            conditions.append(t.alerta.c.abierta_en <= _utc(f.date_to))
        return conditions

    def list_alerts(
        self, admin_id: uuid.UUID, f: AlertFilters, limit: int, offset: int
    ) -> tuple[list[AlertRecord], int]:
        conditions = self._conditions(admin_id, f)
        with self._engine.connect() as conn:
            rows = conn.execute(
                self._base(admin_id)
                .where(*conditions)
                .order_by(t.alerta.c.abierta_en.desc(), t.alerta.c.id.desc())
                .limit(limit)
                .offset(offset)
            ).all()
            total = conn.execute(
                sa.select(sa.func.count()).select_from(t.alerta).where(*conditions)
            ).scalar_one()
        return [self._record(r) for r in rows], total

    def unseen_count(self, admin_id: uuid.UUID) -> int:
        with self._engine.connect() as conn:
            return conn.execute(
                sa.select(sa.func.count()).select_from(t.alerta).where(~self._seen(admin_id))
            ).scalar_one()

    def get(self, alert_id: int, admin_id: uuid.UUID) -> AlertRecord | None:
        with self._engine.connect() as conn:
            row = conn.execute(self._base(admin_id).where(t.alerta.c.id == alert_id)).first()
        return self._record(row, with_evidence=True) if row else None

    def mark_seen(self, alert_id: int, admin_id: uuid.UUID, now: datetime) -> None:
        if self._engine.dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import insert
        else:
            from sqlalchemy.dialects.sqlite import insert
        with self._engine.begin() as conn:
            conn.execute(
                insert(t.alerta_vista)
                .values(alerta_id=alert_id, administrador_id=admin_id, vista_en=_utc(now))
                .on_conflict_do_nothing()
            )

    def mark_unseen(self, alert_id: int, admin_id: uuid.UUID) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.delete(t.alerta_vista).where(
                    t.alerta_vista.c.alerta_id == alert_id,
                    t.alerta_vista.c.administrador_id == admin_id,
                )
            )
