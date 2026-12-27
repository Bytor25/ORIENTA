"""Ejecuta en esta máquina los mismos pasos que .github/workflows/ci.yml (HU-3.7.1).

Uso, desde la raíz del repositorio:

    python scripts/ci_local.py                 # todo
    python scripts/ci_local.py calidad backend # solo esos grupos (calidad, backend, simulador, frontend)

Antes de abrir un PR conviene que esto termine sin errores. Necesita las dependencias instaladas:
``pip install -r backend/requirements-dev.txt -r simulator/requirements-dev.txt`` y ``npm ci`` en
``frontend/``. Si usa un entorno virtual, actívelo antes (o ejecute con el Python de ese entorno).
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
NPM = "npm.cmd" if os.name == "nt" else "npm"

Step = tuple[str, list[str], Path, dict[str, str]]


def groups() -> dict[str, list[Step]]:
    db = Path(tempfile.gettempdir()) / "ci_migraciones.db"
    migrations_env = {"DATABASE_URL": f"sqlite:///{db.as_posix()}"}
    backend = ROOT / "backend"
    return {
        "calidad": [
            ("Buscar secretos", [PY, "scripts/check_secrets.py"], ROOT, {}),
            ("Ruff - linter", [PY, "-m", "ruff", "check", "."], ROOT, {}),
            ("Ruff - formato", [PY, "-m", "ruff", "format", "--check", "."], ROOT, {}),
        ],
        "backend": [
            (
                "Migraciones: subir",
                [PY, "-m", "alembic", "upgrade", "head"],
                backend,
                migrations_env,
            ),
            ("Migraciones: comprobar", [PY, "-m", "alembic", "check"], backend, migrations_env),
            (
                "Migraciones: bajar",
                [PY, "-m", "alembic", "downgrade", "base"],
                backend,
                migrations_env,
            ),
            (
                "Pruebas del backend (cobertura mínima 85 %)",
                [PY, "-m", "pytest", "-q", "--cov=app", "--cov-report=", "--cov-fail-under=85"],
                backend,
                {},
            ),
        ],
        "simulador": [
            ("Pruebas del simulador", [PY, "-m", "pytest", "-q"], ROOT / "simulator", {}),
        ],
        "frontend": [
            ("ESLint", [NPM, "run", "lint"], ROOT / "frontend", {}),
            ("Prettier", [NPM, "run", "format:check"], ROOT / "frontend", {}),
            ("Tipos (TypeScript)", [NPM, "run", "typecheck"], ROOT / "frontend", {}),
            (
                "Compilar",
                [NPM, "run", "build"],
                ROOT / "frontend",
                {"NEXT_TELEMETRY_DISABLED": "1"},
            ),
        ],
    }


def main(argv: list[str]) -> int:
    available = groups()
    chosen = argv or list(available)
    unknown = [g for g in chosen if g not in available]
    if unknown:
        print(f"Grupo desconocido: {', '.join(unknown)}. Opciones: {', '.join(available)}")
        return 2
    results: list[tuple[str, bool, float]] = []
    for group in chosen:
        for title, cmd, cwd, extra_env in available[group]:
            print(f"\n=== [{group}] {title} ===", flush=True)
            started = time.time()
            code = subprocess.call(cmd, cwd=cwd, env={**os.environ, **extra_env})  # noqa: S603 - comandos fijos de este archivo
            results.append((f"{group}: {title}", code == 0, time.time() - started))
    Path(tempfile.gettempdir(), "ci_migraciones.db").unlink(missing_ok=True)
    print("\n=== Resumen ===")
    for name, ok, seconds in results:
        print(f"  {'OK   ' if ok else 'FALLA'}  {name}  ({seconds:.0f} s)")
    failed = [name for name, ok, _ in results if not ok]
    print("\nTodo bien." if not failed else f"\nFallaron {len(failed)} paso(s).")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
