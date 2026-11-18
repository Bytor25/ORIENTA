"""Persistencia de administradores y sesiones (SQLAlchemy Core)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

import sqlalchemy as sa

from app.db import tables as t


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(timezone.utc) if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def _aware(moment: datetime | None) -> datetime | None:
    if moment is None:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


@dataclass(frozen=True)
class AdminRecord:
    id: uuid.UUID
    name: str
    email: str
    password_hash: str
    state: str  # New, Active o Deleted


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

    def create_admin(self, name: str, email: str, password_hash: str, state: str, now: datetime) -> AdminRecord:
        admin_id = uuid.uuid4()
        with self._engine.begin() as conn:
            conn.execute(
                sa.insert(t.administrador).values(
                    id=admin_id, nombre=name, correo=email, hash_contrasena=password_hash,
                    estado=state, creado_en=_utc(now),
                    activado_en=_utc(now) if state == "Active" else None,
                )
            )
        return AdminRecord(admin_id, name, email, password_hash, state)

    def get_by_email(self, email: str) -> AdminRecord | None:
        with self._engine.connect() as conn:
            row = conn.execute(sa.select(t.administrador).where(t.administrador.c.correo == email)).first()
        return self._admin(row) if row else None

    def get_by_id(self, admin_id: uuid.UUID) -> AdminRecord | None:
        with self._engine.connect() as conn:
            row = conn.execute(sa.select(t.administrador).where(t.administrador.c.id == admin_id)).first()
        return self._admin(row) if row else None

    def count_active(self) -> int:
        with self._engine.connect() as conn:
            return conn.execute(
                sa.select(sa.func.count()).select_from(t.administrador).where(t.administrador.c.estado == "Active")
            ).scalar_one()

    # -- sesiones -----------------------------------------------------------

    def create_session(self, token_hash: str, admin_id: uuid.UUID, now: datetime, expires_at: datetime) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.insert(t.sesion).values(
                    id=token_hash, administrador_id=admin_id, creada_en=_utc(now),
                    vence_en=_utc(expires_at), ultima_actividad_en=_utc(now),
                )
            )

    def get_session(self, token_hash: str) -> SessionRecord | None:
        with self._engine.connect() as conn:
            row = conn.execute(sa.select(t.sesion).where(t.sesion.c.id == token_hash)).first()
        if not row:
            return None
        return SessionRecord(
            row.id, row.administrador_id, _aware(row.creada_en), _aware(row.vence_en),
            _aware(row.ultima_actividad_en), _aware(row.revocada_en),
        )

    def touch_session(self, token_hash: str, now: datetime) -> None:
        with self._engine.begin() as conn:
            conn.execute(sa.update(t.sesion).where(t.sesion.c.id == token_hash).values(ultima_actividad_en=_utc(now)))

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
