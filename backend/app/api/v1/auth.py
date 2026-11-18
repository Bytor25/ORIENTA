from fastapi import APIRouter, Request, Response, status

from app.api.deps import AdminDep, AuthDep, SettingsDep
from app.schemas.admin import AdminOut, LoginRequest

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=AdminOut)
def login(body: LoginRequest, request: Request, response: Response, auth: AuthDep, settings: SettingsDep) -> AdminOut:
    """Inicia sesión con correo y contraseña. Devuelve el mismo error (401) ante
    cualquier fallo. La sesión vive en el servidor y la cookie es ``HttpOnly``."""
    token, principal = auth.login(body.email, body.password, request.client.host if request.client else None)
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
def logout(request: Request, response: Response, auth: AuthDep, settings: SettingsDep, _: AdminDep) -> None:
    """Invalida la sesión en el servidor (RQ-07) y borra la cookie."""
    auth.logout(request.cookies.get(settings.session_cookie_name))
    response.delete_cookie(settings.session_cookie_name, path="/")


@router.get("/me", response_model=AdminOut)
def me(admin: AdminDep) -> AdminOut:
    return AdminOut(name=admin.name, email=admin.email)
