"""Consulta de las lecturas por minuto para alinear (SQLAlchemy Core; igual en PostgreSQL y SQLite)."""

from __future__ import annotations

from datetime import UTC, datetime

import sqlalchemy as sa

from app.calibration.alignment import BUCKET_SECONDS, MinuteMean, SeriesSpec
from app.core.exceptions import ResourceNotFoundError
from app.db import tables as t
from app.public.repository import HIDDEN_FROM_PUBLIC


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)


class SqlCalibrationRepository:
    def __init__(self, engine: sa.Engine) -> None:
        self._engine = engine

    def _bucket(self):
        if self._engine.dialect.name == "postgresql":
            epoch = sa.func.extract("epoch", t.lectura.c.tiempo)
            return sa.cast(sa.func.floor(epoch / BUCKET_SECONDS) * BUCKET_SECONDS, sa.BigInteger)
        epoch = sa.cast(sa.func.strftime("%s", t.lectura.c.tiempo), sa.Integer)
        return (epoch // BUCKET_SECONDS) * BUCKET_SECONDS

    def minute_means(
        self,
        spec: SeriesSpec,
        start: datetime,
        end: datetime,
        include_corrected: bool,
    ) -> tuple[dict[int, MinuteMean], int]:
        """Promedio por minuto de una serie en ``[start, end)`` y cuántas lecturas con marca de tiempo
        corregida se excluyeron (0 si se incluyen). Lanza ``ResourceNotFoundError`` si la estación no
        existe o no se puede usar: las ocultas y las eliminadas quedan fuera igual que en lo público
        (``RN-39``), también para el administrador."""
        with self._engine.connect() as conn:
            station_id = conn.execute(
                sa.select(t.estacion.c.id).where(
                    t.estacion.c.codigo == spec.station_code,
                    t.estacion.c.estado.not_in(HIDDEN_FROM_PUBLIC),
                )
            ).scalar()
            sensor_id = conn.execute(
                sa.select(t.sensor_catalogo.c.id).where(
                    t.sensor_catalogo.c.clave == spec.sensor_key
                )
            ).scalar()
            variable_id = conn.execute(
                sa.select(t.variable.c.id).where(t.variable.c.clave == spec.variable_key)
            ).scalar()
            if station_id is None:
                raise ResourceNotFoundError(f"La estación {spec.station_code} no está disponible")
            if sensor_id is None or variable_id is None:
                raise ResourceNotFoundError("El sensor o la variable no existen")

            where = [
                t.lectura.c.estacion_id == station_id,
                t.lectura.c.sensor_id == sensor_id,
                t.lectura.c.variable_id == variable_id,
                t.lectura.c.valor.is_not(None),
                t.lectura.c.tiempo >= _utc(start),
                t.lectura.c.tiempo < _utc(end),
            ]
            excluded = 0
            if not include_corrected:
                excluded = conn.execute(
                    sa.select(sa.func.count())
                    .select_from(t.lectura)
                    .where(*where, t.lectura.c.corregida.is_(True))
                ).scalar_one()
                where.append(t.lectura.c.corregida.is_(False))

            bucket = self._bucket().label("bucket")
            rows = conn.execute(
                sa.select(
                    bucket,
                    sa.func.avg(t.lectura.c.valor).label("avg"),
                    sa.func.count().label("n"),
                )
                .where(*where)
                .group_by(bucket)
                .order_by(bucket)
            ).all()
        return {int(r.bucket): MinuteMean(float(r.avg), int(r.n)) for r in rows}, int(excluded)
