"""Persistencia de formatos y sus versiones (SQLAlchemy Core)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import ResourceConflictError
from app.db import tables as t
from app.ingestion.models import StationState


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)


def _aware(moment: datetime | None) -> datetime | None:
    if moment is None:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


@dataclass(frozen=True)
class VersionRecord:
    number: int
    valid_from: datetime
    created_by: uuid.UUID | None
    active: bool
    definition: dict[str, Any]


@dataclass(frozen=True)
class FormatRecord:
    id: int
    name: str
    description: str | None
    created_at: datetime
    created_by: uuid.UUID | None
    version: int  # número de la versión vigente
    definition: dict[str, Any]  # definición vigente
    stations: tuple[str, ...]  # códigos de las estaciones que lo usan


class SqlFormatRepository:
    def __init__(self, engine: sa.Engine) -> None:
        self._engine = engine

    def name_taken(self, name: str, except_id: int | None = None) -> bool:
        with self._engine.connect() as conn:
            query = sa.select(t.formato_mensaje.c.id).where(
                sa.func.lower(t.formato_mensaje.c.nombre) == name.strip().lower()
            )
            if except_id is not None:
                query = query.where(t.formato_mensaje.c.id != except_id)
            return conn.execute(query).first() is not None

    # -- lectura --------------------------------------------------------------------------

    def _records(self, conn: sa.Connection, format_id: int | None = None) -> list[FormatRecord]:
        query = (
            sa.select(
                t.formato_mensaje,
                t.formato_version.c.numero,
                t.formato_version.c.definicion,
            )
            .select_from(
                t.formato_mensaje.join(
                    t.formato_version,
                    sa.and_(
                        t.formato_version.c.formato_id == t.formato_mensaje.c.id,
                        t.formato_version.c.activa.is_(True),
                    ),
                )
            )
            .order_by(t.formato_mensaje.c.id)
        )
        if format_id is not None:
            query = query.where(t.formato_mensaje.c.id == format_id)
        rows = conn.execute(query).all()
        stations: dict[int, list[str]] = {r.id: [] for r in rows}
        if rows:
            for fid, code in conn.execute(
                sa.select(t.estacion.c.formato_id, t.estacion.c.codigo)
                .where(
                    t.estacion.c.formato_id.in_(list(stations)),
                    t.estacion.c.estado != StationState.DELETED.value,
                )
                .order_by(t.estacion.c.codigo)
            ):
                stations[fid].append(code)
        return [
            FormatRecord(
                id=r.id,
                name=r.nombre,
                description=r.descripcion,
                created_at=_aware(r.creado_en),
                created_by=r.creado_por,
                version=r.numero,
                definition=r.definicion,
                stations=tuple(stations[r.id]),
            )
            for r in rows
        ]

    def get(self, format_id: int) -> FormatRecord | None:
        with self._engine.connect() as conn:
            found = self._records(conn, format_id)
        return found[0] if found else None

    def list_formats(self) -> list[FormatRecord]:
        with self._engine.connect() as conn:
            return self._records(conn)

    def versions(self, format_id: int) -> list[VersionRecord]:
        with self._engine.connect() as conn:
            return [
                VersionRecord(
                    r.numero, _aware(r.vigente_desde), r.creado_por, bool(r.activa), r.definicion
                )
                for r in conn.execute(
                    sa.select(t.formato_version)
                    .where(t.formato_version.c.formato_id == format_id)
                    .order_by(t.formato_version.c.numero.desc())
                )
            ]

    # -- escritura -------------------------------------------------------------------------

    def create(
        self,
        name: str,
        description: str | None,
        definition: dict,
        admin_id: uuid.UUID,
        now: datetime,
    ) -> int:
        try:
            with self._engine.begin() as conn:
                format_id = conn.execute(
                    sa.insert(t.formato_mensaje).values(
                        nombre=name,
                        descripcion=description,
                        creado_en=_utc(now),
                        creado_por=admin_id,
                    )
                ).inserted_primary_key[0]
                conn.execute(
                    sa.insert(t.formato_version).values(
                        formato_id=format_id,
                        numero=1,
                        definicion=definition,
                        vigente_desde=_utc(now),
                        creado_por=admin_id,
                        activa=True,
                    )
                )
        except IntegrityError as exc:
            raise ResourceConflictError("Ya existe un formato con ese nombre") from exc
        return format_id

    def add_version(
        self, format_id: int, definition: dict, admin_id: uuid.UUID, now: datetime
    ) -> int:
        """Crea la versión siguiente y la deja vigente; las anteriores no se modifican."""
        with self._engine.begin() as conn:
            last = (
                conn.execute(
                    sa.select(sa.func.max(t.formato_version.c.numero)).where(
                        t.formato_version.c.formato_id == format_id
                    )
                ).scalar()
                or 0
            )
            conn.execute(
                sa.update(t.formato_version)
                .where(t.formato_version.c.formato_id == format_id)
                .values(activa=False)
            )
            conn.execute(
                sa.insert(t.formato_version).values(
                    formato_id=format_id,
                    numero=last + 1,
                    definicion=definition,
                    vigente_desde=_utc(now),
                    creado_por=admin_id,
                    activa=True,
                )
            )
        return last + 1

    def set_station_format(self, station_id: int, format_id: int | None) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.update(t.estacion)
                .where(t.estacion.c.id == station_id)
                .values(formato_id=format_id)
            )
