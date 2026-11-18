"""Rutas, definición e intérprete de formatos (sin base de datos)."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from app.formats.definition import DefinitionError, parse_definition
from app.formats.interpreter import ABSENT_TIMESTAMP, interpret
from app.formats.paths import MAX_SEGMENTS, PathError, extract, parse_path

SCHEMA = json.loads(
    (Path(__file__).resolve().parents[2] / "contracts" / "mqtt" / "reading.schema.json").read_text(
        encoding="utf-8"
    )
)
VALIDATOR = Draft202012Validator(SCHEMA)

CASERA = {
    "id": "casera-07",
    "fecha": "18/11/2026 14:30:00",
    "datos": {
        "hw": {"pm25": "8,5", "pm10": 12, "pm1": None, "err": 0},
        "dht": {"t": 24.1, "h": 60},
    },
    "lista": [{"v": 7}, {"v": 9}],
}


def definition(**overrides):
    base = {
        "station": {"path": "id"},
        "timestamp": {"path": "fecha", "format": "%d/%m/%Y %H:%M:%S"},
        "values": [
            {"sensor": "honeywell", "variable": "pm25", "path": "datos.hw.pm25"},
            {"sensor": "honeywell", "variable": "pm10", "path": "datos.hw.pm10"},
            {"sensor": "honeywell", "variable": "pm1", "path": "datos.hw.pm1"},
            {"sensor": "am2305b", "variable": "temperature", "path": "datos.dht.t"},
            {"sensor": "am2305b", "variable": "humidity", "path": "datos.dht.h"},
        ],
        "errors": [{"sensor": "honeywell", "path": "datos.hw.err"}],
    }
    base.update(overrides)
    return base


# -- rutas ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path,expected",
    [
        ("a", ("a",)),
        ("a.b.c", ("a", "b", "c")),
        ("sensores.honeywell.pm25", ("sensores", "honeywell", "pm25")),
        ("lista[1].v", ("lista", 1, "v")),
        ("m[0][2]", ("m", 0, 2)),
        ("con-guion.y_bajo", ("con-guion", "y_bajo")),
    ],
)
def test_valid_paths(path, expected):
    assert parse_path(path) == expected


@pytest.mark.parametrize(
    "path",
    [
        "",
        "   ",
        "a..b",
        ".a",
        "a.",
        "a b",
        "a[x]",
        "a[1000]",
        "1abc",
        "a.*",
        "$.a",
        "a[0",
        "__import__('os')",
        "a;b",
        ".".join("abcdefghi"),
        "x" * 129,
    ],
)
def test_invalid_paths(path):
    with pytest.raises(PathError):
        parse_path(path)


def test_the_depth_limit():
    parse_path(".".join(["a"] * MAX_SEGMENTS))
    with pytest.raises(PathError):
        parse_path(".".join(["a"] * (MAX_SEGMENTS + 1)))


def test_extract_finds_values_lists_and_nulls():
    assert extract(CASERA, parse_path("datos.dht.t")) == (True, 24.1)
    assert extract(CASERA, parse_path("lista[1].v")) == (True, 9)
    assert extract(CASERA, parse_path("datos.hw.pm1")) == (True, None)  # null = encontrado
    assert extract(CASERA, parse_path("datos.nada")) == (False, None)
    assert extract(CASERA, parse_path("lista[5].v")) == (False, None)
    assert extract(CASERA, parse_path("id.x")) == (False, None)  # "id" no es un objeto


# -- definición -------------------------------------------------------------------------------


def test_a_valid_definition_round_trips():
    parsed = parse_definition(definition())
    assert parsed.to_dict() == definition()
    assert len(parsed.values) == 5 and parsed.timestamp_format == "%d/%m/%Y %H:%M:%S"


def test_optional_parts_can_be_left_out():
    minimal = {
        "timestamp": {"path": "ts"},
        "values": [{"sensor": "am2305b", "variable": "humidity", "path": "h"}],
    }
    parsed = parse_definition(minimal)
    assert parsed.station_path is None and parsed.errors == () and parsed.timestamp_format == "auto"


@pytest.mark.parametrize(
    "raw,field",
    [
        ("texto", "definition"),
        ({}, "timestamp"),
        ({"timestamp": {"path": "ts"}}, "values"),
        ({"timestamp": {"path": "ts"}, "values": []}, "values"),
        ({"timestamp": {"path": "ts"}, "values": [{"sensor": "x"}]}, "values[0]"),
        (
            {
                "timestamp": {"path": "ts"},
                "values": [{"sensor": "Mal Sensor", "variable": "pm25", "path": "a"}],
            },
            "values[0].sensor",
        ),
        (
            {
                "timestamp": {"path": "ts"},
                "values": [{"sensor": "winsen", "variable": "PM 2.5", "path": "a"}],
            },
            "values[0].variable",
        ),
        (
            {
                "timestamp": {"path": "ts"},
                "values": [{"sensor": "winsen", "variable": "pm25", "path": "a..b"}],
            },
            "values[0].path",
        ),
        (
            {
                "timestamp": {"path": "a b"},
                "values": [{"sensor": "winsen", "variable": "pm25", "path": "a"}],
            },
            "timestamp.path",
        ),
        (
            {
                "timestamp": {"path": "ts", "format": "sin porcentaje"},
                "values": [{"sensor": "winsen", "variable": "pm25", "path": "a"}],
            },
            "timestamp.format",
        ),
        (
            {
                "timestamp": {"path": "ts", "format": "%Q"},
                "values": [{"sensor": "winsen", "variable": "pm25", "path": "a"}],
            },
            "timestamp.format",
        ),
        (
            {
                "timestamp": {"path": "ts"},
                "values": [{"sensor": "winsen", "variable": "pm25", "path": "a"}],
                "extra": 1,
            },
            "extra",
        ),
        (
            {
                "timestamp": {"path": "ts"},
                "station": {},
                "values": [{"sensor": "winsen", "variable": "pm25", "path": "a"}],
            },
            "station",
        ),
        (
            {
                "timestamp": {"path": "ts"},
                "values": [{"sensor": "winsen", "variable": "pm25", "path": "a"}],
                "errors": [{"sensor": "winsen"}],
            },
            "errors[0]",
        ),
    ],
)
def test_invalid_definitions_report_the_failing_field(raw, field):
    with pytest.raises(DefinitionError) as error:
        parse_definition(raw)
    assert field in error.value.problems, error.value.problems


def test_duplicated_values_and_error_codes_are_rejected():
    values = [
        {"sensor": "winsen", "variable": "pm25", "path": "a"},
        {"sensor": "winsen", "variable": "pm25", "path": "b"},
    ]
    with pytest.raises(DefinitionError) as error:
        parse_definition({"timestamp": {"path": "ts"}, "values": values})
    assert "values[1]" in error.value.problems
    with pytest.raises(DefinitionError) as error:
        parse_definition(
            {
                "timestamp": {"path": "ts"},
                "values": values[:1],
                "errors": [{"sensor": "winsen", "path": "e1"}, {"sensor": "winsen", "path": "e2"}],
            }
        )
    assert "errors[1]" in error.value.problems


def test_all_problems_are_reported_together():
    with pytest.raises(DefinitionError) as error:
        parse_definition({"timestamp": {"path": "a b"}, "values": [{"sensor": "x"}], "extra": 1})
    assert len(error.value.problems) >= 3


# -- intérprete --------------------------------------------------------------------------------


def test_a_homemade_message_is_normalized_to_the_contract():
    result = interpret(parse_definition(definition()), CASERA, "casera-07")
    assert result.message["station"] == "casera-07" and result.message["v"] == 1
    assert result.message["ts"] == "2026-11-18T14:30:00Z"  # convertida con el patrón indicado
    assert result.message["sensors"] == {
        # "8,5" -> 8.5; null se conserva; el código de error 0 significa "sin error" (contrato)
        "honeywell": {"pm25": 8.5, "pm10": 12.0, "pm1": None, "error_code": 0},
        "am2305b": {"temperature": 24.1, "humidity": 60.0},
    }
    assert VALIDATOR.is_valid(result.message)
    assert result.missing == [] and result.problems == []


def test_recognized_and_missing_values_are_listed():
    definition_ = definition(
        values=[
            {"sensor": "honeywell", "variable": "pm25", "path": "datos.hw.pm25"},
            {"sensor": "honeywell", "variable": "pm10", "path": "datos.hw.no_existe"},
        ],
        errors=[],
    )
    result = interpret(parse_definition(definition_), CASERA, "casera-07")
    assert result.recognized == [("honeywell", "pm25", 8.5)]
    assert result.missing == [("honeywell", "pm10", "datos.hw.no_existe")]


def test_non_numeric_values_are_reported_and_left_out():
    data = {
        "id": "x-1",
        "fecha": "18/11/2026 14:30:00",
        "datos": {"hw": {"pm25": "alto", "pm10": True, "pm1": [1]}},
    }
    d = definition(
        values=[
            {"sensor": "honeywell", "variable": "pm25", "path": "datos.hw.pm25"},
            {"sensor": "honeywell", "variable": "pm10", "path": "datos.hw.pm10"},
            {"sensor": "honeywell", "variable": "pm1", "path": "datos.hw.pm1"},
        ],
        errors=[],
    )
    result = interpret(parse_definition(d), data, "x-1")
    assert result.message["sensors"] == {}  # nada utilizable
    assert len(result.problems) == 3 and any("alto" in p for p in result.problems)


def test_error_codes_are_read_as_integers():
    data = {**CASERA, "datos": {**CASERA["datos"], "hw": {**CASERA["datos"]["hw"], "err": 3}}}
    result = interpret(parse_definition(definition()), data, "casera-07")
    assert result.message["sensors"]["honeywell"]["error_code"] == 3
    bad = {**CASERA, "datos": {**CASERA["datos"], "hw": {**CASERA["datos"]["hw"], "err": -2}}}
    assert any(
        "código de error" in p
        for p in interpret(parse_definition(definition()), bad, "casera-07").problems
    )


@pytest.mark.parametrize(
    "value,fmt,expected",
    [
        ("2026-11-18T14:30:00Z", "auto", "2026-11-18T14:30:00Z"),
        (1793025000, "auto", "1793025000"),  # época como número
        ("18/11/2026 14:30:00", "%d/%m/%Y %H:%M:%S", "2026-11-18T14:30:00Z"),
        (
            "18/11/2026",
            "%d/%m/%Y %H:%M:%S",
            "18/11/2026",
        ),  # no coincide: queda ilegible para la plataforma
        (None, "auto", ABSENT_TIMESTAMP),
        (True, "auto", ABSENT_TIMESTAMP),
    ],
)
def test_timestamp_text(value, fmt, expected):
    data = {"fecha": value, "h": 1}
    d = {
        "timestamp": {"path": "fecha", "format": fmt},
        "values": [{"sensor": "am2305b", "variable": "humidity", "path": "h"}],
    }
    assert interpret(parse_definition(d), data, "est-001").timestamp_raw == expected


def test_a_missing_timestamp_is_reported_and_left_unreadable_not_rejected():
    result = interpret(
        parse_definition(definition()), {"id": "casera-07", "datos": CASERA["datos"]}, "casera-07"
    )
    assert result.message["ts"] == ABSENT_TIMESTAMP
    assert any("marca de tiempo" in p for p in result.problems)
    assert VALIDATOR.is_valid(result.message)  # sigue siendo un mensaje utilizable (RN-33)


def test_without_a_station_path_the_topic_station_is_used():
    d = definition()
    del d["station"]
    assert interpret(parse_definition(d), CASERA, "casera-07").message["station"] == "casera-07"


def test_a_missing_station_path_is_reported():
    result = interpret(
        parse_definition(definition()), {"fecha": "x", "datos": CASERA["datos"]}, "casera-07"
    )
    assert result.station_found is False and result.message["station"] == ""


def test_a_sensor_with_every_value_missing_is_left_out_of_the_message():
    data = {"id": "x-1", "fecha": "18/11/2026 14:30:00", "datos": {"dht": {"t": 20, "h": 50}}}
    result = interpret(parse_definition(definition(errors=[])), data, "x-1")
    assert set(result.message["sensors"]) == {"am2305b"}  # honeywell no aparece: quedará Offline
