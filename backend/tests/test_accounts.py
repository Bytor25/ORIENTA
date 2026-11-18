"""F3.4 y F3.5: contraseña, perfil, eliminación de cuenta, registro de administradores y recuperación."""

import re

import pytest
import sqlalchemy as sa

from app.api import deps
from app.auth.accounts import AccountService, RecoveryPolicy
from app.auth.mail import LogEmailSender
from app.auth.service import AdminPrincipal, AuthService
from app.auth.store import AdminStore
from app.core.exceptions import InvalidValidationError, ResourceConflictError, UnauthorizedError
from app.db import tables as t
from app.main import app
from conftest import ADMIN_EMAIL, ADMIN_PASSWORD

NEW_PASSWORD = "Nueva-Clave-2026!"


@pytest.fixture
def mailer() -> LogEmailSender:
    return LogEmailSender()


@pytest.fixture
def accounts(db_engine, clock, admin, mailer) -> AccountService:
    store = AdminStore(db_engine)
    auth = AuthService(store, now_fn=clock)
    return AccountService(
        store, auth, mailer, "https://plataforma.example", RecoveryPolicy(), now_fn=clock
    )


@pytest.fixture
def auth(db_engine, clock) -> AuthService:
    return AuthService(AdminStore(db_engine), now_fn=clock)


def token_from(mailer) -> str:
    return re.search(r"token=([\w-]+)", mailer.sent[-1][2]).group(1)


# -- cambiar contraseña (HU-3.4.5) ------------------------------------------------------------------


def test_wrong_current_password_is_rejected(accounts, admin):
    with pytest.raises(InvalidValidationError) as e:
        accounts.change_password(admin, "otra", NEW_PASSWORD)
    assert "current_password" in e.value.details["fields"]


def test_new_password_equal_to_current_is_rejected(accounts, admin):
    with pytest.raises(InvalidValidationError) as e:
        accounts.change_password(admin, ADMIN_PASSWORD, ADMIN_PASSWORD)
    assert "igual" in e.value.message


def test_new_password_must_meet_the_policy(accounts, admin):
    with pytest.raises(InvalidValidationError) as e:
        accounts.change_password(admin, ADMIN_PASSWORD, "corta")
    assert "new_password" in e.value.details["fields"]


def test_valid_change_works_and_closes_other_sessions(accounts, admin, auth):
    token, _ = auth.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    assert auth.authenticate(token)
    accounts.change_password(admin, ADMIN_PASSWORD, NEW_PASSWORD)
    assert auth.authenticate(token) is None  # la sesión abierta con la clave vieja ya no sirve
    with pytest.raises(UnauthorizedError):
        auth.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    assert auth.login(ADMIN_EMAIL, NEW_PASSWORD)[0]


# -- perfil (HU-3.5.2) ----------------------------------------------------------------------------------


def test_name_can_be_edited_but_not_left_empty(accounts, admin, auth):
    updated = accounts.update_name(admin, "  Ana   María  Pérez ")
    assert updated.name == "Ana María Pérez" and updated.email == ADMIN_EMAIL
    assert auth.login(ADMIN_EMAIL, ADMIN_PASSWORD)[1].name == "Ana María Pérez"
    with pytest.raises(InvalidValidationError):
        accounts.update_name(admin, "   ")


# -- registrar administrador (HU-3.5.1) -----------------------------------------------------------------


def test_registered_admin_is_active_and_can_log_in(accounts, admin, auth):
    created = accounts.register_admin(admin, "Luis Gómez", "Luis@Ejemplo.org", NEW_PASSWORD)
    assert created.email == "luis@ejemplo.org"
    assert auth.login("luis@ejemplo.org", NEW_PASSWORD)[1].name == "Luis Gómez"


def test_registering_a_duplicate_email_fails(accounts, admin):
    with pytest.raises(ResourceConflictError) as e:
        accounts.register_admin(admin, "Otra", ADMIN_EMAIL.upper(), NEW_PASSWORD)
    assert "email" in e.value.details["fields"]


def test_registering_with_a_weak_password_fails(accounts, admin):
    with pytest.raises(InvalidValidationError) as e:
        accounts.register_admin(admin, "Luis", "luis@ejemplo.org", "débil")
    assert "password" in e.value.details["fields"]


# -- eliminar cuenta (HU-3.5.3) -----------------------------------------------------------------------------


def two_admins(accounts, admin):
    other = accounts.register_admin(admin, "Luis Gómez", "luis@ejemplo.org", NEW_PASSWORD)
    return other


def test_deleting_with_wrong_password_does_nothing(accounts, admin, auth):
    two_admins(accounts, admin)
    with pytest.raises(InvalidValidationError):
        accounts.delete_account(admin, "mal")
    assert auth.login(ADMIN_EMAIL, ADMIN_PASSWORD)[0]


def test_deleting_anonymizes_the_account_and_keeps_the_id(accounts, admin, auth, db_engine):
    two_admins(accounts, admin)
    token, _ = auth.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    accounts.delete_account(admin, ADMIN_PASSWORD)
    with db_engine.connect() as conn:
        row = conn.execute(sa.select(t.administrador).where(t.administrador.c.id == admin.id)).one()
    assert row.estado == "Deleted" and row.nombre == "Usuario no disponible"
    assert row.hash_contrasena is None and row.hash_contrasena_anterior is None
    assert (
        row.correo != ADMIN_EMAIL
        and row.correo.endswith("@invalid.local")
        and row.eliminado_por == admin.id
    )
    assert auth.authenticate(token) is None  # sesión cerrada
    with pytest.raises(UnauthorizedError):
        auth.login(ADMIN_EMAIL, ADMIN_PASSWORD)


def test_a_deleted_account_cannot_be_recovered_or_reactivated(accounts, admin, mailer):
    two_admins(accounts, admin)
    accounts.delete_account(admin, ADMIN_PASSWORD)
    accounts.request_recovery(ADMIN_EMAIL)
    assert mailer.sent == []


def test_the_last_active_admin_cannot_delete_themselves(accounts, admin):
    with pytest.raises(ResourceConflictError) as e:
        accounts.delete_account(admin, ADMIN_PASSWORD)
    assert "último administrador" in e.value.message


def test_the_email_of_a_deleted_account_can_be_registered_again(accounts, admin):
    other = two_admins(accounts, admin)
    accounts.delete_account(AdminPrincipal(other.id, other.name, other.email), NEW_PASSWORD)
    again = accounts.register_admin(admin, "Luis de nuevo", "luis@ejemplo.org", NEW_PASSWORD)
    assert again.id != other.id


# -- recuperación (HU-3.4.3 y HU-3.4.4) -----------------------------------------------------------------------


def test_active_account_receives_a_link(accounts, mailer):
    accounts.request_recovery(ADMIN_EMAIL)
    [(to, subject, body)] = mailer.sent
    assert to == ADMIN_EMAIL and "https://plataforma.example/reset?token=" in body
    assert NEW_PASSWORD not in body and ADMIN_PASSWORD not in body


def test_unknown_email_gets_no_mail_and_no_error(accounts, mailer):
    accounts.request_recovery("nadie@ejemplo.org")
    assert mailer.sent == []


def test_the_link_resets_the_password_once(accounts, mailer, auth):
    accounts.request_recovery(ADMIN_EMAIL)
    token = token_from(mailer)
    assert accounts.check_recovery_token(token)
    accounts.reset_password(token, NEW_PASSWORD)
    assert auth.login(ADMIN_EMAIL, NEW_PASSWORD)[0]
    with pytest.raises(UnauthorizedError):
        auth.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    with pytest.raises(InvalidValidationError):  # un enlace ya usado no sirve
        accounts.reset_password(token, "Otra-Clave-2026!")
    assert not accounts.check_recovery_token(token)


def test_the_link_expires(accounts, mailer, clock):
    accounts.request_recovery(ADMIN_EMAIL)
    token = token_from(mailer)
    clock.advance(minutes=31)
    assert not accounts.check_recovery_token(token)
    with pytest.raises(InvalidValidationError):
        accounts.reset_password(token, NEW_PASSWORD)


def test_a_newer_link_invalidates_the_older_one(accounts, mailer, clock):
    accounts.request_recovery(ADMIN_EMAIL)
    first = token_from(mailer)
    clock.advance(minutes=2)
    accounts.request_recovery(ADMIN_EMAIL)
    second = token_from(mailer)
    assert first != second
    assert not accounts.check_recovery_token(first)
    accounts.reset_password(second, NEW_PASSWORD)


def test_resending_needs_a_wait_between_requests(accounts, mailer, clock):
    accounts.request_recovery(ADMIN_EMAIL)
    accounts.request_recovery(ADMIN_EMAIL)  # demasiado pronto
    assert len(mailer.sent) == 1
    clock.advance(seconds=61)
    accounts.request_recovery(ADMIN_EMAIL)
    assert len(mailer.sent) == 2


def test_there_is_a_maximum_of_requests_per_hour(accounts, mailer, clock):
    for _ in range(8):
        accounts.request_recovery(ADMIN_EMAIL)
        clock.advance(minutes=2)
    assert len(mailer.sent) == 5
    clock.advance(hours=1)
    accounts.request_recovery(ADMIN_EMAIL)
    assert len(mailer.sent) == 6


def test_reset_rejects_a_weak_or_unchanged_password(accounts, mailer):
    accounts.request_recovery(ADMIN_EMAIL)
    token = token_from(mailer)
    with pytest.raises(InvalidValidationError):
        accounts.reset_password(token, "débil")
    with pytest.raises(InvalidValidationError) as e:
        accounts.reset_password(token, ADMIN_PASSWORD)  # igual a la anterior
    assert "igual" in e.value.message
    accounts.reset_password(token, NEW_PASSWORD)  # los intentos fallidos no gastaron el enlace


def test_reset_closes_every_open_session(accounts, mailer, auth):
    session, _ = auth.login(ADMIN_EMAIL, ADMIN_PASSWORD)
    accounts.request_recovery(ADMIN_EMAIL)
    accounts.reset_password(token_from(mailer), NEW_PASSWORD)
    assert auth.authenticate(session) is None


def test_tokens_are_stored_hashed(accounts, mailer, db_engine):
    accounts.request_recovery(ADMIN_EMAIL)
    token = token_from(mailer)
    with db_engine.connect() as conn:
        stored = conn.execute(sa.select(t.token_recuperacion.c.token_hash)).scalar_one()
    assert stored != token and len(stored) == 64


def test_garbage_tokens_are_invalid(accounts):
    assert not accounts.check_recovery_token("")
    assert not accounts.check_recovery_token("x" * 40)
    with pytest.raises(InvalidValidationError):
        accounts.reset_password("x" * 40, NEW_PASSWORD)


# -- HTTP -----------------------------------------------------------------------------------------------------------


@pytest.fixture
def http_mailer(api, mailer):
    app.dependency_overrides[deps.get_mailer] = lambda: mailer
    return mailer


def test_http_forgot_password_answers_the_same_for_any_email(api, admin, http_mailer):
    known = api.post("/api/v1/auth/forgot-password", json={"email": ADMIN_EMAIL})
    unknown = api.post("/api/v1/auth/forgot-password", json={"email": "nadie@ejemplo.org"})
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    assert len(http_mailer.sent) == 1


def test_http_full_recovery_flow(api, admin, http_mailer):
    api.post("/api/v1/auth/forgot-password", json={"email": ADMIN_EMAIL})
    token = token_from(http_mailer)
    assert api.get("/api/v1/auth/reset-password/check", params={"token": token}).json() == {
        "valid": True
    }
    assert (
        api.post(
            "/api/v1/auth/reset-password", json={"token": token, "new_password": NEW_PASSWORD}
        ).status_code
        == 204
    )
    assert api.get("/api/v1/auth/reset-password/check", params={"token": token}).json() == {
        "valid": False
    }
    assert (
        api.post(
            "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": NEW_PASSWORD}
        ).status_code
        == 200
    )
    bad = api.post(
        "/api/v1/auth/reset-password", json={"token": token, "new_password": "Otra-Clave-2026!"}
    )
    assert bad.status_code == 400


def test_http_change_password_needs_a_session(api):
    response = api.post(
        "/api/v1/auth/change-password",
        json={"current_password": "a", "new_password": "b"},
        headers={"X-Requested-With": "x"},
    )
    assert response.status_code == 401


def test_http_change_password(admin_api):
    bad = admin_api.post(
        "/api/v1/auth/change-password",
        json={"current_password": "mal", "new_password": NEW_PASSWORD},
    )
    assert bad.status_code == 400 and "current_password" in bad.json()["errors"]["fields"]
    ok = admin_api.post(
        "/api/v1/auth/change-password",
        json={"current_password": ADMIN_PASSWORD, "new_password": NEW_PASSWORD},
    )
    assert ok.status_code == 204
    assert admin_api.get("/api/v1/auth/me").status_code == 401  # su propia sesión también se cerró


def test_http_profile_and_role(admin_api):
    assert admin_api.get("/api/v1/auth/me").json()["role"] == "admin"
    renamed = admin_api.patch("/api/v1/admin/profile", json={"name": "Ana María"})
    assert renamed.status_code == 200 and renamed.json()["name"] == "Ana María"
    assert admin_api.patch("/api/v1/admin/profile", json={"name": " "}).status_code == 400


def test_http_register_admin_requires_a_session(api):
    body = {"name": "Luis", "email": "luis@ejemplo.org", "password": NEW_PASSWORD}
    assert (
        api.post(
            "/api/v1/admin/administrators", json=body, headers={"X-Requested-With": "x"}
        ).status_code
        == 401
    )


def test_http_register_admin_and_login_as_them(admin_api, api):
    body = {"name": "Luis Gómez", "email": "luis@ejemplo.org", "password": NEW_PASSWORD}
    assert admin_api.post("/api/v1/admin/administrators", json=body).status_code == 201
    assert admin_api.post("/api/v1/admin/administrators", json=body).status_code == 409
    weak = admin_api.post(
        "/api/v1/admin/administrators", json={**body, "email": "otro@ejemplo.org", "password": "x"}
    )
    assert weak.status_code == 400 and "password" in weak.json()["errors"]["fields"]


def test_http_delete_account_closes_the_session(admin_api):
    admin_api.post(
        "/api/v1/admin/administrators",
        json={"name": "Luis", "email": "luis@ejemplo.org", "password": NEW_PASSWORD},
    )
    assert (
        admin_api.post("/api/v1/admin/profile/delete", json={"password": "mal"}).status_code == 400
    )
    assert (
        admin_api.post(
            "/api/v1/admin/profile/delete", json={"password": ADMIN_PASSWORD}
        ).status_code
        == 204
    )
    assert admin_api.get("/api/v1/auth/me").status_code == 401
    assert (
        admin_api.post(
            "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        ).status_code
        == 401
    )


def test_http_last_admin_cannot_delete_their_account(admin_api):
    response = admin_api.post("/api/v1/admin/profile/delete", json={"password": ADMIN_PASSWORD})
    assert response.status_code == 409
