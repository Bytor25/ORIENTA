"""Rutas dentro de un JSON: ``clave.subclave[0].otra``. Sintaxis deliberadamente mínima."""

from __future__ import annotations

import re
from typing import Any

MAX_SEGMENTS = 8
MAX_LENGTH = 128
MAX_INDEX = 999

_TOKEN = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*)((?:\[\d{1,3}\])*)$")
_INDEX = re.compile(r"\[(\d{1,3})\]")

Segment = str | int
_MISSING = object()


class PathError(ValueError):
    """La ruta no cumple la sintaxis."""


def parse_path(path: str) -> tuple[Segment, ...]:
    if not isinstance(path, str) or not path.strip():
        raise PathError("la ruta no puede estar vacía")
    path = path.strip()
    if len(path) > MAX_LENGTH:
        raise PathError(f"la ruta no puede pasar de {MAX_LENGTH} caracteres")
    segments: list[Segment] = []
    for token in path.split("."):
        match = _TOKEN.match(token)
        if not match:
            raise PathError(
                f"'{token}' no es válido: use letras, números, guion o guion bajo, y [n] para listas"
            )
        segments.append(match.group(1))
        for index in _INDEX.findall(match.group(2)):
            if int(index) > MAX_INDEX:
                raise PathError(f"el índice [{index}] es demasiado grande (máximo {MAX_INDEX})")
            segments.append(int(index))
    if len(segments) > MAX_SEGMENTS:
        raise PathError(f"la ruta es demasiado profunda (máximo {MAX_SEGMENTS} niveles)")
    return tuple(segments)


def extract(data: Any, segments: tuple[Segment, ...]) -> tuple[bool, Any]:
    """Devuelve ``(encontrado, valor)``. Un ``null`` del JSON cuenta como encontrado."""
    current = data
    for segment in segments:
        if isinstance(segment, int):
            if not isinstance(current, list) or segment >= len(current):
                return False, None
            current = current[segment]
        else:
            if not isinstance(current, dict) or segment not in current:
                return False, None
            current = current[segment]
    return True, current
