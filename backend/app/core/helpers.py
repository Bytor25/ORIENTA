"""Formatting and validation helpers for backend inputs and outputs."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Callable, Mapping, Sequence
from urllib.parse import urlparse
import re

from app.core.exceptions import InvalidValidationError

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
SLUG_REGEX = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def sanitize_string(
    text: Any,
    field_name: str,
    max_len: int = 100,
    allow_empty: bool = False,
) -> str:
    """Trim and validate a text field."""
    if not isinstance(text, str):
        raise InvalidValidationError(
            f"El campo '{field_name}' es obligatorio y debe ser texto."
        )

    clean_text = " ".join(text.strip().split())
    if not clean_text and not allow_empty:
        raise InvalidValidationError(f"El campo '{field_name}' no puede estar vacio.")

    if len(clean_text) > max_len:
        raise InvalidValidationError(
            f"El campo '{field_name}' supera el maximo de {max_len} caracteres."
        )

    return clean_text


def parse_and_validate_int(
    value: Any,
    field_name: str,
    min_value: int | None = 0,
    max_value: int | None = None,
) -> int:
    """Convert and validate an integer value."""
    try:
        num = int(value)
    except (ValueError, TypeError) as exc:
        raise InvalidValidationError(
            f"El campo '{field_name}' debe ser un numero entero valido."
        ) from exc

    if min_value is not None and num < min_value:
        raise InvalidValidationError(
            f"El campo '{field_name}' no puede ser menor que {min_value}."
        )

    if max_value is not None and num > max_value:
        raise InvalidValidationError(
            f"El campo '{field_name}' no puede ser mayor que {max_value}."
        )

    return num


def parse_and_validate_float(
    value: Any,
    field_name: str,
    min_value: float | None = None,
    max_value: float | None = None,
) -> float:
    """Convert and validate a float value."""
    try:
        num = float(value)
    except (ValueError, TypeError) as exc:
        raise InvalidValidationError(
            f"El campo '{field_name}' debe ser un numero decimal valido."
        ) from exc

    if min_value is not None and num < min_value:
        raise InvalidValidationError(
            f"El campo '{field_name}' no puede ser menor que {min_value}."
        )

    if max_value is not None and num > max_value:
        raise InvalidValidationError(
            f"El campo '{field_name}' no puede ser mayor que {max_value}."
        )

    return num


def parse_and_validate_date(
    date_str: Any,
    field_name: str,
    input_format: str = "%Y-%m-%d",
) -> date:
    """Validate and parse date text into date object."""
    try:
        return datetime.strptime(str(date_str), input_format).date()
    except (ValueError, TypeError) as exc:
        raise InvalidValidationError(
            f"El campo '{field_name}' debe tener el formato {input_format}."
        ) from exc


def parse_and_validate_datetime(
    datetime_str: Any,
    field_name: str,
    input_format: str = "%Y-%m-%dT%H:%M:%S",
) -> datetime:
    """Validate and parse datetime text into datetime object."""
    try:
        return datetime.strptime(str(datetime_str), input_format)
    except (ValueError, TypeError) as exc:
        raise InvalidValidationError(
            f"El campo '{field_name}' debe tener el formato {input_format}."
        ) from exc


def parse_and_validate_bool(value: Any, field_name: str) -> bool:
    """Convert common text and numeric values into bool."""
    if isinstance(value, bool):
        return value

    if isinstance(value, (int, float)):
        if value in (0, 1):
            return bool(value)
        raise InvalidValidationError(
            f"El campo '{field_name}' debe ser booleano (true/false)."
        )

    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "1", "yes", "si", "on"}:
            return True
        if normalized in {"false", "0", "no", "off"}:
            return False

    raise InvalidValidationError(
        f"El campo '{field_name}' debe ser booleano (true/false)."
    )


def format_date(value: date | datetime | None, output_format: str = "%Y-%m-%d") -> str | None:
    """Format date-like value to text."""
    if value is None:
        return None
    if isinstance(value, datetime):
        value = value.date()
    return value.strftime(output_format)


def format_datetime_iso(value: datetime | None) -> str | None:
    """Format datetime value to ISO-8601 text."""
    if value is None:
        return None
    return value.isoformat()


def format_list(
    values: Sequence[Any] | None,
    item_formatter: Callable[[Any], Any] | None = None,
    unique: bool = False,
    sort_items: bool = False,
) -> list[Any]:
    """Normalize list-like values and optionally format each item."""
    if values is None:
        return []

    if isinstance(values, (str, bytes)):
        raise InvalidValidationError("Se esperaba una lista de valores.")

    formatted = [item_formatter(item) if item_formatter else item for item in values]

    if unique:
        formatted = list(dict.fromkeys(formatted))

    if sort_items:
        try:
            formatted = sorted(formatted)
        except TypeError as exc:
            raise InvalidValidationError(
                "No se pueden ordenar elementos con tipos incompatibles."
            ) from exc

    return formatted


def format_dict(payload: Mapping[str, Any] | None, include_none: bool = False) -> dict[str, Any]:
    """Recursively normalize dictionaries and nested values."""
    if payload is None:
        return {}

    if not isinstance(payload, Mapping):
        raise InvalidValidationError("Se esperaba un diccionario de valores.")

    normalized: dict[str, Any] = {}
    for key, value in payload.items():
        if value is None and not include_none:
            continue
        normalized[str(key)] = _normalize_value(value, include_none=include_none)

    return normalized


def validate_email(email: Any, field_name: str = "email") -> str:
    """Validate a basic email address."""
    clean_email = sanitize_string(email, field_name, max_len=254).lower()
    if not EMAIL_REGEX.match(clean_email):
        raise InvalidValidationError(f"El campo '{field_name}' debe ser un email valido.")
    return clean_email


def validate_url(
    url: Any,
    field_name: str = "url",
    allowed_schemes: set[str] | None = None,
) -> str:
    """Validate that a URL has host and approved scheme."""
    clean_url = sanitize_string(url, field_name, max_len=2048)
    parsed = urlparse(clean_url)
    schemes = allowed_schemes or {"http", "https"}
    if parsed.scheme not in schemes or not parsed.netloc:
        raise InvalidValidationError(f"El campo '{field_name}' debe ser una URL valida.")
    return clean_url


def validate_slug(slug: Any, field_name: str = "slug") -> str:
    """Validate a URL-friendly slug value."""
    clean_slug = sanitize_string(slug, field_name, max_len=120).lower()
    if not SLUG_REGEX.match(clean_slug):
        raise InvalidValidationError(
            f"El campo '{field_name}' debe tener formato slug (ej: mi-estacion-1)."
        )
    return clean_slug


def _normalize_value(value: Any, include_none: bool = False) -> Any:
    if value is None:
        return None

    if isinstance(value, str):
        return " ".join(value.strip().split())

    if isinstance(value, datetime):
        return value.isoformat()

    if isinstance(value, date):
        return value.isoformat()

    if isinstance(value, Mapping):
        return format_dict(value, include_none=include_none)

    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [_normalize_value(item, include_none=include_none) for item in value]

    return value
