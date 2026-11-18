"""El detector de secretos del pipeline (scripts/check_secrets.py) sí detecta y no da falsas alarmas."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_secrets.py"
spec = importlib.util.spec_from_file_location("check_secrets", SCRIPT)
check_secrets = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_secrets)


def kinds(text: str) -> list[str]:
    return [kind for _, kind in check_secrets.scan_text("app/modulo.py", text)]


@pytest.mark.parametrize(
    "line",
    [
        'const char* WIFI_PASS = "Abcdef1234";',  # el caso real del firmware de diagnóstico
        'const char* THINGSPEAK_API_KEY = "S4XYZ12345ABCDE";',
        'password = "Sup3rSecreta!"',
        'DB_PASSWORD: "valor-real-1234"',
        "token='ghp_" + "a" * 36 + "'",
        "-----BEGIN RSA PRIVATE KEY-----",
        "aws_key = AKIAABCDEFGHIJKLMNOP",
        "conexion = 'postgresql://admin:Pa55w0rdReal@servidor:5432/base'",
    ],
)
def test_real_looking_secrets_are_detected(line):
    assert kinds(line), f"no se detectó: {line}"


@pytest.mark.parametrize(
    "line",
    [
        'password = "ejemplo-cambiar"',  # valor de ejemplo
        "DATABASE_URL=postgresql://usuario:clave@localhost:5432/idi_fr_05",
        'password = os.environ["DB_PASSWORD"]',  # no es un literal
        'texto = "Contraseña incorrecta"',
        'password: str = ""',  # vacío
        'password="corta"',  # menos de 8 caracteres
        "const token = process.env.NEXT_PUBLIC_TOKEN;",
        'api_key = "<su-clave-aquí>"',
    ],
)
def test_ordinary_code_and_placeholders_are_not_flagged(line):
    assert kinds(line) == []


def test_the_allow_mark_silences_a_line():
    assert kinds('password = "Sup3rSecreta!"  # secret-scan: allow') == []


def test_findings_never_include_the_secret_value():
    findings = check_secrets.scan_text("a.py", 'password = "Sup3rSecreta!"')
    assert findings == [(1, "credencial asignada en el código")]
    assert "Sup3rSecreta" not in str(findings)


def test_environment_and_key_files_must_not_be_committed():
    problems = check_secrets.scan_repo(
        [".env", "backend/.env", "infra/clave.pem", "backend/.env.example"]
    )
    assert {p[0] for p in problems} == {
        ".env",
        "backend/.env",
        "infra/clave.pem",
    }  # .env.example sí se permite


def test_tests_and_dependency_folders_are_skipped():
    assert (
        check_secrets.scan_repo(["backend/tests/test_algo.py", "frontend/node_modules/x/y.js"])
        == []
    )


def test_the_repository_is_clean_right_now():
    assert check_secrets.scan_repo() == []
