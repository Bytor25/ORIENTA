"""Persistencia de estaciones (SQLAlchemy Core). Probada con SQLite."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import ResourceConflictError, ResourceNotFoundError
from app.db import tables as t
from app.ingestion.models import StationState
from app.stations.models import DeletedStationRecord, StationRecord


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)


def _aware(moment: datetime | None) -> datetime | None:
    if moment is None:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def _float(value) -> float | None:
    return None if value is None else float(value)


class SqlStationRepository:
    def __init__(self, engine: sa.Engine) -> None:
        self._engine = engine

    # -- consultas ------------------------------------------------------------

    def _records(self, conn: sa.Connection, where=None) -> list[StationRecord]:
        query = sa.select(t.estacion).order_by(t.estacion.c.id)
        if where is not None:
            query = query.where(where)
        rows = conn.execute(query).all()
        sensors: dict[int, list[str]] = {r.id: [] for r in rows}
        if rows:
            for station_id, key in conn.execute(
                sa.select(t.estacion_sensor.c.estacion_id, t.sensor_catalogo.c.clave)
                .select_from(
                    t.estacion_sensor.join(
                        t.sensor_catalogo, t.sensor_catalogo.c.id == t.estacion_sensor.c.sensor_id
                    )
                )
                .where(
                    t.estacion_sensor.c.estacion_id.in_(list(sensors)),
                    t.estacion_sensor.c.retirado_en.is_(None),
                )
                .order_by(t.sensor_catalogo.c.clave)
            ):
                sensors[station_id].append(key)
        return [
            StationRecord(
                id=r.id,
                code=r.codigo,
                name=r.nombre,
                description=r.descripcion,
                address=r.direccion,
                latitude=_float(r.latitud),
                longitude=_float(r.longitud),
                state=StationState(r.estado),
                version=r.version,
                created_at=_aware(r.creada_en),
                created_by=r.creada_por,
                last_message_at=_aware(r.ultimo_mensaje_en),
                alert_level=r.nivel_alerta,
                deleted_at=_aware(r.eliminada_en),
                deleted_by=r.eliminada_por,
                delete_reason=r.motivo_eliminacion,
                sensors=tuple(sensors[r.id]),
            )
            for r in rows
        ]

    def get(self, station_id: int) -> StationRecord | None:
        with self._engine.connect() as conn:
            found = self._records(conn, t.estacion.c.id == station_id)
        return found[0] if found else None

    def list_stations(
        self, include_hidden: bool = True, include_deleted: bool = False
    ) -> list[StationRecord]:
        excluded: list[str] = []
        if not include_hidden:
            excluded.append(StationState.HIDDEN.value)
        if not include_deleted:
            excluded.append(StationState.DELETED.value)
        with self._engine.connect() as conn:
            where = t.estacion.c.estado.not_in(excluded) if excluded else None
            return self._records(conn, where)

    def list_deleted(self) -> list[DeletedStationRecord]:
        """Estaciones *Deleted*, de la eliminada más recientemente a la más antigua, con el nombre
        de quien las eliminó (nulo si esa cuenta se anonimizó)."""
        with self._engine.connect() as conn:
            records = self._records(conn, t.estacion.c.estado == StationState.DELETED.value)
            admin_ids = {r.deleted_by for r in records if r.deleted_by}
            names: dict = {}
            if admin_ids:
                for row in conn.execute(
                    sa.select(
                        t.administrador.c.id, t.administrador.c.nombre, t.administrador.c.estado
                    ).where(t.administrador.c.id.in_(admin_ids))
                ):
                    names[row.id] = None if row.estado == "Deleted" else row.nombre
        ordered = sorted(records, key=lambda r: (r.deleted_at is None, r.deleted_at), reverse=True)
        return [DeletedStationRecord(r, names.get(r.deleted_by)) for r in ordered]

    def get_by_code(self, code: str) -> StationRecord | None:
        with self._engine.connect() as conn:
            found = self._records(conn, t.estacion.c.codigo == code)
        return found[0] if found else None

    def code_exists(self, code: str) -> bool:
        with self._engine.connect() as conn:
            return (
                conn.execute(sa.select(t.estacion.c.id).where(t.estacion.c.codigo == code)).first()
                is not None
            )

    def next_code(self) -> str:
        """``est-001``, ``est-002``…: el siguiente número libre."""
        with self._engine.connect() as conn:
            codes = {r[0] for r in conn.execute(sa.select(t.estacion.c.codigo))}
        n = len(codes) + 1
        while f"est-{n:03d}" in codes:
            n += 1
        return f"est-{n:03d}"

    def unknown_sensors(self, keys: list[str]) -> list[str]:
        """Claves que no existen en el catálogo o están desactivadas."""
        with self._engine.connect() as conn:
            valid = {
                r[0]
                for r in conn.execute(
                    sa.select(t.sensor_catalogo.c.clave).where(t.sensor_catalogo.c.activo.is_(True))
                )
            }
        return [k for k in keys if k not in valid]

    # -- escritura -------------------------------------------------------------

    def create(
        self,
        *,
        code: str,
        name: str,
        description: str | None,
        address: str | None,
        latitude: float,
        longitude: float,
        sensors: list[str],
        created_by: uuid.UUID,
        credential_user: str,
        credential_synced: bool,
        now: datetime,
    ) -> StationRecord:
        try:
            with self._engine.begin() as conn:
                station_id = conn.execute(
                    sa.insert(t.estacion).values(
                        codigo=code,
                        nombre=name,
                        descripcion=description,
                        direccion=address,
                        latitud=latitude,
                        longitud=longitude,
                        estado=StationState.NO_DATA.value,
                        creada_en=_utc(now),
                        creada_por=created_by,
                        version=1,
                    )
                ).inserted_primary_key[0]
                for key in sensors:
                    sensor_id = conn.execute(
                        sa.select(t.sensor_catalogo.c.id).where(t.sensor_catalogo.c.clave == key)
                    ).scalar_one()
                    conn.execute(
                        sa.insert(t.estacion_sensor).values(
                            estacion_id=station_id, sensor_id=sensor_id, asignado_en=_utc(now)
                        )
                    )
                conn.execute(
                    sa.insert(t.credencial_estacion).values(
                        estacion_id=station_id,
                        usuario_broker=credential_user,
                        creada_en=_utc(now),
                        sincronizada_con_broker=credential_synced,
                    )
                )
        except IntegrityError as exc:
            raise ResourceConflictError("Ya existe una estación con ese código") from exc
        record = self.get(station_id)
        assert record is not None  # noqa: S101
        return record

    def update(self, station_id: int, expected_version: int, values: dict) -> StationRecord:
        """Actualiza campos de una estación no eliminada con control de versión optimista."""
        with self._engine.begin() as conn:
            result = conn.execute(
                sa.update(t.estacion)
                .where(
                    t.estacion.c.id == station_id,
                    t.estacion.c.version == expected_version,
                    t.estacion.c.estado != StationState.DELETED.value,
                )
                .values(**values, version=t.estacion.c.version + 1)
            )
            if result.rowcount == 0:
                self._explain_failure(conn, station_id)
        record = self.get(station_id)
        assert record is not None  # noqa: S101
        return record

    def transition(
        self,
        station_id: int,
        from_state: StationState,
        to_state: StationState,
        extra: dict | None = None,
    ) -> StationRecord:
        """Cambia el estado solo si sigue siendo ``from_state`` (evita carreras entre administradores)."""
        with self._engine.begin() as conn:
            result = conn.execute(
                sa.update(t.estacion)
                .where(t.estacion.c.id == station_id, t.estacion.c.estado == from_state.value)
                .values(estado=to_state.value, version=t.estacion.c.version + 1, **(extra or {}))
            )
            if result.rowcount == 0:
                self._explain_failure(conn, station_id)
        record = self.get(station_id)
        assert record is not None  # noqa: S101
        return record

    @staticmethod
    def _explain_failure(conn: sa.Connection, station_id: int) -> None:
        row = conn.execute(
            sa.select(t.estacion.c.estado, t.estacion.c.version).where(
                t.estacion.c.id == station_id
            )
        ).first()
        if row is None:
            raise ResourceNotFoundError("Estación no encontrada")
        if row.estado == StationState.DELETED.value:
            raise ResourceConflictError("La estación está eliminada", {"state": row.estado})
        raise ResourceConflictError(
            "La estación cambió mientras la editaba; recargue e intente de nuevo",
            {"current_version": row.version, "state": row.estado},
        )

    def mark_credential_regenerated(self, station_id: int, synced: bool, now: datetime) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.update(t.credencial_estacion)
                .where(t.credencial_estacion.c.estacion_id == station_id)
                .values(regenerada_en=_utc(now), revocada_en=None, sincronizada_con_broker=synced)
            )

    def revoke_credential(self, station_id: int, now: datetime) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.update(t.credencial_estacion)
                .where(t.credencial_estacion.c.estacion_id == station_id)
                .values(revocada_en=_utc(now))
            )
