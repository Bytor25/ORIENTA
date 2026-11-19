"""Límite de intentos de inicio de sesión (RQ-05, RNF-07).

Se cuentan los intentos **fallidos** recientes por cuenta (correo normalizado) y por IP. Al
llegar al límite se bloquea, y cada fallo adicional alarga el bloqueo (1, 2, 4… minutos hasta
un máximo). El bloqueo no depende de que la cuenta exista: así no revela qué correos son
válidos (RQ-09). Mientras dure, no se comprueba la contraseña: acertarla no lo salta.

Los intentos se guardan en la base de datos, por lo que el límite vale aunque haya varios
procesos o se reinicie el servidor. La clave es un SHA-256, no el correo ni la IP.
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import sqlalchemy as sa

from app.db import tables as t

log = logging.getLogger("auth.attempts")


def _key(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)


@dataclass(frozen=True)
class LoginLimits:
    max_failures_account: int = 5
    max_failures_ip: int = 20
    window: timedelta = timedelta(minutes=15)
    max_lock: timedelta = timedelta(minutes=30)
    max_recovery_per_ip: int = 10  # solicitudes de recuperación por IP dentro de la ventana


class LoginAttempts:
    def __init__(
        self,
        engine: sa.Engine,
        limits: LoginLimits = LoginLimits(),
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._engine = engine
        self._limits = limits
        self._now = now_fn

    def _failures(self, conn: sa.Connection, kind: str, key: str, now: datetime) -> list[datetime]:
        rows = conn.execute(
            sa.select(t.intento_login.c.ocurrido_en)
            .where(
                t.intento_login.c.tipo == kind,
                t.intento_login.c.clave == key,
                t.intento_login.c.ocurrido_en > _utc(now - self._limits.window),
            )
            .order_by(t.intento_login.c.ocurrido_en)
        ).all()
        return [_utc(r[0]) for r in rows]

    def _retry_after(self, failures: list[datetime], limit: int, now: datetime) -> timedelta:
        """Tiempo que falta de bloqueo (0 si no está bloqueado). Cada fallo sobre el límite lo duplica."""
        if len(failures) < limit:
            return timedelta(0)
        extra = len(failures) - limit  # 0 en el primer bloqueo
        lock = min(timedelta(minutes=2**extra), self._limits.max_lock)
        return max(timedelta(0), failures[-1] + lock - _utc(now))

    def blocked_for(self, email: str, ip: str | None) -> timedelta:
        """Cuánto falta para poder intentar de nuevo; ``timedelta(0)`` si puede intentar."""
        now = self._now()
        with self._engine.connect() as conn:
            waits = [
                self._retry_after(
                    self._failures(conn, "cuenta", _key(email), now),
                    self._limits.max_failures_account,
                    now,
                )
            ]
            if ip:
                waits.append(
                    self._retry_after(
                        self._failures(conn, "ip", _key(ip), now), self._limits.max_failures_ip, now
                    )
                )
        return max(waits)

    def record_failure(self, email: str, ip: str | None) -> None:
        now = _utc(self._now())
        rows = [{"tipo": "cuenta", "clave": _key(email), "ocurrido_en": now}]
        if ip:
            rows.append({"tipo": "ip", "clave": _key(ip), "ocurrido_en": now})
        with self._engine.begin() as conn:
            conn.execute(sa.insert(t.intento_login), rows)
        log.warning("Intento de inicio de sesión fallido (clave de cuenta %s…)", _key(email)[:8])

    def clear_account(self, email: str) -> None:
        """Un inicio correcto borra los fallos de esa cuenta (no los de la IP)."""
        with self._engine.begin() as conn:
            conn.execute(
                sa.delete(t.intento_login).where(
                    t.intento_login.c.tipo == "cuenta", t.intento_login.c.clave == _key(email)
                )
            )

    # -- acciones sensibles con sesión (cambiar contraseña, eliminar cuenta) ---------------------
    # Piden la contraseña actual: sin límite, una sesión robada serviría para adivinarla. Los
    # fallos se cuentan por administrador (misma tabla, clave con prefijo) y alargan el bloqueo igual
    # que en el inicio de sesión. Cambiar y eliminar comparten el contador: es la misma contraseña.

    def sensitive_blocked_for(self, admin_id: object) -> timedelta:
        now = self._now()
        with self._engine.connect() as conn:
            failures = self._failures(conn, "cuenta", _key(f"sensible:{admin_id}"), now)
        return self._retry_after(failures, self._limits.max_failures_account, now)

    def record_sensitive_failure(self, admin_id: object) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.insert(t.intento_login),
                [
                    {
                        "tipo": "cuenta",
                        "clave": _key(f"sensible:{admin_id}"),
                        "ocurrido_en": _utc(self._now()),
                    }
                ],
            )
        log.warning(
            "Contraseña actual incorrecta en una acción sensible (administrador %s)", admin_id
        )

    def clear_sensitive(self, admin_id: object) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                sa.delete(t.intento_login).where(
                    t.intento_login.c.tipo == "cuenta",
                    t.intento_login.c.clave == _key(f"sensible:{admin_id}"),
                )
            )

    # -- recuperación de contraseña por IP (V-10) ------------------------------------------------
    # Cuenta todas las solicitudes, no solo las fallidas: la respuesta es siempre la misma.

    def recovery_allowed(self, ip: str | None) -> bool:
        if not ip:
            return True
        now = self._now()
        with self._engine.connect() as conn:
            count = len(self._failures(conn, "ip", _key(f"recuperar:{ip}"), now))
        return count < self._limits.max_recovery_per_ip

    def record_recovery_request(self, ip: str | None) -> None:
        if not ip:
            return
        with self._engine.begin() as conn:
            conn.execute(
                sa.insert(t.intento_login),
                [
                    {
                        "tipo": "ip",
                        "clave": _key(f"recuperar:{ip}"),
                        "ocurrido_en": _utc(self._now()),
                    }
                ],
            )

    def purge_old(self) -> int:
        """Borra intentos fuera de la ventana; conviene llamarlo de vez en cuando."""
        with self._engine.begin() as conn:
            return conn.execute(
                sa.delete(t.intento_login).where(
                    t.intento_login.c.ocurrido_en <= _utc(self._now() - self._limits.window)
                )
            ).rowcount
