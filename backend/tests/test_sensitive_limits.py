"""B-05 y B-06: límite de intentos al cambiar la contraseña, eliminar la cuenta y pedir recuperación."""

import pytest

from app.auth.accounts import AccountService, RecoveryPolicy
from app.auth.attempts import LoginAttempts, LoginLimits
from app.auth.mail import LogEmailSender
from app.auth.service import AuthService
from app.auth.store import AdminStore
from app.core.exceptions import InvalidValidationError, TooManyAttemptsError
from conftest import ADMIN_EMAIL, ADMIN_PASSWORD

NEW_PASSWORD = "Nueva-Clave-2026!"
IP = "203.0.113.9"


@pytest.fixture
def mailer() -> LogEmailSender:
    return LogEmailSender()


@pytest.fixture
def accounts(db_engine, clock, admin, mailer) -> AccountService:
    store = AdminStore(db_engine)
    attempts = LoginAttempts(db_engine, LoginLimits(max_recovery_per_ip=3), now_fn=clock)
    auth = AuthService(store, now_fn=clock, attempts=attempts)
    return AccountService(
        store,
        auth,
        mailer,
        "https://plataforma.example",
        RecoveryPolicy(min_resend_wait=RecoveryPolicy().min_resend_wait * 0, max_per_hour=100),
        now_fn=clock,
        attempts=attempts,
    )


def wrong_change(accounts, admin, times=1):
    for _ in range(times):
        with pytest.raises(InvalidValidationError):
            accounts.change_password(admin, "equivocada", NEW_PASSWORD)


def test_a_few_wrong_passwords_do_not_block(accounts, admin):
    wrong_change(accounts, admin, times=4)
    accounts.change_password(admin, ADMIN_PASSWORD, NEW_PASSWORD)  # la correcta aún sirve


def test_the_fifth_wrong_password_blocks_even_the_right_one(accounts, admin):
    wrong_change(accounts, admin, times=5)
    with pytest.raises(TooManyAttemptsError) as blocked:
        accounts.change_password(admin, ADMIN_PASSWORD, NEW_PASSWORD)
    assert blocked.value.status_code == 429 and blocked.value.retry_after_seconds > 0


def test_the_block_ends_after_its_time(accounts, admin, clock):
    wrong_change(accounts, admin, times=5)
    clock.advance(minutes=1, seconds=1)
    accounts.change_password(admin, ADMIN_PASSWORD, NEW_PASSWORD)


def test_a_correct_password_clears_the_count(accounts, admin):
    wrong_change(accounts, admin, times=4)
    accounts.change_password(admin, ADMIN_PASSWORD, NEW_PASSWORD)
    wrong_change(accounts, admin, times=4)  # empieza de cero: sigue sin bloquear


def test_changing_and_deleting_share_the_same_count(accounts, admin):
    wrong_change(accounts, admin, times=3)
    for _ in range(2):
        with pytest.raises(InvalidValidationError):
            accounts.delete_account(admin, "equivocada")
    with pytest.raises(TooManyAttemptsError):
        accounts.delete_account(admin, ADMIN_PASSWORD)


def test_recovery_per_ip_stops_silently_after_the_limit(accounts, mailer):
    for _ in range(3):
        accounts.request_recovery(ADMIN_EMAIL, IP)
    assert len(mailer.sent) == 3
    accounts.request_recovery(ADMIN_EMAIL, IP)  # sin error y sin pista
    assert len(mailer.sent) == 3


def test_recovery_limit_counts_unknown_emails_too_and_is_per_ip(accounts, mailer):
    for i in range(3):
        accounts.request_recovery(f"nadie{i}@example.org", IP)  # no existen: igual cuentan
    accounts.request_recovery(ADMIN_EMAIL, IP)
    assert mailer.sent == []
    accounts.request_recovery(ADMIN_EMAIL, "198.51.100.4")  # otra IP no se ve afectada
    assert len(mailer.sent) == 1


def test_recovery_limit_expires_with_the_window(accounts, mailer, clock):
    for _ in range(3):
        accounts.request_recovery(ADMIN_EMAIL, IP)
    clock.advance(minutes=16)
    accounts.request_recovery(ADMIN_EMAIL, IP)
    assert len(mailer.sent) == 4
