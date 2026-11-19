"""Acceso de administradores: contraseñas, sesión en el servidor y cookie."""

from datetime import timedelta

import pytest
import sqlalchemy as sa

from app.auth import passwords
from app.auth.service import INVALID_CREDENTIALS, AuthService
from app.auth.store import AdminStore
from app.core.exceptions import InvalidValidationError, ResourceConflictError, UnauthorizedError
from app.db import tables as t
from conftest import ADMIN_EMAIL, ADMIN_PASSWORD

# -- contraseñas ----------------------------------------------------------------------


def test_password_hash_is_argon2id_and_verifies():
    stored = passwords.hash_password("Clave-Segura-1")
    assert stored.startswith("$argon2id$")
    assert passwords.verify_password(stored, "Clave-Segura-1")
    assert not passwords.verify_password(stored, "otra")
    assert not passwords.verify_password("no-es-un-hash", "x")


def test_hashes_are_salted():
    assert passwords.hash_password("Clave-Segura-1") != passwords.hash_password("Clave-Segura-1")


@pytest.mark.parametrize(
    "password,expected",
    [
        ("Clave-Segura-1", []),
        ("corta1A!", []),
        ("Corta1!", ["al menos 8 caracteres"]),
        ("sinmayuscula1!", ["una mayúscula"]),
        ("SINMINUSCULA1!", ["una minúscula"]),
        ("SinNumero!!", ["un número"]),
        ("SinEspecial12", ["un carácter especial"]),
    ],
)
def test_password_policy_rn_14(password, expected):
    problems = passwords.password_problems(password)
    assert len(problems) == len(expected)
    for fragment in expected:
        assert any(fragment in p for p in problems)


def test_emails_are_normalized():
    assert passwords.normalize_email("  Ana@Ejemplo.ORG ") == "ana@ejemplo.org"


# -- servicio -----------------------------------------------------------------------------


def test_create_admin_stores_a_hash_and_normalized_email(auth_service, db_engine):
    auth_service.create_admin("Ana", "  ANA@Ejemplo.org ", ADMIN_PASSWORD)
    with db_engine.connect() as conn:
        row = conn.execute(sa.select(t.administrador)).one()
    assert row.correo == "ana@ejemplo.org"
    assert row.estado == "Active"
    assert ADMIN_PASSWORD not in row.hash_contrasena
    assert row.hash_contrasena.startswith("$argon2id$")


def test_create_admin_rejects_weak_passwords_and_duplicates(auth_service):
    with pytest.raises(InvalidValidationError) as weak:
        auth_service.create_admin("Ana", "ana@ejemplo.org", "debil")
    assert "política" in weak.value.message
    auth_service.create_admin("Ana", "ana@ejemplo.org", ADMIN_PASSWORD)
    with pytest.raises(ResourceConflictError):
        auth_service.create_admin(
            "Otra", "ANA@ejemplo.org", ADMIN_PASSWORD
        )  # mismo correo normalizado


def test_login_returns_a_token_and_authenticate_accepts_it(auth_service, admin):
    token, principal = auth_service.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    assert principal.id == admin.id
    assert len(token) >= 40
    assert auth_service.authenticate(token).email == ADMIN_EMAIL


def test_the_token_is_never_stored_only_its_hash(auth_service, admin, db_engine):
    token, _ = auth_service.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    with db_engine.connect() as conn:
        ids = [r[0] for r in conn.execute(sa.select(t.sesion.c.id))]
    assert token not in ids
    assert len(ids[0]) == 64  # SHA-256 en hexadecimal


def test_login_uses_the_same_error_for_every_failure(auth_service, admin, db_engine):
    messages = set()
    for email, password in [
        (ADMIN_EMAIL, "mal"),  # contraseña incorrecta
        ("nadie@ejemplo.org", ADMIN_PASSWORD),  # cuenta inexistente
    ]:
        with pytest.raises(UnauthorizedError) as error:
            auth_service.login(email, password)
        messages.add(error.value.message)
    # Cuentas en estado New y Deleted tampoco inician sesión (RF-07) y no se distinguen.
    store = AdminStore(db_engine)
    for state, email in (("New", "nueva@ejemplo.org"), ("Deleted", "borrada@ejemplo.org")):
        store.create_admin(
            "X", email, passwords.hash_password(ADMIN_PASSWORD), state, auth_service._now()
        )
        with pytest.raises(UnauthorizedError) as error:
            auth_service.login(email, ADMIN_PASSWORD)
        messages.add(error.value.message)
    assert messages == {INVALID_CREDENTIALS}


def test_a_missing_account_still_runs_a_password_verification(auth_service, monkeypatch):
    """Para igualar los tiempos de respuesta (RQ-09, RQ-45)."""
    calls = []
    original = passwords.verify_password
    monkeypatch.setattr(
        passwords, "verify_password", lambda h, p: calls.append(h) or original(h, p)
    )
    with pytest.raises(UnauthorizedError):
        auth_service.login("nadie@ejemplo.org", "Cualquiera-1")
    assert calls == [passwords.DUMMY_HASH]


def test_logout_invalidates_the_session_in_the_server(auth_service, admin):
    token, _ = auth_service.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    auth_service.logout(token)
    assert auth_service.authenticate(token) is None  # RQ-07


def test_the_session_expires_after_the_absolute_limit(db_engine, admin, clock):
    service = AuthService(
        AdminStore(db_engine),
        session_ttl=timedelta(hours=1),
        idle_timeout=timedelta(hours=5),
        now_fn=clock,
    )
    token, _ = service.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    clock.advance(minutes=59)
    assert service.authenticate(token) is not None
    clock.advance(minutes=2)
    assert service.authenticate(token) is None


def test_the_session_expires_after_inactivity_but_activity_extends_it(db_engine, admin, clock):
    service = AuthService(
        AdminStore(db_engine),
        session_ttl=timedelta(hours=12),
        idle_timeout=timedelta(minutes=30),
        now_fn=clock,
    )
    token, _ = service.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    for _ in range(3):
        clock.advance(minutes=20)  # con actividad cada 20 min no vence
        assert service.authenticate(token) is not None
    clock.advance(minutes=31)
    assert service.authenticate(token) is None


def test_an_unknown_or_empty_token_is_not_authenticated(auth_service):
    assert auth_service.authenticate(None) is None
    assert auth_service.authenticate("") is None
    assert auth_service.authenticate("token-inventado") is None


def test_revoking_all_sessions_closes_every_login(auth_service, admin, db_engine, clock):
    t1, _ = auth_service.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    t2, _ = auth_service.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    AdminStore(db_engine).revoke_all_sessions(admin.id, clock())
    assert auth_service.authenticate(t1) is None and auth_service.authenticate(t2) is None


def test_verify_password(auth_service, admin):
    assert auth_service.verify_password(admin.id, ADMIN_PASSWORD)
    assert not auth_service.verify_password(admin.id, "mal")


# -- API ----------------------------------------------------------------------------------------


def test_login_sets_a_httponly_samesite_cookie(api, admin):
    response = api.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    assert response.status_code == 200
    assert response.json() == {"name": "Ana Pérez", "email": ADMIN_EMAIL, "role": "admin"}
    cookie = response.headers["set-cookie"].lower()
    assert "idi_session=" in cookie
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert ADMIN_PASSWORD not in response.text


def test_the_cookie_is_secure_by_default(db_engine, admin, monkeypatch):
    from fastapi.testclient import TestClient

    from app.api import deps
    from app.config.settings import Settings, get_settings
    from app.main import app

    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)  # valores por defecto
    app.dependency_overrides[deps.get_engine] = lambda: db_engine
    try:
        response = TestClient(app).post(
            "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
    finally:
        app.dependency_overrides.clear()
    assert "secure" in response.headers["set-cookie"].lower()


def test_wrong_credentials_give_401_with_the_generic_message(api, admin):
    response = api.post("/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": "mal"})
    assert response.status_code == 401
    assert response.json()["detail"] == INVALID_CREDENTIALS
    assert "set-cookie" not in response.headers


def test_me_requires_a_session_and_logout_ends_it(admin_api):
    assert admin_api.get("/api/v1/auth/me").json()["email"] == ADMIN_EMAIL
    assert admin_api.post("/api/v1/auth/logout").status_code == 204
    assert admin_api.get("/api/v1/auth/me").status_code == 401


def test_a_stolen_cookie_stops_working_after_logout(admin_api):
    cookie = admin_api.cookies.get("idi_session")
    admin_api.post("/api/v1/auth/logout")
    admin_api.cookies.set("idi_session", cookie)  # alguien reutiliza la cookie vieja
    assert admin_api.get("/api/v1/auth/me").status_code == 401


def test_without_a_configured_database_the_admin_api_answers_503(client):
    response = client.post("/api/v1/auth/login", json={"email": "a@b.co", "password": "x"})
    assert response.status_code == 503


# -- B-11: limpieza de sesiones y menos escrituras ------------------------------------------------------


def _sessions(db_engine) -> int:
    with db_engine.connect() as conn:
        return conn.execute(sa.select(sa.func.count()).select_from(t.sesion)).scalar_one()


def test_login_purges_expired_revoked_and_idle_sessions_but_keeps_live_ones(
    db_engine, admin, clock
):
    service = AuthService(
        AdminStore(db_engine),
        session_ttl=timedelta(hours=12),
        idle_timeout=timedelta(minutes=30),
        now_fn=clock,
    )
    revoked, _ = service.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    service.logout(revoked)
    service.login(ADMIN_EMAIL, ADMIN_PASSWORD)  # quedará inactiva
    clock.advance(minutes=31)
    live, _ = service.login(ADMIN_EMAIL, ADMIN_PASSWORD)  # este inicio limpia las otras dos
    assert _sessions(db_engine) == 1
    assert service.authenticate(live) is not None


def test_activity_is_written_at_most_once_a_minute(db_engine, admin, clock):
    store = AdminStore(db_engine)
    touches = []
    real = store.touch_session
    store.touch_session = lambda *a, **k: (touches.append(a), real(*a, **k))[1]
    service = AuthService(store, now_fn=clock)
    token, _ = service.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    for _ in range(5):
        clock.advance(seconds=10)
        assert service.authenticate(token) is not None
    assert touches == []  # menos de un minuto desde el inicio: sin escrituras
    clock.advance(seconds=30)
    service.authenticate(token)
    assert len(touches) == 1
