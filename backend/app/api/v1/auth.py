from fastapi import APIRouter, Request, Response, status

from app.api.deps import AccountDep, AdminDep, AuthDep, SettingsDep
from app.schemas.admin import (
    AdminOut,
    ChangePasswordIn,
    ForgotPasswordIn,
    LoginRequest,
    ResetPasswordIn,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=AdminOut)
def login(
    body: LoginRequest, request: Request, response: Response, auth: AuthDep, settings: SettingsDep
) -> AdminOut:
    """Inicia sesión con correo y contraseña. Devuelve el mismo error (401) ante
    cualquier fallo. La sesión vive en el servidor y la cookie es ``HttpOnly``."""
    token, principal = auth.login(
        body.email, body.password, request.client.host if request.client else None
    )
    response.set_cookie(
        settings.session_cookie_name,
        token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )
    return AdminOut(name=principal.name, email=principal.email)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request, response: Response, auth: AuthDep, settings: SettingsDep, _: AdminDep
) -> None:
    """Invalida la sesión en el servidor (RQ-07) y borra la cookie."""
    auth.logout(request.cookies.get(settings.session_cookie_name))
    response.delete_cookie(settings.session_cookie_name, path="/")


@router.get("/me", response_model=AdminOut)
def me(admin: AdminDep) -> AdminOut:
    return AdminOut(name=admin.name, email=admin.email)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(body: ChangePasswordIn, admin: AdminDep, accounts: AccountDep) -> None:
    """Cambia la contraseña verificando la actual (V-21). Cierra las demás sesiones."""
    accounts.change_password(admin, body.current_password, body.new_password)


NEUTRAL_RECOVERY_MESSAGE = "Si el correo corresponde a una cuenta activa, enviamos un enlace para restablecer la contraseña."


@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
def forgot_password(
    body: ForgotPasswordIn, request: Request, accounts: AccountDep
) -> dict[str, str]:
    """Pide el enlace de recuperación (V-10, paso 1). La respuesta es siempre la misma, exista o no la cuenta."""
    accounts.request_recovery(body.email, request.client.host if request.client else None)
    return {"message": NEUTRAL_RECOVERY_MESSAGE}


@router.get("/reset-password/check")
def check_reset_link(token: str, accounts: AccountDep) -> dict[str, bool]:
    """Indica si el enlace sirve, para mostrar el formulario o el aviso de enlace no válido."""
    return {"valid": accounts.check_recovery_token(token)}


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(body: ResetPasswordIn, accounts: AccountDep) -> None:
    """Define la contraseña nueva con el enlace (V-10, paso 2)."""
    accounts.reset_password(body.token, body.new_password)
