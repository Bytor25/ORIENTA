"""Contraseñas: Argon2id (RNF-07) y política de la especificación (RN-14)."""

from __future__ import annotations

import re

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

# Parámetros por defecto de argon2-cffi (Argon2id). Las pruebas los reducen.
_hasher = PasswordHasher()


def use_fast_hasher_for_tests() -> None:
    """Reduce el costo de Argon2 para que las pruebas no tarden. No usar en producción."""
    global _hasher, DUMMY_HASH
    _hasher = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
    DUMMY_HASH = _hasher.hash("contraseña-ficticia-para-igualar-tiempos")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(stored_hash: str | None, password: str) -> bool:
    if not stored_hash:  # cuenta eliminada: no hay contraseña
        return False
    try:
        return _hasher.verify(stored_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


# Se verifica contra este hash cuando la cuenta no existe, para que el tiempo de
# respuesta no revele qué correos están registrados (RQ-09, RQ-45).
DUMMY_HASH = _hasher.hash("contraseña-ficticia-para-igualar-tiempos")


def password_problems(password: str) -> list[str]:
    """Incumplimientos de la política RN-14: mínimo 8 caracteres con minúscula,
    mayúscula, número y carácter especial. Lista vacía = cumple."""
    problems: list[str] = []
    if len(password) < 8:
        problems.append("debe tener al menos 8 caracteres")
    if not re.search(r"[a-z]", password):
        problems.append("debe incluir una minúscula")
    if not re.search(r"[A-Z]", password):
        problems.append("debe incluir una mayúscula")
    if not re.search(r"\d", password):
        problems.append("debe incluir un número")
    if not re.search(r"[^A-Za-z0-9]", password):
        problems.append("debe incluir un carácter especial")
    return problems


def normalize_email(email: str) -> str:
    """Minúsculas y sin espacios, para evitar cuentas duplicadas (RQ-57)."""
    return email.strip().lower()
