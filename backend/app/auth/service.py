"""Inicio y cierre de sesión, autenticación de cada petición y verificación de contraseña."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.auth import passwords
from app.auth.attempts import LoginAttempts
from app.auth.store import AdminRecord, AdminStore
from app.core.exceptions import (
    InvalidValidationError,
    ResourceConflictError,
    TooManyAttemptsError,
    UnauthorizedError,
)

# Vencimiento de la sesión (RQ-06): absoluto y por inactividad. Valores propuestos.
DEFAULT_SESSION_TTL = timedelta(hours=12)
DEFAULT_IDLE_TIMEOUT = timedelta(minutes=30)

# La última actividad se anota como mucho una vez por minuto: no hace falta una escritura por
# petición (B-11) y el margen es mínimo frente al límite de inactividad.
TOUCH_EVERY = timedelta(seconds=60)

# Mismo mensaje para cualquier fallo: no revela si el correo existe ni si la
# cuenta está pendiente de activación (RQ-09).
INVALID_CREDENTIALS = "Correo o contraseña incorrectos"


@dataclass(frozen=True)
class AdminPrincipal:
    id: uuid.UUID
    name: str
    email: str


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class AuthService:
    def __init__(
        self,
        store: AdminStore,
        session_ttl: timedelta = DEFAULT_SESSION_TTL,
        idle_timeout: timedelta = DEFAULT_IDLE_TIMEOUT,
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
        attempts: LoginAttempts | None = None,
    ) -> None:
        self._store = store
        self._attempts = attempts
        self._ttl = session_ttl
        self._idle = idle_timeout
        self._now = now_fn

    # -- cuentas ----------------------------------------------------------------

    def create_admin(self, name: str, email: str, password: str) -> AdminRecord:
        """Crea un administrador *Active*. Es el camino del primer administrador
        (durante el despliegue, ``RQ-125``); a los demás los registra otro
        administrador con ``create_pending_admin``."""
        name, email = self._identity(name, email)
        problems = passwords.password_problems(password)
        if problems:
            raise InvalidValidationError(
                "La contraseña no cumple la política: " + "; ".join(problems),
                details={"field": "password", "problems": problems},
            )
        self._ensure_free(email)
        return self._store.create_admin(
            name, email, passwords.hash_password(password), "Active", self._now()
        )

    def create_pending_admin(self, name: str, email: str) -> AdminRecord:
        """Cuenta *New*, sin contraseña: la define su dueño con el enlace de activación (V-36)."""
        name, email = self._identity(name, email)
        self._ensure_free(email)
        return self._store.create_admin(name, email, None, "New", self._now())

    @staticmethod
    def _identity(name: str, email: str) -> tuple[str, str]:
        name = " ".join(name.split())
        email = passwords.normalize_email(email)
        if not name or len(name) > 128 or "@" not in email or len(email) > 254:
            raise InvalidValidationError("Nombre y correo válidos son obligatorios")
        return name, email

    def _ensure_free(self, email: str) -> None:
        if self._store.get_by_email(email) is not None:
            raise ResourceConflictError("Ya existe un administrador con ese correo")

    # -- sesión -----------------------------------------------------------------

    def login(self, email: str, password: str, ip: str | None = None) -> tuple[str, AdminPrincipal]:
        email = passwords.normalize_email(email)
        if self._attempts:
            wait = self._attempts.blocked_for(email, ip)
            if (
                wait.total_seconds() > 0
            ):  # no se comprueba la contraseña: acertarla no salta el bloqueo
                raise TooManyAttemptsError(int(wait.total_seconds()) + 1)
        admin = self._store.get_by_email(email)
        # Se verifica siempre (con un hash ficticio si no existe) para igualar tiempos.
        valid = passwords.verify_password(
            (admin.password_hash if admin else None) or passwords.DUMMY_HASH, password
        )
        if admin is None or not valid or admin.state != "Active":
            if self._attempts:
                self._attempts.record_failure(email, ip)
                self._attempts.purge_old()
            raise UnauthorizedError(INVALID_CREDENTIALS)  # RF-07: New y Deleted no inician sesión
        if self._attempts:
            self._attempts.clear_account(email)
        token = secrets.token_urlsafe(32)
        now = self._now()
        self._store.create_session(_token_hash(token), admin.id, now, now + self._ttl)
        self._store.purge_sessions(
            now, self._idle
        )  # B-11: las que ya no sirven se borran al iniciar sesión
        return token, AdminPrincipal(admin.id, admin.name, admin.email)

    def authenticate(self, token: str | None) -> AdminPrincipal | None:
        if not token:
            return None
        key = _token_hash(token)
        session = self._store.get_session(key)
        now = self._now()
        if (
            session is None
            or session.revoked_at is not None
            or now >= session.expires_at
            or now - session.last_activity_at > self._idle
        ):
            return None
        admin = self._store.get_by_id(session.admin_id)
        if admin is None or admin.state != "Active":
            return None
        if now - session.last_activity_at >= TOUCH_EVERY:
            self._store.touch_session(key, now)
        return AdminPrincipal(admin.id, admin.name, admin.email)

    def logout(self, token: str | None) -> None:
        if token:
            self._store.revoke_session(_token_hash(token), self._now())

    # -- verificación para acciones sensibles (V-08, V-19) -------------------------

    def verify_password(self, admin_id: uuid.UUID, password: str) -> bool:
        admin = self._store.get_by_id(admin_id)
        return bool(admin) and passwords.verify_password(admin.password_hash, password)
