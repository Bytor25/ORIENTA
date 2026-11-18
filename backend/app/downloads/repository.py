"""Persistencia de las descargas y lectura de los datos a exportar (SQLAlchemy Core)."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta, timezone
from typing import Any

import sqlalchemy as sa

from app.db import tables as t
from app.public.repository import HIDDEN_FROM_PUBLIC

# Estados (sección 2.5 de la descripción de la plataforma).
VALIDATING, GENERATING, GENERATED, ERROR, CANCELED = (
    "Validating",
    "Generating",
    "Generated",
    "Error",
    "Canceled",
)
ACTIVE_STATES = (VALIDATING, GENERATING)

COLOMBIA = timezone(timedelta(hours=-5))  # sin horario de verano: UTC-5 fijo (RF-G06)


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)


def _aware(moment: datetime | None) -> datetime | None:
    if moment is None:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


@dataclass(frozen=True)
class DownloadFilters:
    format: str  # csv o json
    date_from: date
    date_to: date
    stations: tuple[str, ...] = ()  # vacío = todas las visibles
    sensors: tuple[str, ...] = ()  # vacío = todos
    variables: tuple[str, ...] = ()  # vacío = todas

    def window(self) -> tuple[datetime, datetime]:
        """[inicio, fin) en UTC. Las fechas son días de Colombia, ambos extremos incluidos."""
        start = datetime(
            self.date_from.year, self.date_from.month, self.date_from.day, tzinfo=COLOMBIA
        )
        end = datetime(
            self.date_to.year, self.date_to.month, self.date_to.day, tzinfo=COLOMBIA
        ) + timedelta(days=1)
        return start.astimezone(UTC), end.astimezone(UTC)

    def to_json(self) -> dict[str, Any]:
        return {
            "format": self.format,
            "date_from": self.date_from.isoformat(),
            "date_to": self.date_to.isoformat(),
            "stations": list(self.stations),
            "sensors": list(self.sensors),
            "variables": list(self.variables),
        }

    @staticmethod
    def from_json(data: dict[str, Any]) -> DownloadFilters:
        return DownloadFilters(
            data["format"],
            date.fromisoformat(data["date_from"]),
            date.fromisoformat(data["date_to"]),
            tuple(data.get("stations", ())),
            tuple(data.get("sensors", ())),
            tuple(data.get("variables", ())),
        )


@dataclass(frozen=True)
class DownloadRecord:
    id: uuid.UUID
    ip_hash: str
    state: str
    format: str
    filters: DownloadFilters
    rows_total: int | None
    rows_written: int
    progress: int
    cancel_requested: bool
    size_bytes: int | None
    path: str | None
    error: str | None
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None


@dataclass(frozen=True)
class ExportRow:
    time: datetime  # UTC
    station_code: str
    station_name: str
    sensor: str
    variable: str
    unit: str
    value: float
    corrected: bool


@dataclass(frozen=True)
class Unknowns:
    stations: list[str] = field(default_factory=list)
    sensors: list[str] = field(default_factory=list)
    variables: list[str] = field(default_factory=list)


class SqlDownloadRepository:
    def __init__(self, engine: sa.Engine) -> None:
        self._engine = engine

    # -- tareas ----------------------------------------------------------------------------

    @staticmethod
    def _record(r) -> DownloadRecord:
        return DownloadRecord(
            r.id,
            r.ip_hash,
            r.estado,
            r.formato,
            DownloadFilters.from_json(r.filtros),
            r.filas_total,
            r.filas_escritas,
            r.progreso,
            bool(r.cancelar_solicitada),
            r.tamano_bytes,
            r.ruta,
            r.error,
            _aware(r.creado_en),
            _aware(r.actualizado_en),
            _aware(r.vence_en),
        )

    def create(
        self, ip_hash: str, filters: DownloadFilters, rows_total: int, now: datetime
    ) -> DownloadRecord:
        job_id = uuid.uuid4()
        with self._engine.begin() as conn:
            conn.execute(
                sa.insert(t.descarga).values(
                    id=job_id,
                    ip_hash=ip_hash,
                    estado=VALIDATING,
                    formato=filters.format,
                    filtros=filters.to_json(),
                    filas_total=rows_total,
                    creado_en=_utc(now),
                    actualizado_en=_utc(now),
                )
            )
        return self.get(job_id)  # type: ignore[return-value]

    def get(self, job_id: uuid.UUID) -> DownloadRecord | None:
        with self._engine.connect() as conn:
            row = conn.execute(sa.select(t.descarga).where(t.descarga.c.id == job_id)).first()
        return self._record(row) if row else None

    def update(self, job_id: uuid.UUID, now: datetime, **values: Any) -> None:
        mapping = {
            "state": "estado",
            "rows_written": "filas_escritas",
            "progress": "progreso",
            "size_bytes": "tamano_bytes",
            "path": "ruta",
            "error": "error",
            "expires_at": "vence_en",
            "cancel_requested": "cancelar_solicitada",
            "rows_total": "filas_total",
        }
        db_values = {
            mapping[k]: (_utc(v) if isinstance(v, datetime) else v) for k, v in values.items()
        }
        with self._engine.begin() as conn:
            conn.execute(
                sa.update(t.descarga)
                .where(t.descarga.c.id == job_id)
                .values(actualizado_en=_utc(now), **db_values)
            )

    def request_cancel(self, job_id: uuid.UUID, now: datetime) -> bool:
        """Marca la cancelación solo si sigue activa. True si la marcó."""
        with self._engine.begin() as conn:
            result = conn.execute(
                sa.update(t.descarga)
                .where(t.descarga.c.id == job_id, t.descarga.c.estado.in_(ACTIVE_STATES))
                .values(cancelar_solicitada=True, actualizado_en=_utc(now))
            )
        return result.rowcount == 1

    def active_for(self, ip_hash: str) -> DownloadRecord | None:
        with self._engine.connect() as conn:
            row = conn.execute(
                sa.select(t.descarga)
                .where(t.descarga.c.ip_hash == ip_hash, t.descarga.c.estado.in_(ACTIVE_STATES))
                .order_by(t.descarga.c.creado_en.desc())
            ).first()
        return self._record(row) if row else None

    def files_of(self, ip_hash: str, except_id: uuid.UUID | None = None) -> list[DownloadRecord]:
        """Tareas de esa IP que todavía tienen un archivo en disco (para conservar solo el último)."""
        query = sa.select(t.descarga).where(
            t.descarga.c.ip_hash == ip_hash, t.descarga.c.ruta.is_not(None)
        )
        if except_id is not None:
            query = query.where(t.descarga.c.id != except_id)
        with self._engine.connect() as conn:
            return [self._record(r) for r in conn.execute(query)]

    def expired_files(self, now: datetime) -> list[DownloadRecord]:
        with self._engine.connect() as conn:
            rows = conn.execute(
                sa.select(t.descarga).where(
                    t.descarga.c.ruta.is_not(None), t.descarga.c.vence_en <= _utc(now)
                )
            ).all()
        return [self._record(r) for r in rows]

    def known_file_names(self) -> set[str]:
        with self._engine.connect() as conn:
            return {
                r[0].replace("\\", "/").rsplit("/", 1)[-1]
                for r in conn.execute(
                    sa.select(t.descarga.c.ruta).where(t.descarga.c.ruta.is_not(None))
                )
            }

    def interrupted(self) -> list[DownloadRecord]:
        with self._engine.connect() as conn:
            return [
                self._record(r)
                for r in conn.execute(
                    sa.select(t.descarga).where(t.descarga.c.estado.in_(ACTIVE_STATES))
                )
            ]

    # -- límite de uso -------------------------------------------------------------------------

    def record_access(self, kind: str, ip_hash: str, now: datetime) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.insert(t.descarga_acceso).values(
                    tipo=kind, ip_hash=ip_hash, ocurrido_en=_utc(now)
                )
            )

    def accesses_since(self, kind: str, ip_hash: str, since: datetime) -> list[datetime]:
        with self._engine.connect() as conn:
            rows = conn.execute(
                sa.select(t.descarga_acceso.c.ocurrido_en)
                .where(
                    t.descarga_acceso.c.tipo == kind,
                    t.descarga_acceso.c.ip_hash == ip_hash,
                    t.descarga_acceso.c.ocurrido_en > _utc(since),
                )
                .order_by(t.descarga_acceso.c.ocurrido_en)
            ).all()
        return [_aware(r[0]) for r in rows]  # type: ignore[misc]

    def purge_accesses(self, before: datetime) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.delete(t.descarga_acceso).where(t.descarga_acceso.c.ocurrido_en <= _utc(before))
            )

    # -- datos ----------------------------------------------------------------------------------

    def unknown_codes(self, f: DownloadFilters) -> Unknowns:
        """Códigos pedidos que no existen. Una estación oculta cuenta como inexistente (RN-39)."""
        with self._engine.connect() as conn:
            stations = {
                r[0]
                for r in conn.execute(
                    sa.select(t.estacion.c.codigo).where(
                        t.estacion.c.estado.not_in(HIDDEN_FROM_PUBLIC)
                    )
                )
            }
            sensors = {r[0] for r in conn.execute(sa.select(t.sensor_catalogo.c.clave))}
            variables = {r[0] for r in conn.execute(sa.select(t.variable.c.clave))}
        return Unknowns(
            [c for c in f.stations if c not in stations],
            [c for c in f.sensors if c not in sensors],
            [c for c in f.variables if c not in variables],
        )

    def _conditions(self, f: DownloadFilters) -> list:
        start, end = f.window()
        conds = [
            t.estacion.c.estado.not_in(HIDDEN_FROM_PUBLIC),
            t.lectura.c.valor.is_not(None),
            t.lectura.c.tiempo >= start,
            t.lectura.c.tiempo < end,
        ]
        if f.stations:
            conds.append(t.estacion.c.codigo.in_(f.stations))
        if f.sensors:
            conds.append(t.sensor_catalogo.c.clave.in_(f.sensors))
        if f.variables:
            conds.append(t.variable.c.clave.in_(f.variables))
        return conds

    def _joined(self):
        return (
            t.lectura.join(t.estacion, t.estacion.c.id == t.lectura.c.estacion_id)
            .join(t.sensor_catalogo, t.sensor_catalogo.c.id == t.lectura.c.sensor_id)
            .join(t.variable, t.variable.c.id == t.lectura.c.variable_id)
        )

    def count(self, f: DownloadFilters) -> int:
        with self._engine.connect() as conn:
            return conn.execute(
                sa.select(sa.func.count()).select_from(self._joined()).where(*self._conditions(f))
            ).scalar_one()

    def batches(self, f: DownloadFilters, size: int = 5000) -> Iterator[list[ExportRow]]:
        """Lotes ordenados por tiempo, con paginación por llave (no por OFFSET): no se vuelve lenta con
        millones de filas ni carga todo en memoria."""
        key = (
            t.lectura.c.tiempo,
            t.lectura.c.estacion_id,
            t.lectura.c.sensor_id,
            t.lectura.c.variable_id,
        )
        last: tuple | None = None
        while True:
            query = (
                sa.select(
                    *key,
                    t.estacion.c.codigo,
                    t.estacion.c.nombre,
                    t.sensor_catalogo.c.clave.label("sensor"),
                    t.variable.c.clave.label("variable"),
                    t.variable.c.unidad,
                    t.lectura.c.valor,
                    t.lectura.c.corregida,
                )
                .select_from(self._joined())
                .where(*self._conditions(f))
                .order_by(*key)
                .limit(size)
            )
            if last is not None:
                query = query.where(sa.tuple_(*key) > sa.tuple_(*last))
            with self._engine.connect() as conn:
                rows = conn.execute(query).all()
            if not rows:
                return
            last = (rows[-1][0], rows[-1][1], rows[-1][2], rows[-1][3])
            yield [
                ExportRow(
                    _aware(r[0]),
                    r.codigo,
                    r.nombre,
                    r.sensor,
                    r.variable,
                    r.unidad,
                    r.valor,
                    bool(r.corregida),
                )  # type: ignore[arg-type]
                for r in rows
            ]
            if len(rows) < size:
                return
