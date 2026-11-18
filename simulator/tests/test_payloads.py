import json
import re
from datetime import datetime, timezone

import pytest

from idi_simulator.catalog import DEFAULT_SENSORS, SENSORS, VARIABLES, values_per_message
from idi_simulator.payloads import (
    SimStation,
    default_station_codes,
    format_ts,
    readings_topic,
    status_topic,
)

NOW = datetime(2026, 11, 18, 14, 30, 0, tzinfo=timezone.utc)


def test_topics_follow_the_contract():
    assert readings_topic("est-001") == "idi-fr-05/v1/stations/est-001/readings"
    assert status_topic("est-001") == "idi-fr-05/v1/stations/est-001/status"


def test_timestamp_is_iso_8601_utc_with_z():
    local = datetime.fromisoformat("2026-11-18T09:30:00-05:00")
    assert format_ts(local) == "2026-11-18T14:30:00Z"


def test_default_station_codes_match_the_contract_pattern(validator):
    codes = default_station_codes(5)
    assert codes == ["est-001", "est-002", "est-003", "est-004", "est-005"]
    pattern = validator.schema["properties"]["station"]["pattern"]
    assert all(re.fullmatch(pattern, c) for c in codes)
    with pytest.raises(ValueError):
        default_station_codes(0)


def test_message_has_16_values_with_the_three_initial_sensors():
    assert values_per_message() == 16
    message = SimStation("est-001", seed=1).reading(NOW)
    assert set(message["sensors"]) == set(DEFAULT_SENSORS)
    total = sum(len(v) for v in message["sensors"].values())
    assert total == 16


def test_message_validates_against_the_contract(validator):
    station = SimStation("est-001", seed=1)
    for i in range(200):
        message = station.reading(NOW.replace(minute=i % 60))
        assert validator.is_valid(message), list(validator.iter_errors(message))
        json.dumps(message)  # serializable


def test_values_stay_inside_the_simulation_limits():
    station = SimStation("est-001", seed=7)
    for _ in range(2000):
        message = station.reading(NOW)
        for sensor, values in message["sensors"].items():
            for variable, value in values.items():
                spec = VARIABLES[variable]
                assert spec.low <= value <= spec.high, (sensor, variable, value)


def test_same_seed_gives_the_same_messages_and_different_stations_differ():
    a1 = SimStation("est-001", seed=3).reading(NOW)
    a2 = SimStation("est-001", seed=3).reading(NOW)
    b = SimStation("est-002", seed=3).reading(NOW)
    assert a1 == a2
    assert a1["sensors"] != b["sensors"]


def test_override_forces_a_variable_in_every_sensor_that_measures_it():
    station = SimStation("est-001", seed=1)
    station.set_override("pm25", 80)
    message = station.reading(NOW)
    assert message["sensors"]["winsen"]["pm25"] == 80
    assert message["sensors"]["honeywell"]["pm25"] == 80
    station.set_override("pm25", None)
    assert station.reading(NOW)["sensors"]["honeywell"]["pm25"] != 80


def test_unknown_sensor_or_variable_is_rejected():
    with pytest.raises(ValueError):
        SimStation("est-001", sensors=("no-existe",))
    with pytest.raises(ValueError):
        SimStation("est-001").set_override("pm99", 1)


def test_a_station_can_have_a_subset_of_sensors(validator):
    message = SimStation("casera-07", sensors=("am2305b",), seed=1).reading(NOW)
    assert list(message["sensors"]) == ["am2305b"]
    assert set(message["sensors"]["am2305b"]) == set(SENSORS["am2305b"])
    assert validator.is_valid(message)
