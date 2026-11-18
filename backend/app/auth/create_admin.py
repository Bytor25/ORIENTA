"""Crea el primer administrador durante el despliegue (``RQ-125``, ``PA-48 c``).

Uso (desde la carpeta backend, con ``DATABASE_URL`` configurada y las
migraciones aplicadas)::

    python -m app.auth.create_admin --name "Nombre Apellido" --email persona@ejemplo.org

La contraseña se pide por consola (no se pasa por argumentos para que no quede
en el historial) y debe cumplir la política RN-14. **No hay contraseña por defecto.**
"""

from __future__ import annotations

import argparse
import getpass
import sys

from app.auth.service import AuthService
from app.auth.store import AdminStore
from app.config.settings import get_settings
from app.core.exceptions import AppBaseException
from app.db.store import create_engine_from_url


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Crea un administrador activo")
    parser.add_argument("--name", required=True)
    parser.add_argument("--email", required=True)
    args = parser.parse_args(argv)

    url = get_settings().database_url.get_secret_value()
    if not url:
        print("Configure DATABASE_URL", file=sys.stderr)
        return 2
    password = getpass.getpass("Contraseña: ")
    if password != getpass.getpass("Repita la contraseña: "):
        print("Las contraseñas no coinciden", file=sys.stderr)
        return 2
    try:
        admin = AuthService(AdminStore(create_engine_from_url(url))).create_admin(
            args.name, args.email, password
        )
    except AppBaseException as exc:
        print(f"Error: {exc.message}", file=sys.stderr)
        return 1
    print(f"Administrador creado: {admin.email}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
