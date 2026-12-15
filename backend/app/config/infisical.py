"""Lectura de secretos desde Infisical (Universal Auth + API REST).

Solo se usa si hay ``INFISICAL_CLIENT_ID``. Ver ``docs/arquitectura/tiger_cloud_e_infisical.md``.
Los mensajes de error nunca incluyen credenciales ni valores de secretos.
"""

from __future__ import annotations

import httpx

DEFAULT_HOST = "https://app.infisical.com"
TIMEOUT_SECONDS = 10.0


class InfisicalError(RuntimeError):
    """No se pudieron leer los secretos."""


def fetch_secrets(
    *,
    host: str,
    client_id: str,
    client_secret: str,
    project_id: str,
    environment: str,
    secret_path: str = "/",  # noqa: S107 - es una carpeta, no una clave
    transport: httpx.BaseTransport | None = None,
) -> dict[str, str]:
    """Devuelve ``{NOMBRE: valor}`` de una carpeta y un ambiente del proyecto."""
    base_url = (host or DEFAULT_HOST).rstrip("/")
    try:
        with httpx.Client(base_url=base_url, timeout=TIMEOUT_SECONDS, transport=transport) as http:
            login = http.post(
                "/api/v1/auth/universal-auth/login",
                json={"clientId": client_id, "clientSecret": client_secret},
            )
            login.raise_for_status()
            response = http.get(
                "/api/v4/secrets",
                params={
                    "projectId": project_id,
                    "environment": environment,
                    "secretPath": secret_path or "/",
                },
                headers={"Authorization": f"Bearer {login.json()['accessToken']}"},
            )
            response.raise_for_status()
            body = response.json()
            # Primero lo importado: los secretos propios de la carpeta tienen prioridad.
            found = [s for imported in body.get("imports", []) for s in imported["secrets"]]
            found += body["secrets"]
            return {s["secretKey"]: s["secretValue"] for s in found}
    except httpx.HTTPStatusError as error:
        raise InfisicalError(
            f"Infisical respondió {error.response.status_code} en {error.request.url.path}. "
            "Revise las credenciales de la identidad, su acceso al proyecto y el ambiente."
        ) from None
    except httpx.HTTPError as error:
        raise InfisicalError(
            f"No se pudo conectar con Infisical en {base_url} ({type(error).__name__})."
        ) from None
    except (KeyError, TypeError, ValueError):
        raise InfisicalError("La respuesta de Infisical no tiene el formato esperado.") from None
