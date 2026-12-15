"""Prueba pequeña de conexión a la base configurada. No deja nada escrito.

Uso (desde la carpeta backend):  python -m app.db.check_connection
"""

from __future__ import annotations

import sys

import sqlalchemy as sa

from app.config.settings import get_settings
from app.db.store import create_engine_from_url


def main() -> int:
    try:
        settings = get_settings()
    except Exception as error:  # configuración incompleta o Infisical sin responder
        print(f"Configuración: {error}", file=sys.stderr)
        return 1
    url = settings.database_url.get_secret_value()
    if not url:
        print("No hay base de datos configurada (DB_HOST o DATABASE_URL)", file=sys.stderr)
        return 1

    source = "Infisical" if settings.infisical_client_id else "entorno o .env"
    try:
        engine = create_engine_from_url(url)
        print(f"Configuración tomada de: {source}")
        print(f"Destino: {engine.url.render_as_string(hide_password=True)}")
        with engine.connect() as conn:  # sin commit: todo se deshace al salir
            conn.execute(sa.text("CREATE TEMPORARY TABLE prueba_conexion (valor integer)"))
            conn.execute(sa.text("INSERT INTO prueba_conexion VALUES (42)"))
            value = conn.execute(sa.text("SELECT valor FROM prueba_conexion")).scalar_one()
            print(f"Escritura y lectura: {'correctas' if value == 42 else 'FALLARON'}")
            if engine.dialect.name == "postgresql":
                print(conn.execute(sa.text("SELECT version()")).scalar_one().split(" on ")[0])
                timescale = conn.execute(
                    sa.text("SELECT extversion FROM pg_extension WHERE extname = 'timescaledb'")
                ).scalar()
                print(f"TimescaleDB: {timescale or 'no instalada (la crea alembic upgrade head)'}")
                tls = conn.execute(
                    sa.text("SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()")
                ).scalar()
                print(f"Conexión cifrada: {'sí' if tls else 'no'}")
    except Exception as error:
        # La primera línea basta (host, usuario o TLS); nunca incluye la contraseña.
        detail = str(getattr(error, "orig", error)).strip().splitlines()[0]
        print(f"No se pudo conectar: {detail}", file=sys.stderr)
        return 1
    return 0 if value == 42 else 1


if __name__ == "__main__":
    sys.exit(main())
