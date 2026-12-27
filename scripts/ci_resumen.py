"""Escribe el resumen de pruebas y cobertura en la página de la ejecución de GitHub Actions (HU-3.7.1).

Lee el XML de JUnit (y, si se indica, el de cobertura) que dejan las pruebas y agrega una tabla al
archivo ``GITHUB_STEP_SUMMARY``. Fuera de GitHub imprime el mismo texto en la pantalla.

    python scripts/ci_resumen.py --titulo Backend \\
        --junit backend/resultados-backend.xml --cobertura backend/coverage.xml

Solo usa la biblioteca estándar: no hay una acción de terceros que revisar ni permisos extra.
Nunca falla el job: si falta un archivo, lo dice en el resumen y termina bien.
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree  # noqa: S405 - solo lee los XML que genera este mismo job

MAX_FALLIDAS = 20


@dataclass
class ResultadoPruebas:
    total: int = 0
    fallidas: int = 0
    omitidas: int = 0
    segundos: float = 0.0
    nombres_fallidas: list[str] = field(default_factory=list)

    @property
    def correctas(self) -> int:
        return self.total - self.fallidas - self.omitidas


def leer_junit(ruta: Path) -> ResultadoPruebas:
    """Suma los ``testsuite`` de un XML de JUnit (pytest escribe uno o varios)."""
    raiz = ElementTree.parse(ruta).getroot()  # noqa: S314
    resultado = ResultadoPruebas()
    for suite in raiz.iter("testsuite"):
        resultado.total += int(suite.get("tests", 0))
        resultado.fallidas += int(suite.get("failures", 0)) + int(suite.get("errors", 0))
        resultado.omitidas += int(suite.get("skipped", 0))
        resultado.segundos += float(suite.get("time", 0))
    for caso in raiz.iter("testcase"):
        if caso.find("failure") is not None or caso.find("error") is not None:
            resultado.nombres_fallidas.append(
                f"{caso.get('classname', '')}::{caso.get('name', '')}"
            )
    return resultado


def leer_cobertura(ruta: Path) -> float:
    """Devuelve el porcentaje de líneas cubiertas de un XML tipo Cobertura."""
    raiz = ElementTree.parse(ruta).getroot()  # noqa: S314
    return float(raiz.get("line-rate", 0)) * 100


def construir_resumen(titulo: str, junit: Path, cobertura: Path | None) -> str:
    lineas = [f"### {titulo}", ""]
    if not junit.is_file():
        lineas.append(f"No se generó `{junit}`: las pruebas no llegaron a terminar.")
        return "\n".join(lineas) + "\n"

    r = leer_junit(junit)
    estado = "✅" if r.fallidas == 0 else "❌"
    lineas += [
        "| Estado | Pruebas | Correctas | Fallidas | Omitidas | Tiempo |",
        "|:--:|--:|--:|--:|--:|--:|",
        f"| {estado} | {r.total} | {r.correctas} | {r.fallidas} | {r.omitidas} | {r.segundos:.1f} s |",
        "",
    ]
    if cobertura is not None:
        if cobertura.is_file():
            lineas += [f"Cobertura de líneas: **{leer_cobertura(cobertura):.1f} %**", ""]
        else:
            lineas += [f"No se generó `{cobertura}`.", ""]
    if r.nombres_fallidas:
        lineas.append("Pruebas fallidas:")
        lineas += [f"- `{nombre}`" for nombre in r.nombres_fallidas[:MAX_FALLIDAS]]
        if len(r.nombres_fallidas) > MAX_FALLIDAS:
            lineas.append(f"- … y {len(r.nombres_fallidas) - MAX_FALLIDAS} más")
        lineas.append("")
    return "\n".join(lineas)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--titulo", required=True)
    parser.add_argument("--junit", required=True, type=Path)
    parser.add_argument("--cobertura", type=Path)
    args = parser.parse_args(argv)

    texto = construir_resumen(args.titulo, args.junit, args.cobertura)
    destino = os.environ.get("GITHUB_STEP_SUMMARY")
    if destino:
        with open(destino, "a", encoding="utf-8") as archivo:
            archivo.write(texto + "\n")
    else:
        sys.stdout.write(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
