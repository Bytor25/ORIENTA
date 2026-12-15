import httpx
import pytest
from sqlalchemy import make_url

from app.config import settings as settings_module
from app.config.infisical import InfisicalError, fetch_secrets
from app.config.settings import Settings

PARTS = {
    "db_host": "db.ejemplo.org",
    "db_name": "idi",
    "db_user": "api",
    "db_password": "a@b:c/d%e",
}
BOOT = {
    "INFISICAL_CLIENT_ID": "id",
    "INFISICAL_CLIENT_SECRET": "secreto",
    "INFISICAL_PROJECT_ID": "proyecto",
    "INFISICAL_ENVIRONMENT": "dev",
}


def test_la_url_se_arma_con_las_partes_y_escapa_la_clave():
    settings = Settings(_env_file=None, db_port=31000, **PARTS)
    url = make_url(settings.database_url.get_secret_value())
    assert (url.drivername, url.host, url.port) == ("postgresql+psycopg", "db.ejemplo.org", 31000)
    assert (url.database, url.username, url.password) == ("idi", "api", "a@b:c/d%e")
    assert url.query["sslmode"] == "require"


def test_las_partes_mandan_sobre_database_url():
    settings = Settings(_env_file=None, database_url="sqlite:///otra.db", **PARTS)
    assert "db.ejemplo.org" in settings.database_url.get_secret_value()


def test_partes_incompletas_fallan_sin_mostrar_la_clave():
    with pytest.raises(ValueError, match="DB_NAME") as error:
        Settings(_env_file=None, db_host="h", db_password="no-debe-salir")
    assert "no-debe-salir" not in str(error.value)


def test_infisical_pisa_el_entorno(monkeypatch):
    for name, value in BOOT.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("DB_HOST", "local")
    monkeypatch.setattr(
        settings_module,
        "fetch_secrets",
        lambda **_: {
            "DB_HOST": "remoto",
            "DB_NAME": "idi",
            "DB_USER": "api",
            "DB_PASSWORD": "x",
            "SMTP_HOST": "",
            "OTRO_SECRETO": "se ignora",
        },
    )
    monkeypatch.setenv("SMTP_HOST", "smtp.local")
    settings = Settings(_env_file=None)
    assert make_url(settings.database_url.get_secret_value()).host == "remoto"
    assert settings.smtp_host == "smtp.local"  # un secreto vacío no pisa el valor local


def test_infisical_incompleto_no_arranca(monkeypatch):
    monkeypatch.setenv("INFISICAL_CLIENT_ID", "id")
    with pytest.raises(ValueError, match="INFISICAL_PROJECT_ID"):
        Settings(_env_file=None)


def _fetch(handler):
    return fetch_secrets(
        host="https://infisical.ejemplo.org",
        client_id="id",
        client_secret="secreto",
        project_id="proyecto",
        environment="dev",
        transport=httpx.MockTransport(handler),
    )


def test_fetch_secrets_inicia_sesion_y_lee():
    def handler(request):
        if request.url.path.endswith("/login"):
            return httpx.Response(200, json={"accessToken": "token"})
        assert request.headers["Authorization"] == "Bearer token"
        assert request.url.params["environment"] == "dev"
        return httpx.Response(
            200,
            json={
                "secrets": [{"secretKey": "DB_HOST", "secretValue": "propio"}],
                "imports": [{"secrets": [{"secretKey": "DB_HOST", "secretValue": "importado"}]}],
            },
        )

    assert _fetch(handler) == {"DB_HOST": "propio"}


def test_fetch_secrets_error_sin_credenciales():
    with pytest.raises(InfisicalError, match="401") as error:
        _fetch(lambda _: httpx.Response(401, json={}))
    assert "secreto" not in str(error.value)
