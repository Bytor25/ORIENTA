"""Cuenta del administrador: contraseña, perfil, eliminación, registro y recuperación (F3.4, F3.5)."""

from __future__ import annotations

import hashlib
import logging
import secrets
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.auth import passwords
from app.auth.attempts import LoginAttempts
from app.auth.mail import EmailSender
from app.auth.service import AdminPrincipal, AuthService
from app.auth.store import AdminListing, AdminStore
from app.core.exceptions import (
    InvalidValidationError,
    ResourceConflictError,
    ResourceNotFoundError,
    TooManyAttemptsError,
)

log = logging.getLogger("auth.accounts")

DELETED_NAME = "Usuario no disponible"  # RN-20, PA-40
INVALID_LINK = "El enlace no es válido: venció, ya se usó o se pidió uno más reciente"


@dataclass(frozen=True)
class RecoveryPolicy:
    """Valores propuestos (``PA-29``): a confirmar con el director."""

    link_ttl: timedelta = timedelta(minutes=30)
    min_resend_wait: timedelta = timedelta(seconds=60)
    max_per_hour: int = 5


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _fields(**problems: str) -> dict:
    return {"fields": problems}


class AccountService:
    def __init__(
        self,
        store: AdminStore,
        auth: AuthService,
        mailer: EmailSender,
        public_base_url: str,
        policy: RecoveryPolicy = RecoveryPolicy(),
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
        attempts: LoginAttempts | None = None,
    ) -> None:
        self._store, self._auth, self._mailer = store, auth, mailer
        self._attempts = attempts
        self._base_url = public_base_url.rstrip("/")
        self._policy = policy
        self._now = now_fn

    # -- contraseña con sesión (V-21) ------------------------------------------------------

    def _check_new_password(self, new: str, current_hash: str | None) -> None:
        problems = passwords.password_problems(new)
        if problems:
            raise InvalidValidationError(
                "La contraseña no cumple la política: " + "; ".join(problems),
                _fields(new_password="La contraseña " + "; ".join(problems)),
            )
        if current_hash and passwords.verify_password(current_hash, new):
            raise InvalidValidationError(
                "La nueva contraseña no puede ser igual a la anterior",
                _fields(new_password="No puede ser igual a la contraseña actual"),
            )

    def _verify_sensitive(self, admin: AdminPrincipal, password: str):
        """Comprueba la contraseña actual con límite de intentos (``B-05``). Devuelve el registro o
        ``None`` si es incorrecta. Mientras esté bloqueado no se comprueba: acertarla no lo salta."""
        if self._attempts:
            wait = self._attempts.sensitive_blocked_for(admin.id)
            if wait.total_seconds() > 0:
                raise TooManyAttemptsError(int(wait.total_seconds()) + 1)
        record = self._store.get_by_id(admin.id)
        if record is None or not passwords.verify_password(record.password_hash or "", password):
            if self._attempts:
                self._attempts.record_sensitive_failure(admin.id)
            return None
        if self._attempts:
            self._attempts.clear_sensitive(admin.id)
        return record

    def change_password(self, admin: AdminPrincipal, current: str, new: str) -> None:
        record = self._verify_sensitive(admin, current)
        if record is None:
            raise InvalidValidationError(
                "La contraseña actual es incorrecta",
                _fields(current_password="Contraseña incorrecta"),
            )
        self._check_new_password(new, record.password_hash)
        self._store.set_password(admin.id, passwords.hash_password(new), record.password_hash)
        # Cierra las demás sesiones: si alguien más la tenía abierta, deja de servir (RQ-48).
        self._store.revoke_all_sessions(admin.id, self._now())

    # -- perfil (V-11, V-12) ---------------------------------------------------------------

    @staticmethod
    def _clean_name(name: str) -> str:
        name = " ".join(name.split())
        if not name:
            raise InvalidValidationError(
                "El nombre es obligatorio", _fields(name="El nombre es obligatorio")
            )
        if len(name) > 128:
            raise InvalidValidationError(
                "El nombre es demasiado largo", _fields(name="Máximo 128 caracteres")
            )
        return name

    def update_name(self, admin: AdminPrincipal, name: str) -> AdminPrincipal:
        name = self._clean_name(name)
        self._store.set_name(admin.id, name)
        return AdminPrincipal(admin.id, name, admin.email)

    def delete_account(self, admin: AdminPrincipal, password: str) -> None:
        """Eliminación de la propia cuenta (V-19). Regla por defecto (``PA-40``): no se puede eliminar
        al último administrador activo, para que la plataforma no se quede sin quién la administre."""
        if self._verify_sensitive(admin, password) is None:
            raise InvalidValidationError(
                "Contraseña incorrecta", _fields(password="Contraseña incorrecta")
            )
        if self._store.count_active() <= 1:
            raise ResourceConflictError(
                "Es el último administrador activo: registre a otro antes de eliminar esta cuenta"
            )
        now = self._now()
        self._store.anonymize(
            admin.id, now, DELETED_NAME, f"eliminado-{uuid.uuid4().hex}@invalid.local"
        )
        self._store.revoke_all_sessions(admin.id, now)

    # -- registrar a otro administrador (V-13) -----------------------------------------------

    def register_admin(
        self, creator: AdminPrincipal, name: str, email: str, password: str
    ) -> AdminPrincipal:
        """La cuenta queda *Active* con la contraseña indicada. Cómo se la comunica el administrador
        a la persona y si debe cambiarla al primer ingreso sigue abierto (``PA-48``)."""
        try:
            record = self._auth.create_admin(name, email, password)
        except ResourceConflictError:
            raise ResourceConflictError(
                "Ya existe un administrador con ese correo", _fields(email="Ya está registrado")
            ) from None
        except InvalidValidationError as exc:
            if exc.details.get("field") == "password":
                raise InvalidValidationError(
                    exc.message,
                    _fields(password="La contraseña " + "; ".join(exc.details.get("problems", []))),
                ) from None
            raise InvalidValidationError(
                exc.message, _fields(name="Nombre y correo válidos son obligatorios")
            ) from None
        log.info("Administrador %s registró la cuenta %s", creator.id, record.id)
        return AdminPrincipal(record.id, record.name, record.email)

    # -- gestión de otros administradores (V-33, V-34, V-35; ``E-03``) --------------------------

    def list_admins(self) -> list[AdminListing]:
        return self._store.list_admins()

    def _other_admin(self, actor: AdminPrincipal, target_id: uuid.UUID, what: str):
        """El administrador a gestionar: existe, no está eliminado y no es quien actúa (eso va por
        *Mi perfil*, que cuida la sesión propia y la regla del último administrador)."""
        record = self._store.get_by_id(target_id)
        if record is None or record.state == "Deleted":
            raise ResourceNotFoundError("El administrador no existe")
        if record.id == actor.id:
            raise InvalidValidationError(f"Para {what} su propia cuenta use *Mi perfil*")
        return record

    def update_other(
        self, actor: AdminPrincipal, target_id: uuid.UUID, name: str, email: str
    ) -> AdminListing:
        """Edita nombre y correo de otro administrador. Si cambia el correo se cierran sus sesiones."""
        record = self._other_admin(actor, target_id, "editar")
        name = self._clean_name(name)
        email = passwords.normalize_email(email)
        if "@" not in email or len(email) > 254:
            raise InvalidValidationError(
                "El correo no es válido", _fields(email="Correo no válido")
            )
        if email != record.email:
            clash = self._store.get_by_email(email)
            if clash is not None and clash.id != record.id:
                raise ResourceConflictError(
                    "Ya existe un administrador con ese correo", _fields(email="Ya está registrado")
                )
        self._store.set_name_and_email(record.id, name, email)
        if email != record.email:
            self._store.revoke_all_sessions(record.id, self._now())
        log.info("Administrador %s editó la cuenta %s", actor.id, record.id)
        return next(a for a in self._store.list_admins() if a.id == record.id)

    def delete_other(self, actor: AdminPrincipal, target_id: uuid.UUID, password: str) -> None:
        """Elimina (anonimiza, como V-19) a otro administrador pidiendo la contraseña de quien actúa."""
        record = self._other_admin(actor, target_id, "eliminar")
        if self._verify_sensitive(actor, password) is None:
            raise InvalidValidationError(
                "Contraseña incorrecta", _fields(password="Contraseña incorrecta")
            )
        now = self._now()
        self._store.anonymize(
            record.id,
            now,
            DELETED_NAME,
            f"eliminado-{uuid.uuid4().hex}@invalid.local",
            deleted_by=actor.id,
        )
        self._store.revoke_all_sessions(record.id, now)
        log.info("Administrador %s eliminó la cuenta %s", actor.id, record.id)

    # -- recuperación de contraseña (V-10) ---------------------------------------------------

    def request_recovery(self, email: str, ip: str | None = None) -> None:
        """Siempre termina sin error y sin dar pistas: exista o no la cuenta, la respuesta es la misma
        (RF-91). Solo cuentas *Active* reciben el enlace. Hay espera entre reenvíos y un máximo por hora
        por cuenta, y un máximo de solicitudes por IP (``B-06``) que también se ignora sin avisar."""
        if self._attempts:
            if not self._attempts.recovery_allowed(ip):
                return
            self._attempts.record_recovery_request(ip)
        record = self._store.get_by_email(passwords.normalize_email(email))
        if record is None or record.state != "Active":
            return
        now = self._now()
        recent = self._store.recovery_requests_since(record.id, now - timedelta(hours=1))
        if len(recent) >= self._policy.max_per_hour:
            return
        if recent and now - recent[-1] < self._policy.min_resend_wait:
            return
        token = secrets.token_urlsafe(32)
        self._store.create_recovery_token(record.id, _hash(token), now, now + self._policy.link_ttl)
        minutes = int(self._policy.link_ttl.total_seconds() // 60)
        self._mailer.send(
            record.email,
            "Recuperación de contraseña",
            f"Hola {record.name},\n\nPara definir una contraseña nueva abra este enlace "
            f"(vale {minutes} minutos y solo se puede usar una vez):\n\n"
            f"{self._base_url}/reset?token={token}\n\n"
            "Si usted no lo pidió, ignore este mensaje: su contraseña no cambia.",
        )

    def check_recovery_token(self, token: str) -> bool:
        return self._valid_token(token) is not None

    def _valid_token(self, token: str):
        found = self._store.get_recovery_token(_hash(token)) if token else None
        if (
            found is None
            or found.used_at is not None
            or found.invalidated_at is not None
            or self._now() >= found.expires_at
        ):
            return None
        return found

    def reset_password(self, token: str, new: str) -> None:
        found = self._valid_token(token)
        if found is None:
            raise InvalidValidationError(INVALID_LINK)
        record = self._store.get_by_id(found.admin_id)
        if record is None or record.state != "Active":
            raise InvalidValidationError(INVALID_LINK)
        self._check_new_password(new, record.password_hash)
        if not self._store.use_recovery_token(found.id, self._now()):  # dos usos a la vez: gana uno
            raise InvalidValidationError(INVALID_LINK)
        self._store.set_password(record.id, passwords.hash_password(new), record.password_hash)
        self._store.revoke_all_sessions(record.id, self._now())
