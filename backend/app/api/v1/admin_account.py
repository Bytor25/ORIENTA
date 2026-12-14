"""Perfil y administradores (V-11, V-12, V-13, V-19). Solo con sesión de administrador."""

import uuid

from fastapi import APIRouter, Response, status

from app.api.deps import AccountDep, AdminDep, SettingsDep
from app.schemas.admin import (
    AdminListItemOut,
    AdminOut,
    DeleteAccountIn,
    ProfileIn,
    RegisterAdminIn,
    RegisteredAdminOut,
    ResendActivationOut,
    UpdateAdminIn,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.patch("/profile", response_model=AdminOut)
def update_profile(body: ProfileIn, admin: AdminDep, accounts: AccountDep) -> AdminOut:
    """Cambia el nombre (V-12). El correo no es editable."""
    updated = accounts.update_name(admin, body.name)
    return AdminOut(name=updated.name, email=updated.email)


@router.post("/profile/delete", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    body: DeleteAccountIn,
    response: Response,
    admin: AdminDep,
    accounts: AccountDep,
    settings: SettingsDep,
) -> None:
    """Elimina mi cuenta verificando la contraseña (V-19): se anonimiza, se cierra la sesión y no se reactiva."""
    accounts.delete_account(admin, body.password)
    response.delete_cookie(settings.session_cookie_name, path="/")


@router.post(
    "/administrators", response_model=RegisteredAdminOut, status_code=status.HTTP_201_CREATED
)
def register_admin(
    body: RegisterAdminIn, admin: AdminDep, accounts: AccountDep
) -> RegisteredAdminOut:
    """Registra a otro administrador (V-13) y le envía el enlace de activación. No hay registro público."""
    created = accounts.register_admin(admin, body.name, body.email)
    return RegisteredAdminOut(name=created.name, email=created.email, email_sent=created.email_sent)


@router.post("/administrators/{admin_id}/resend-activation", response_model=ResendActivationOut)
def resend_activation(
    admin_id: uuid.UUID, admin: AdminDep, accounts: AccountDep
) -> ResendActivationOut:
    """Reenvía el enlace de activación de una cuenta pendiente (RF-322)."""
    return ResendActivationOut(email_sent=accounts.resend_activation(admin, admin_id))


@router.get("/administrators", response_model=list[AdminListItemOut])
def list_administrators(admin: AdminDep, accounts: AccountDep) -> list[AdminListItemOut]:
    """Listado de administradores (V-33); las cuentas eliminadas no se muestran."""
    return [
        AdminListItemOut(
            id=a.id,
            name=a.name,
            email=a.email,
            state=a.state,
            created_at=a.created_at,
            is_me=a.id == admin.id,
        )
        for a in accounts.list_admins()
    ]


@router.patch("/administrators/{admin_id}", response_model=AdminListItemOut)
def update_administrator(
    admin_id: uuid.UUID, body: UpdateAdminIn, admin: AdminDep, accounts: AccountDep
) -> AdminListItemOut:
    """Edita nombre y correo de otro administrador (V-34)."""
    a, email_sent = accounts.update_other(admin, admin_id, body.name, body.email)
    return AdminListItemOut(
        id=a.id,
        name=a.name,
        email=a.email,
        state=a.state,
        created_at=a.created_at,
        is_me=False,
        email_sent=email_sent,
    )


@router.post("/administrators/{admin_id}/delete", status_code=status.HTTP_204_NO_CONTENT)
def delete_administrator(
    admin_id: uuid.UUID, body: DeleteAccountIn, admin: AdminDep, accounts: AccountDep
) -> None:
    """Elimina a otro administrador con la contraseña de quien actúa (V-35)."""
    accounts.delete_other(admin, admin_id, body.password)
