import json
from datetime import datetime, timezone

import pytest

from idi_simulator.faults import (
    BAD_TIMESTAMP_VARIANTS,
    INVALID_MESSAGE_VARIANTS,
    Fault,
    apply_faults,
    parse_fault,
)
from idi_simulator.payloads import SimStation

NOW = datetime(2026, 11, 18, 14, 30, 0, tzinfo=timezone.utc)


@pytest.fixture
def message():
    return SimStation("est-001", seed=1).reading(NOW)


def test_parse_fault_with_window_and_options():
    fault = parse_fault("est-002:offline:start=30:duration=120")
    assert fault == Fault("est-002", "offline", 30.0, 120.0, {})
    other = parse_fault("est-004:sensor_fault:sensor=honeywell:kind=error_code:code=2")
    assert other.options == {"sensor": "honeywell", "kind": "error_code", "code": "2"}
    assert other.duration is None


@pytest.mark.parametrize(
    "spec",
    [
        "solo-estacion",
        "est-001:no-existe",
        "est-001:offline:start",
        "est-001:offline:duration=0",
        "est-001:offline:color=rojo",
        "est-001:bad_timestamp:variant=otra",
        "est-001:invalid_message:variant=otra",
        "est-001:sensor_fault:kind=otra",
    ],
)
def test_parse_fault_rejects_bad_specs(spec):
    with pytest.raises(ValueError):
        parse_fault(spec)


def test_fault_window_and_station_matching():
    fault = parse_fault("est-001:offline:start=30:duration=60")
    assert not fault.is_active(29.9)
    assert fault.is_active(30)
    assert fault.is_active(89.9)
    assert not fault.is_active(90)
    assert fault.matches("est-001") and not fault.matches("est-002")
    assert parse_fault("all:offline").matches("est-009")
    assert parse_fault("*:offline").matches("est-009")


def test_offline_station_publishes_nothing(message):
    assert apply_faults(message, [parse_fault("est-001:offline")], 0, NOW) == []


def test_no_faults_publishes_the_message_unchanged(message, validator):
    [payload] = apply_faults(message, [], 0, NOW)
    assert json.loads(payload) == message
    assert validator.is_valid(json.loads(payload))


def test_the_original_message_is_never_modified(message):
    before = json.dumps(message, sort_keys=True)
    apply_faults(message, [parse_fault("est-001:invalid_message:variant=out_of_range")], 0, NOW)
    apply_faults(message, [parse_fault("est-001:sensor_fault")], 0, NOW)
    assert json.dumps(message, sort_keys=True) == before


@pytest.mark.parametrize("variant", BAD_TIMESTAMP_VARIANTS)
def test_bad_timestamp_variants_change_only_ts(message, validator, variant):
    fault = parse_fault(f"est-001:bad_timestamp:variant={variant}")
    [payload] = apply_faults(message, [fault], 0, NOW)
    result = json.loads(payload)
    assert result["ts"] != message["ts"]
    assert result["sensors"] == message["sensors"]
    # No se rechaza en el esquema: la plataforma la convierte o la corrige (RN-33).
    assert validator.is_valid(result)


def test_bad_timestamp_future_and_past_are_far_from_now(message):
    [future] = apply_faults(message, [parse_fault("est-001:bad_timestamp:variant=future")], 0, NOW)
    [past] = apply_faults(message, [parse_fault("est-001:bad_timestamp:variant=past")], 0, NOW)
    assert json.loads(future)["ts"] == "2026-11-18T16:30:00Z"
    assert json.loads(past)["ts"] == "2026-11-15T14:30:00Z"


def test_bad_timestamp_cycles_variants_when_none_is_given(message):
    seen = {
        json.loads(
            apply_faults(message, [parse_fault("est-001:bad_timestamp")], tick, NOW)[0]
        )["ts"]
        for tick in range(len(BAD_TIMESTAMP_VARIANTS))
    }
    assert len(seen) == len(BAD_TIMESTAMP_VARIANTS)


def test_invalid_message_truncated_and_not_json_cannot_be_parsed(message):
    for variant in ("truncated", "not_json"):
        [payload] = apply_faults(
            message, [parse_fault(f"est-001:invalid_message:variant={variant}")], 0, NOW
        )
        with pytest.raises(json.JSONDecodeError):
            json.loads(payload)


def test_invalid_message_missing_field_fails_the_schema(message, validator):
    [payload] = apply_faults(
        message, [parse_fault("est-001:invalid_message:variant=missing_field")], 0, NOW
    )
    assert not validator.is_valid(json.loads(payload))


def test_invalid_message_unassigned_sensor_and_unknown_variable(message):
    [a] = apply_faults(
        message, [parse_fault("est-001:invalid_message:variant=unassigned_sensor")], 0, NOW
    )
    [b] = apply_faults(
        message, [parse_fault("est-001:invalid_message:variant=unknown_variable")], 0, NOW
    )
    assert "fantasma" in json.loads(a)["sensors"]
    assert any("pm99" in v for v in json.loads(b)["sensors"].values())


def test_invalid_message_out_of_range_is_well_formed_but_absurd(message, validator):
    [payload] = apply_faults(
        message, [parse_fault("est-001:invalid_message:variant=out_of_range")], 0, NOW
    )
    result = json.loads(payload)
    assert validator.is_valid(result)  # estructura válida: la plataforma valida el rango
    assert result["sensors"]["winsen"]["temperature"] == 500
    assert result["sensors"]["winsen"]["pm25"] == -999


def test_invalid_message_cycles_through_all_variants(message):
    payloads = {
        apply_faults(message, [parse_fault("est-001:invalid_message")], tick, NOW)[0]
        for tick in range(len(INVALID_MESSAGE_VARIANTS))
    }
    assert len(payloads) == len(INVALID_MESSAGE_VARIANTS)


def test_sensor_fault_null_reports_missing_values(message, validator):
    [payload] = apply_faults(
        message, [parse_fault("est-001:sensor_fault:sensor=honeywell")], 0, NOW
    )
    result = json.loads(payload)
    assert result["sensors"]["honeywell"] == {"pm10": None, "pm25": None, "pm1": None}
    assert result["sensors"]["am2305b"] == message["sensors"]["am2305b"]
    assert validator.is_valid(result)


def test_sensor_fault_with_error_code(message, validator):
    [payload] = apply_faults(
        message,
        [parse_fault("est-001:sensor_fault:sensor=honeywell:kind=error_code:code=7")],
        0,
        NOW,
    )
    honeywell = json.loads(payload)["sensors"]["honeywell"]
    assert honeywell["error_code"] == 7
    assert honeywell["pm25"] is None
    assert validator.is_valid(json.loads(payload))


def test_faults_combine(message):
    faults = [
        parse_fault("est-001:sensor_fault:sensor=honeywell"),
        parse_fault("est-001:bad_timestamp:variant=future"),
    ]
    [payload] = apply_faults(message, faults, 0, NOW)
    result = json.loads(payload)
    assert result["ts"] == "2026-11-18T16:30:00Z"
    assert result["sensors"]["honeywell"]["pm25"] is None
