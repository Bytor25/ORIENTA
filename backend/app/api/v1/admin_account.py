"""Perfil y administradores (V-11, V-12, V-13, V-19). Solo con sesión de administrador."""

from fastapi import APIRouter, Response, status

from app.api.deps import AccountDep, AdminDep, SettingsDep
from app.schemas.admin import AdminOut, DeleteAccountIn, ProfileIn, RegisterAdminIn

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


@router.post("/administrators", response_model=AdminOut, status_code=status.HTTP_201_CREATED)
def register_admin(body: RegisterAdminIn, admin: AdminDep, accounts: AccountDep) -> AdminOut:
    """Registra a otro administrador (V-13). No existe registro público."""
    created = accounts.register_admin(admin, body.name, body.email, body.password)
    return AdminOut(name=created.name, email=created.email)
