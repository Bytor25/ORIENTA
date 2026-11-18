"""Busca secretos en los archivos del repositorio (HU-3.7.1: "no hay secretos en el repositorio").

Revisa los archivos que Git conoce o que subiría (``git ls-files --cached --others
--exclude-standard``). Es una red de seguridad sencilla, sin dependencias: no reemplaza buenas
prácticas ni una herramienta especializada. Nunca imprime el valor encontrado, solo el archivo,
la línea y el tipo de hallazgo.

Uso:  python scripts/check_secrets.py        (termina con código 1 si encuentra algo)

Si es un falso positivo, pruebe primero cambiar el texto; como último recurso, agregue el
comentario ``# secret-scan: allow`` en esa línea.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOW_MARK = "secret-scan: allow"
MAX_BYTES = 1_000_000

# Rutas que no se revisan: dependencias bloqueadas y las pruebas, que usan valores ficticios.
SKIP_PARTS = {"node_modules", ".venv", ".next", "package-lock.json"}
SKIP_PATH_RE = re.compile(r"(^|/)tests?/|(^|/)test_[^/]*\.py$|\.tsbuildinfo$")
FORBIDDEN_FILES = re.compile(r"(^|/)(\.env|.*\.pem|.*\.p12|.*\.pfx|id_rsa|id_ed25519)$")
ALLOWED_FILES = re.compile(r"\.env\.example$")

# Valores que son claramente de ejemplo.
PLACEHOLDER = re.compile(
    r"(ejemplo|example|changeme|cambiar|xxx|<[^>]+>|\$\{|\{\{|usuario|tu[-_ ]|su[-_ ]contra|dummy|fake)",
    re.IGNORECASE,
)

PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("clave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("clave de acceso de AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("token de GitHub", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("token de Slack", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    (
        "credencial asignada en el código",
        re.compile(
            r"""(?ix)
            \b[\w.-]*(password|passwd|secret|api[_-]?key|access[_-]?key|token|wifi[_-]?pass)[\w.-]*
            \s*[=:]\s*["']([^"'\s]{8,})["']"""
        ),
    ),
    (
        "usuario y contraseña dentro de una URL",
        re.compile(r"[a-z][a-z0-9+.-]*://[^/\s:@]+:([^/\s:@]{4,})@[^/\s]+", re.IGNORECASE),
    ),
]


def tracked_files() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],  # noqa: S607 - git del PATH
        cwd=ROOT,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8", "replace")
    return [p for p in out.split("\0") if p]


def scan_text(path: str, text: str) -> list[tuple[int, str]]:
    """Hallazgos de un archivo: (línea, tipo). No incluye el valor encontrado."""
    findings: list[tuple[int, str]] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if ALLOW_MARK in line:
            continue
        for kind, pattern in PATTERNS:
            match = pattern.search(line)
            if not match:
                continue
            value = match.group(match.lastindex) if match.lastindex else match.group(0)
            if kind in (
                "credencial asignada en el código",
                "usuario y contraseña dentro de una URL",
            ) and (PLACEHOLDER.search(value) or PLACEHOLDER.search(line)):
                continue
            findings.append((number, kind))
    return findings


def scan_repo(files: list[str] | None = None) -> list[tuple[str, int, str]]:
    problems: list[tuple[str, int, str]] = []
    for path in files if files is not None else tracked_files():
        norm = path.replace("\\", "/")
        if set(norm.split("/")) & SKIP_PARTS or SKIP_PATH_RE.search(norm):
            continue
        if FORBIDDEN_FILES.search(norm) and not ALLOWED_FILES.search(norm):
            problems.append((norm, 0, "archivo que no debe subirse al repositorio"))
            continue
        file = ROOT / path
        try:
            if not file.is_file() or file.stat().st_size > MAX_BYTES:
                continue
            text = file.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            continue  # binarios y archivos que no son texto
        problems.extend((norm, line, kind) for line, kind in scan_text(norm, text))
    return problems


def main() -> int:
    problems = scan_repo()
    if not problems:
        print("Sin secretos a la vista.")
        return 0
    print(f"Se encontraron {len(problems)} posibles secretos (no se muestran los valores):")
    for path, line, kind in problems:
        print(f"  {path}:{line or '-'}  {kind}")
    print("Quite el secreto del repositorio y cámbielo en su origen: ya pudo haberse expuesto.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
