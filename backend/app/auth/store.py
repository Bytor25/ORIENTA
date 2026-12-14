"""Persistencia de administradores y sesiones (SQLAlchemy Core)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import sqlalchemy as sa

from app.db import tables as t


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)


def _aware(moment: datetime | None) -> datetime | None:
    if moment is None:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


@dataclass(frozen=True)
class AdminRecord:
    id: uuid.UUID
    name: str
    email: str
    password_hash: str | None  # None en cuentas eliminadas
    state: str  # New, Active o Deleted


@dataclass(frozen=True)
class AdminListing:
    id: uuid.UUID
    name: str
    email: str
    state: str
    created_at: datetime | None


@dataclass(frozen=True)
class RecoveryToken:
    id: int
    admin_id: uuid.UUID
    created_at: datetime
    expires_at: datetime
    used_at: datetime | None
    invalidated_at: datetime | None
    kind: str


@dataclass(frozen=True)
class SessionRecord:
    id: str
    admin_id: uuid.UUID
    created_at: datetime
    expires_at: datetime
    last_activity_at: datetime
    revoked_at: datetime | None


class AdminStore:
    def __init__(self, engine: sa.Engine) -> None:
        self._engine = engine

    @staticmethod
    def _admin(row) -> AdminRecord:
        return AdminRecord(row.id, row.nombre, row.correo, row.hash_contrasena, row.estado)

    def create_admin(
        self, name: str, email: str, password_hash: str | None, state: str, now: datetime
    ) -> AdminRecord:
        admin_id = uuid.uuid4()
        with self._engine.begin() as conn:
            conn.execute(
                sa.insert(t.administrador).values(
                    id=admin_id,
                    nombre=name,
                    correo=email,
                    hash_contrasena=password_hash,
                    estado=state,
                    creado_en=_utc(now),
                    activado_en=_utc(now) if state == "Active" else None,
                )
            )
        return AdminRecord(admin_id, name, email, password_hash, state)

    def get_by_email(self, email: str) -> AdminRecord | None:
        with self._engine.connect() as conn:
            row = conn.execute(
                sa.select(t.administrador).where(t.administrador.c.correo == email)
            ).first()
        return self._admin(row) if row else None

    def get_by_id(self, admin_id: uuid.UUID) -> AdminRecord | None:
        with self._engine.connect() as conn:
            row = conn.execute(
                sa.select(t.administrador).where(t.administrador.c.id == admin_id)
            ).first()
        return self._admin(row) if row else None

    def list_admins(self) -> list[AdminListing]:
        """Administradores que no están eliminados (V-33), del más antiguo al más nuevo."""
        with self._engine.connect() as conn:
            rows = conn.execute(
                sa.select(t.administrador)
                .where(t.administrador.c.estado != "Deleted")
                .order_by(t.administrador.c.creado_en, t.administrador.c.nombre)
            ).all()
        return [AdminListing(r.id, r.nombre, r.correo, r.estado, _aware(r.creado_en)) for r in rows]

    def count_active(self) -> int:
        with self._engine.connect() as conn:
            return conn.execute(
                sa.select(sa.func.count())
                .select_from(t.administrador)
                .where(t.administrador.c.estado == "Active")
            ).scalar_one()

    # -- sesiones -----------------------------------------------------------

    def create_session(
        self, token_hash: str, admin_id: uuid.UUID, now: datetime, expires_at: datetime
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.insert(t.sesion).values(
                    id=token_hash,
                    administrador_id=admin_id,
                    creada_en=_utc(now),
                    vence_en=_utc(expires_at),
                    ultima_actividad_en=_utc(now),
                )
            )

    def get_session(self, token_hash: str) -> SessionRecord | None:
        with self._engine.connect() as conn:
            row = conn.execute(sa.select(t.sesion).where(t.sesion.c.id == token_hash)).first()
        if not row:
            return None
        return SessionRecord(
            row.id,
            row.administrador_id,
            _aware(row.creada_en),
            _aware(row.vence_en),
            _aware(row.ultima_actividad_en),
            _aware(row.revocada_en),
        )

    def touch_session(self, token_hash: str, now: datetime) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.update(t.sesion)
                .where(t.sesion.c.id == token_hash)
                .values(ultima_actividad_en=_utc(now))
            )

    def purge_sessions(self, now: datetime, idle_timeout: timedelta) -> int:
        """Borra las sesiones que ya no sirven: vencidas, revocadas o inactivas más de ``idle_timeout``."""
        now = _utc(now)
        with self._engine.begin() as conn:
            return conn.execute(
                sa.delete(t.sesion).where(
                    sa.or_(
                        t.sesion.c.vence_en <= now,
                        t.sesion.c.revocada_en.is_not(None),
                        t.sesion.c.ultima_actividad_en <= now - idle_timeout,
                    )
                )
            ).rowcount

    def revoke_session(self, token_hash: str, now: datetime) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.update(t.sesion)
                .where(t.sesion.c.id == token_hash, t.sesion.c.revocada_en.is_(None))
                .values(revocada_en=_utc(now))
            )

    def revoke_all_sessions(self, admin_id: uuid.UUID, now: datetime) -> None:
        """Para cuando cambie la contraseña o se elimine la cuenta (RQ-48, RQ-140)."""
        with self._engine.begin() as conn:
            conn.execute(
                sa.update(t.sesion)
                .where(t.sesion.c.administrador_id == admin_id, t.sesion.c.revocada_en.is_(None))
                .values(revocada_en=_utc(now))
            )

    # -- cuenta ---------------------------------------------------------------

    def set_password(self, admin_id: uuid.UUID, new_hash: str, previous_hash: str | None) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.update(t.administrador)
                .where(t.administrador.c.id == admin_id)
                .values(hash_contrasena=new_hash, hash_contrasena_anterior=previous_hash)
            )

    def activate(self, admin_id: uuid.UUID, password_hash: str, now: datetime) -> bool:
        """New -> Active con su contraseña. False si la cuenta ya no estaba en *New*."""
        with self._engine.begin() as conn:
            result = conn.execute(
                sa.update(t.administrador)
                .where(t.administrador.c.id == admin_id, t.administrador.c.estado == "New")
                .values(estado="Active", hash_contrasena=password_hash, activado_en=_utc(now))
            )
        return result.rowcount == 1

    def set_name(self, admin_id: uuid.UUID, name: str) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.update(t.administrador)
                .where(t.administrador.c.id == admin_id)
                .values(nombre=name)
            )

    def set_name_and_email(self, admin_id: uuid.UUID, name: str, email: str) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.update(t.administrador)
                .where(t.administrador.c.id == admin_id)
                .values(nombre=name, correo=email)
            )

    def anonymize(
        self,
        admin_id: uuid.UUID,
        now: datetime,
        name: str,
        fake_email: str,
        deleted_by: uuid.UUID | None = None,
    ) -> None:
        """Eliminación de cuenta (RN-20): se conserva el ID; nombre, correo y contraseña se reemplazan."""
        with self._engine.begin() as conn:
            conn.execute(
                sa.update(t.administrador)
                .where(t.administrador.c.id == admin_id)
                .values(
                    estado="Deleted",
                    nombre=name,
                    correo=fake_email,
                    hash_contrasena=None,
                    hash_contrasena_anterior=None,
                    eliminado_en=_utc(now),
                    eliminado_por=deleted_by or admin_id,
                )
            )

    # -- enlaces de cuenta (recuperación y activación) --------------------------------

    @staticmethod
    def _invalidate(conn, admin_id: uuid.UUID, now: datetime) -> None:
        conn.execute(
            sa.update(t.token_recuperacion)
            .where(
                t.token_recuperacion.c.administrador_id == admin_id,
                t.token_recuperacion.c.usado_en.is_(None),
                t.token_recuperacion.c.invalidado_en.is_(None),
            )
            .values(invalidado_en=_utc(now))
        )

    def invalidate_tokens(self, admin_id: uuid.UUID, now: datetime) -> None:
        """Anula los enlaces pendientes: al eliminar la cuenta o cambiar su correo (RF-332, RF-341)."""
        with self._engine.begin() as conn:
            self._invalidate(conn, admin_id, now)

    def create_token(
        self,
        admin_id: uuid.UUID,
        token_hash: str,
        now: datetime,
        expires_at: datetime,
        kind: str = "recuperacion",
    ) -> None:
        with self._engine.begin() as conn:
            self._invalidate(conn, admin_id, now)  # uno nuevo invalida los anteriores
            conn.execute(
                sa.insert(t.token_recuperacion).values(
                    administrador_id=admin_id,
                    token_hash=token_hash,
                    creado_en=_utc(now),
                    vence_en=_utc(expires_at),
                    tipo=kind,
                )
            )

    def get_token(self, token_hash: str) -> RecoveryToken | None:
        with self._engine.connect() as conn:
            row = conn.execute(
                sa.select(t.token_recuperacion).where(
                    t.token_recuperacion.c.token_hash == token_hash
                )
            ).first()
        if not row:
            return None
        return RecoveryToken(
            row.id,
            row.administrador_id,
            _aware(row.creado_en),
            _aware(row.vence_en),
            _aware(row.usado_en),
            _aware(row.invalidado_en),
            row.tipo,
        )

    def use_token(self, token_id: int, now: datetime) -> bool:
        """Marca el enlace como usado. False si ya lo estaba (evita usarlo dos veces a la vez)."""
        with self._engine.begin() as conn:
            result = conn.execute(
                sa.update(t.token_recuperacion)
                .where(
                    t.token_recuperacion.c.id == token_id,
                    t.token_recuperacion.c.usado_en.is_(None),
                    t.token_recuperacion.c.invalidado_en.is_(None),
                )
                .values(usado_en=_utc(now))
            )
        return result.rowcount == 1

    def token_requests_since(
        self, admin_id: uuid.UUID, since: datetime, kind: str = "recuperacion"
    ) -> list[datetime]:
        with self._engine.connect() as conn:
            rows = conn.execute(
                sa.select(t.token_recuperacion.c.creado_en)
                .where(
                    t.token_recuperacion.c.administrador_id == admin_id,
                    t.token_recuperacion.c.creado_en > _utc(since),
                    t.token_recuperacion.c.tipo == kind,
                )
                .order_by(t.token_recuperacion.c.creado_en)
            ).all()
        return [_aware(r[0]) for r in rows]
