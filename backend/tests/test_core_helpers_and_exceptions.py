from datetime import date, datetime

import pytest

from app.core.exceptions import (
    AppBaseException,
    InvalidValidationError,
    ResourceNotFoundError,
)
from app.core.helpers import (
    format_date,
    format_datetime_iso,
    format_dict,
    format_list,
    parse_and_validate_bool,
    parse_and_validate_date,
    parse_and_validate_float,
    parse_and_validate_int,
    sanitize_string,
    validate_email,
    validate_slug,
    validate_url,
)


def test_base_exception_keeps_status_and_details():
    exc = AppBaseException("error", status_code=418, details={"field": "x"})
    assert exc.message == "error"
    assert exc.status_code == 418
    assert exc.details == {"field": "x"}


def test_custom_exceptions_status_codes():
    validation_error = InvalidValidationError("bad input")
    missing_error = ResourceNotFoundError("not found")
    assert validation_error.status_code == 400
    assert missing_error.status_code == 404


def test_parse_int_valid_and_invalid():
    assert parse_and_validate_int("10", "page") == 10

    with pytest.raises(InvalidValidationError):
        parse_and_validate_int("abc", "page")

    with pytest.raises(InvalidValidationError):
        parse_and_validate_int(-1, "page", min_value=0)


def test_parse_float_valid_and_invalid():
    assert parse_and_validate_float("7.25", "temperature", min_value=0) == 7.25

    with pytest.raises(InvalidValidationError):
        parse_and_validate_float("NaNtext", "temperature")


def test_parse_date_valid_and_invalid():
    parsed = parse_and_validate_date("2026-10-19", "start_date")
    assert parsed == date(2026, 10, 19)

    with pytest.raises(InvalidValidationError):
        parse_and_validate_date("19/10/2026", "start_date")


def test_parse_bool_variants():
    assert parse_and_validate_bool("true", "active") is True
    assert parse_and_validate_bool("0", "active") is False

    with pytest.raises(InvalidValidationError):
        parse_and_validate_bool("maybe", "active")


def test_sanitize_string_trim_and_limit():
    assert sanitize_string("  estacion   norte ", "name") == "estacion norte"

    with pytest.raises(InvalidValidationError):
        sanitize_string("", "name")

    with pytest.raises(InvalidValidationError):
        sanitize_string("x" * 11, "name", max_len=10)


def test_date_formatters():
    assert format_date(date(2026, 10, 19)) == "2026-10-19"
    assert format_datetime_iso(datetime(2026, 10, 19, 9, 30, 15)) == "2026-10-19T09:30:15"


def test_format_list_features():
    values = ["b", "a", "b"]
    formatted = format_list(values, item_formatter=lambda item: item.upper(), unique=True)
    assert formatted == ["B", "A"]

    sorted_values = format_list([3, 1, 2], sort_items=True)
    assert sorted_values == [1, 2, 3]

    with pytest.raises(InvalidValidationError):
        format_list("not-a-list")


def test_format_dict_normalizes_nested_values():
    payload = {
        "name": "  Estacion  Centro ",
        "created_at": datetime(2026, 10, 19, 9, 45, 0),
        "metadata": {
            "owner": "  UCO  ",
            "optional": None,
        },
        "readings": ["  ok ", " high ", None],
        "none_field": None,
    }

    formatted = format_dict(payload)

    assert formatted["name"] == "Estacion Centro"
    assert formatted["created_at"] == "2026-10-19T09:45:00"
    assert formatted["metadata"] == {"owner": "UCO"}
    assert formatted["readings"] == ["ok", "high", None]
    assert "none_field" not in formatted


def test_web_validators():
    assert validate_email("  USER@Example.com ") == "user@example.com"
    assert validate_url("https://www.uco.edu.co/estaciones") == "https://www.uco.edu.co/estaciones"
    assert validate_slug("estacion-centro-1") == "estacion-centro-1"

    with pytest.raises(InvalidValidationError):
        validate_email("bad-email")

    with pytest.raises(InvalidValidationError):
        validate_url("ftp://server.local")

    with pytest.raises(InvalidValidationError):
        validate_slug("Estacion Centro")
