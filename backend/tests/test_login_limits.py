"""RQ-05: límite de intentos de inicio de sesión por cuenta y por IP, con bloqueo progresivo."""

from datetime import timedelta

import pytest
import sqlalchemy as sa

from app.auth.attempts import LoginAttempts, LoginLimits
from app.auth.service import AuthService
from app.auth.store import AdminStore
from app.core.exceptions import TooManyAttemptsError, UnauthorizedError
from app.db import tables as t
from conftest import ADMIN_EMAIL, ADMIN_PASSWORD

IP = "203.0.113.7"


@pytest.fixture
def limited(db_engine, clock, admin) -> AuthService:
    attempts = LoginAttempts(db_engine, LoginLimits(), now_fn=clock)
    return AuthService(AdminStore(db_engine), now_fn=clock, attempts=attempts)


def fail(service, email=ADMIN_EMAIL, ip=IP, times=1):
    for _ in range(times):
        with pytest.raises(UnauthorizedError):
            service.login(email, "contraseña-equivocada", ip)


# -- por cuenta ---------------------------------------------------------------------------------


def test_a_few_failures_do_not_block_and_a_good_login_still_works(limited):
    fail(limited, times=4)
    token, principal = limited.login(ADMIN_EMAIL, ADMIN_PASSWORD, IP)
    assert token and principal.email == ADMIN_EMAIL


def test_the_fifth_failure_blocks_even_the_right_password(limited):
    fail(limited, times=5)
    with pytest.raises(TooManyAttemptsError) as blocked:
        limited.login(ADMIN_EMAIL, ADMIN_PASSWORD, IP)  # acertar no salta el bloqueo
    assert blocked.value.status_code == 429 and 0 < blocked.value.retry_after_seconds <= 61


def test_the_block_ends_after_its_time(limited, clock):
    fail(limited, times=5)
    clock.advance(minutes=1, seconds=1)
    assert limited.login(ADMIN_EMAIL, ADMIN_PASSWORD, IP)[0]


def test_the_block_grows_with_each_extra_failure(limited, clock):
    fail(limited, times=5)  # primer bloqueo: 1 minuto
    clock.advance(minutes=1, seconds=1)
    fail(limited)  # sexto fallo: 2 minutos
    clock.advance(minutes=1)
    with pytest.raises(TooManyAttemptsError):
        limited.login(ADMIN_EMAIL, ADMIN_PASSWORD, IP)
    clock.advance(minutes=1, seconds=1)
    assert limited.login(ADMIN_EMAIL, ADMIN_PASSWORD, IP)[0]


def test_the_block_never_exceeds_the_maximum(db_engine, clock, admin):
    """Con muchos fallos acumulados, 2**extra sería enorme: el bloqueo se acota al máximo."""
    limits = LoginLimits(
        max_failures_account=2,
        max_failures_ip=1000,
        window=timedelta(days=1),
        max_lock=timedelta(minutes=10),
    )
    service = AuthService(
        AdminStore(db_engine), now_fn=clock, attempts=LoginAttempts(db_engine, limits, now_fn=clock)
    )
    for _ in range(12):  # cada intento llega después de que termina el bloqueo anterior
        clock.advance(minutes=11)
        fail(service)
    with pytest.raises(TooManyAttemptsError) as e:
        service.login(ADMIN_EMAIL, "x", IP)
    assert 0 < e.value.retry_after_seconds <= 10 * 60 + 1


def test_blocked_attempts_do_not_extend_the_block(limited, clock, db_engine):
    fail(limited, times=5)
    for _ in range(10):
        with pytest.raises(TooManyAttemptsError):
            limited.login(ADMIN_EMAIL, "otra", IP)
    with db_engine.connect() as conn:
        assert (
            conn.execute(
                sa.select(sa.func.count()).where(t.intento_login.c.tipo == "cuenta")
            ).scalar_one()
            == 5
        )
    clock.advance(minutes=1, seconds=1)
    assert limited.login(ADMIN_EMAIL, ADMIN_PASSWORD, IP)[0]


def test_old_failures_leave_the_window(limited, clock):
    fail(limited, times=4)
    clock.advance(minutes=16)
    fail(limited, times=4)  # los primeros cuatro ya no cuentan
    assert limited.login(ADMIN_EMAIL, ADMIN_PASSWORD, IP)[0]


def test_a_good_login_clears_the_account_failures(limited):
    fail(limited, times=4)
    limited.login(ADMIN_EMAIL, ADMIN_PASSWORD, IP)
    fail(limited, times=4)  # empieza de cero: no se bloquea
    assert limited.login(ADMIN_EMAIL, ADMIN_PASSWORD, IP)[0]


def test_accounts_are_limited_independently(limited, auth_service):
    auth_service.create_admin("Otra Persona", "otra@ejemplo.org", ADMIN_PASSWORD)
    fail(limited, times=5)
    with pytest.raises(TooManyAttemptsError):
        limited.login(ADMIN_EMAIL, ADMIN_PASSWORD, IP)
    assert limited.login("otra@ejemplo.org", ADMIN_PASSWORD, IP)[0]


def test_the_email_is_normalized_so_case_does_not_dodge_the_limit(limited):
    for variant in (
        "ADMIN@EJEMPLO.ORG",
        "Admin@Ejemplo.org",
        " admin@ejemplo.org ",
        ADMIN_EMAIL,
        "ADMIN@ejemplo.org",
    ):
        with pytest.raises(UnauthorizedError):
            limited.login(variant, "mal", IP)
    with pytest.raises(TooManyAttemptsError):
        limited.login(ADMIN_EMAIL, ADMIN_PASSWORD, IP)


# -- no revela qué cuentas existen ----------------------------------------------------------------------


def test_unknown_accounts_are_blocked_exactly_like_real_ones(limited):
    ghost = "nadie@ejemplo.org"
    fail(limited, email=ghost, times=5)
    with pytest.raises(TooManyAttemptsError) as ghost_block:
        limited.login(ghost, "x", IP)
    fail(limited, times=5)
    with pytest.raises(TooManyAttemptsError) as real_block:
        limited.login(ADMIN_EMAIL, "x", IP)
    assert ghost_block.value.message == real_block.value.message
    assert ghost not in ghost_block.value.message


# -- por IP ---------------------------------------------------------------------------------------------


def test_one_ip_trying_many_accounts_gets_blocked(limited, auth_service):
    for i in range(20):
        fail(limited, email=f"victima{i}@ejemplo.org", ip="198.51.100.9")
    with pytest.raises(TooManyAttemptsError):
        limited.login(ADMIN_EMAIL, ADMIN_PASSWORD, "198.51.100.9")  # otra cuenta, misma IP
    assert limited.login(ADMIN_EMAIL, ADMIN_PASSWORD, "198.51.100.10")[0]  # otra IP, no


# -- privacidad y registro ---------------------------------------------------------------------------------


def test_attempts_are_stored_hashed_not_in_clear(limited, db_engine):
    fail(limited, times=2)
    with db_engine.connect() as conn:
        rows = conn.execute(sa.select(t.intento_login)).all()
    assert rows and all(len(r.clave) == 64 for r in rows)
    text = " ".join(str(tuple(r)) for r in rows)
    assert ADMIN_EMAIL not in text and IP not in text
    assert {r.tipo for r in rows} == {"cuenta", "ip"}


def test_failures_are_logged_without_the_email(limited, caplog):
    with caplog.at_level("WARNING", logger="auth.attempts"):
        fail(limited)
    assert "fallido" in caplog.text and ADMIN_EMAIL not in caplog.text and IP not in caplog.text


# -- HTTP ---------------------------------------------------------------------------------------------------


def test_http_blocks_with_429_and_retry_after(api, admin):
    body = {"email": ADMIN_EMAIL, "password": "mal"}
    for _ in range(5):
        assert api.post("/api/v1/auth/login", json=body).status_code == 401
    blocked = api.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0
    assert "Demasiados intentos" in blocked.json()["detail"]
    assert "idi_session" not in blocked.cookies


def test_http_failures_before_the_limit_keep_the_uniform_message(api, admin):
    unknown = api.post("/api/v1/auth/login", json={"email": "nadie@ejemplo.org", "password": "mal"})
    wrong = api.post("/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": "mal"})
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json()
