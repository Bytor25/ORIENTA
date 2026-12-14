"""E-03: listar, editar y eliminar a otros administradores (V-33, V-34, V-35)."""

import uuid

import pytest

from app.auth.accounts import AccountService, RecoveryPolicy
from app.auth.attempts import LoginAttempts, LoginLimits
from app.auth.mail import LogEmailSender
from app.auth.service import AdminPrincipal, AuthService
from app.auth.store import AdminStore
from app.core.exceptions import (
    InvalidValidationError,
    ResourceConflictError,
    ResourceNotFoundError,
    TooManyAttemptsError,
    UnauthorizedError,
)
from conftest import ADMIN_EMAIL, ADMIN_PASSWORD

PASSWORD = "Nueva-Clave-2026!"
URL = "/api/v1/admin/administrators"


@pytest.fixture
def accounts(db_engine, clock, admin) -> AccountService:
    store = AdminStore(db_engine)
    attempts = LoginAttempts(db_engine, LoginLimits(), now_fn=clock)
    auth = AuthService(store, now_fn=clock, attempts=attempts)
    return AccountService(
        store,
        auth,
        LogEmailSender(),
        "https://x.example",
        RecoveryPolicy(),
        now_fn=clock,
        attempts=attempts,
    )


@pytest.fixture
def other(accounts, admin) -> AdminPrincipal:
    record = accounts._auth.create_admin("Luis Gómez", "luis@ejemplo.org", PASSWORD)
    return AdminPrincipal(record.id, record.name, record.email)


def test_the_list_shows_everyone_but_deleted_accounts(accounts, admin, other):
    assert [a.email for a in accounts.list_admins()] == [ADMIN_EMAIL, "luis@ejemplo.org"]
    accounts.delete_other(admin, other.id, ADMIN_PASSWORD)
    assert [a.email for a in accounts.list_admins()] == [ADMIN_EMAIL]


def test_editing_changes_name_and_email(accounts, admin, other):
    updated, sent = accounts.update_other(admin, other.id, "  Luis  Pérez ", "Nuevo@Ejemplo.org ")
    assert sent is None  # la cuenta ya está activa: no hay enlace que enviar
    assert updated.name == "Luis Pérez" and updated.email == "nuevo@ejemplo.org"


def test_changing_the_email_closes_their_sessions_but_the_name_does_not(accounts, admin, other):
    auth = accounts._auth
    token, _ = auth.login("luis@ejemplo.org", PASSWORD)
    accounts.update_other(admin, other.id, "Luis P.", "luis@ejemplo.org")
    assert auth.authenticate(token) is not None
    accounts.update_other(admin, other.id, "Luis P.", "otro@ejemplo.org")
    assert auth.authenticate(token) is None


def test_editing_rejects_a_taken_email_an_empty_name_and_a_bad_email(accounts, admin, other):
    with pytest.raises(ResourceConflictError):
        accounts.update_other(admin, other.id, "Luis", ADMIN_EMAIL)
    with pytest.raises(InvalidValidationError):
        accounts.update_other(admin, other.id, "   ", "luis@ejemplo.org")
    with pytest.raises(InvalidValidationError):
        accounts.update_other(admin, other.id, "Luis", "sin-arroba")


def test_one_cannot_manage_themselves_here_nor_unknown_or_deleted_accounts(accounts, admin, other):
    with pytest.raises(InvalidValidationError):
        accounts.update_other(admin, admin.id, "Yo", ADMIN_EMAIL)
    with pytest.raises(InvalidValidationError):
        accounts.delete_other(admin, admin.id, ADMIN_PASSWORD)
    with pytest.raises(ResourceNotFoundError):
        accounts.update_other(admin, uuid.uuid4(), "X", "x@ejemplo.org")
    accounts.delete_other(admin, other.id, ADMIN_PASSWORD)
    with pytest.raises(ResourceNotFoundError):
        accounts.delete_other(admin, other.id, ADMIN_PASSWORD)


def test_deleting_anonymizes_closes_sessions_and_records_who_did_it(
    accounts, admin, other, db_engine
):
    import sqlalchemy as sa

    from app.db import tables as t

    auth = accounts._auth
    token, _ = auth.login("luis@ejemplo.org", PASSWORD)
    accounts.delete_other(admin, other.id, ADMIN_PASSWORD)
    with db_engine.connect() as conn:
        row = conn.execute(sa.select(t.administrador).where(t.administrador.c.id == other.id)).one()
    assert row.estado == "Deleted" and row.nombre == "Usuario no disponible"
    assert row.hash_contrasena is None and row.eliminado_por == admin.id
    assert auth.authenticate(token) is None
    with pytest.raises(UnauthorizedError):
        auth.login("luis@ejemplo.org", PASSWORD)


def test_deleting_needs_the_actors_password_and_is_rate_limited(accounts, admin, other):
    for _ in range(5):
        with pytest.raises(InvalidValidationError):
            accounts.delete_other(admin, other.id, "equivocada")
    with pytest.raises(TooManyAttemptsError):
        accounts.delete_other(admin, other.id, ADMIN_PASSWORD)


# -- HTTP -------------------------------------------------------------------------------------------


def test_the_endpoints_need_an_administrator_session(api):
    assert api.get(URL).status_code == 401
    assert api.patch(f"{URL}/{uuid.uuid4()}", json={}).status_code in (401, 403)


def test_http_flow_list_edit_delete(admin_api, admin):
    created = admin_api.post(URL, json={"name": "Luis Gómez", "email": "luis@ejemplo.org"})
    assert created.status_code == 201
    listing = admin_api.get(URL).json()
    assert [a["is_me"] for a in listing] == [True, False]
    luis = listing[1]
    edited = admin_api.patch(
        f"{URL}/{luis['id']}", json={"name": "Luis P.", "email": luis["email"]}
    )
    assert edited.status_code == 200 and edited.json()["name"] == "Luis P."
    wrong = admin_api.post(f"{URL}/{luis['id']}/delete", json={"password": "mala"})
    assert wrong.status_code == 400
    gone = admin_api.post(f"{URL}/{luis['id']}/delete", json={"password": ADMIN_PASSWORD})
    assert gone.status_code == 204
    assert len(admin_api.get(URL).json()) == 1
