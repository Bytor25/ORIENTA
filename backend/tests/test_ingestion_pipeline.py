"""HU-2.2.1 a HU-2.2.4: recepción, validación y almacenamiento de lecturas."""

import json
from datetime import UTC, datetime, timedelta

import pytest

from app.ingestion.memory import MemoryStore
from app.ingestion.models import (
    AlertKind,
    Outcome,
    Reason,
    SensorState,
    StationState,
    VariableLimits,
)
from app.ingestion.monitor import ConnectionMonitor
from app.ingestion.mqtt_client import IncomingMessage
from app.ingestion.pipeline import IngestionPipeline
from app.ingestion.topics import readings_topic

NOW = datetime(2026, 11, 18, 14, 30, 5, tzinfo=UTC)

WINSEN = {
    "temperature": 24.1,
    "humidity": 61.2,
    "co2": 612,
    "co": 0.4,
    "o3": 0.02,
    "ch2o": 0.01,
    "no2": 0.03,
    "tvoc": 0.12,
    "pm10": 14,
    "pm25": 9,
    "pm1": 6,
}


def message_for(station="est-001", ts="2026-11-18T14:30:00Z", sensors=None, **extra):
    body = {
        "v": 1,
        "station": station,
        "ts": ts,
        "sensors": sensors
        if sensors is not None
        else {
            "winsen": dict(WINSEN),
            "honeywell": {"pm10": 13, "pm25": 8, "pm1": 5},
            "am2305b": {"temperature": 24.3, "humidity": 60.8},
        },
        **extra,
    }
    return body


def incoming(
    body=None, topic_station="est-001", received_at=NOW, raw: bytes | None = None, topic=None
):
    payload = raw if raw is not None else json.dumps(body).encode("utf-8")
    return IncomingMessage(
        topic=topic or readings_topic(topic_station),
        station=topic_station,
        payload=payload,
        received_at=received_at,
    )


@pytest.fixture
def store():
    return MemoryStore.demo(3)


@pytest.fixture
def pipeline(store):
    return IngestionPipeline(store, store, store)


# -- HU-2.2.1: almacenar --------------------------------------------------------------


def test_a_valid_message_stores_each_value_with_station_sensor_variable_and_time(pipeline, store):
    result = pipeline.handle(incoming(message_for()))
    assert result.outcome is Outcome.ACCEPTED
    assert result.stored == 16  # 11 + 3 + 2
    assert not result.corrected
    keys = {(r.sensor, r.variable) for r in store.readings.values()}
    assert ("winsen", "pm25") in keys and ("honeywell", "pm25") in keys
    assert ("am2305b", "temperature") in keys
    instants = {r.instant for r in store.readings.values()}
    assert instants == {datetime(2026, 11, 18, 14, 30, 0, tzinfo=UTC)}
    assert all(r.station_id == 1 and not r.corrected for r in store.readings.values())


def test_the_original_value_is_kept_without_rounding(pipeline, store):
    body = message_for(sensors={"am2305b": {"temperature": 24.123456789, "humidity": 60.0}})
    pipeline.handle(incoming(body))
    values = {r.variable: r.value for r in store.readings.values()}
    assert values["temperature"] == 24.123456789


def test_a_repeated_message_does_not_duplicate_readings(pipeline, store):
    msg = incoming(message_for())
    pipeline.handle(msg)
    pipeline.handle(msg)  # QoS 1 puede entregar dos veces
    assert len(store.readings) == 16


def test_a_valid_message_moves_the_station_out_of_no_data(pipeline, store):
    assert store.get_station("est-001").state is StationState.NO_DATA
    result = pipeline.handle(incoming(message_for()))
    assert result.station_state is StationState.ACTIVE
    station = store.get_station("est-001")
    assert station.state is StationState.ACTIVE
    assert station.last_message_at == NOW
    assert store.first_message_at[1] == NOW
    assert set(store.sensor_states[1].values()) == {SensorState.OK}


def test_every_message_is_recorded_as_a_reception(pipeline, store):
    pipeline.handle(incoming(message_for()))
    assert store.arrivals(1) == [NOW]


# -- HU-2.2.2: estructura, origen y sensores --------------------------------------------


def test_a_message_that_does_not_follow_the_format_is_rejected_with_a_reason(pipeline, store):
    body = message_for()
    del body["ts"]
    result = pipeline.handle(incoming(body))
    assert result.outcome is Outcome.REJECTED
    assert result.reason is Reason.SCHEMA_INVALID
    assert store.readings == {}
    [rejection] = store.rejections
    assert rejection.reason.startswith("schema_invalid")
    assert rejection.station_code == "est-001"
    assert "ts" in rejection.reason


def test_invalid_json_is_rejected_and_the_fragment_is_kept(pipeline, store):
    result = pipeline.handle(incoming(raw=b'{"v": 1, "station": "est-0'))
    assert result.reason is Reason.INVALID_JSON
    assert store.rejections[0].fragment.startswith('{"v": 1')


def test_a_message_that_is_not_utf8_is_rejected(pipeline, store):
    assert pipeline.handle(incoming(raw=b"\xff\xfe{}")).reason is Reason.INVALID_JSON


def test_an_oversized_message_is_rejected(pipeline, store):
    big = message_for(sensors={"am2305b": {"temperature": 1, "humidity": 1}}, note="x" * 5000)
    result = pipeline.handle(incoming(big))
    assert result.reason is Reason.TOO_LARGE
    assert len(store.rejections[0].fragment) <= 512


def test_an_unregistered_station_is_rejected_and_recorded_without_an_alert(pipeline, store):
    result = pipeline.handle(incoming(message_for("est-999"), topic_station="est-999"))
    assert result.outcome is Outcome.REJECTED
    assert result.reason is Reason.STATION_NOT_REGISTERED
    assert store.rejections[0].station_id is None
    assert store.alerts == []
    assert store.readings == {}


@pytest.mark.parametrize(
    "state", [StationState.INACTIVE, StationState.HIDDEN, StationState.DELETED]
)
def test_a_station_that_is_not_listened_to_stores_nothing_and_raises_no_alerts(
    pipeline, store, state
):
    """RN-38."""
    store.update_station(1, state=state)
    result = pipeline.handle(incoming(message_for()))
    assert result.reason is Reason.STATION_NOT_LISTENING
    assert store.readings == {}
    assert store.alerts == []
    assert store.get_station("est-001").state is state  # no se recalcula


def test_the_station_in_the_message_must_match_the_topic(pipeline, store):
    result = pipeline.handle(incoming(message_for("est-002"), topic_station="est-001"))
    assert result.reason is Reason.IDENTITY_MISMATCH
    assert store.readings == {}
    assert store.get_station("est-002").state is StationState.NO_DATA


def test_unassigned_sensors_are_not_stored_but_the_rest_is(pipeline, store):
    body = message_for()
    body["sensors"]["fantasma"] = {"pm25": 10}
    result = pipeline.handle(incoming(body))
    assert result.outcome is Outcome.ACCEPTED
    assert result.dropped == ("fantasma",)
    assert result.stored == 16
    assert all(r.sensor != "fantasma" for r in store.readings.values())
    assert any("unassigned_sensors" in r.reason for r in store.rejections)
    assert len(store.open_alerts(AlertKind.INVALID_MESSAGE)) == 1


def test_unassigned_variables_are_dropped(pipeline, store):
    body = message_for()
    body["sensors"]["honeywell"]["pm99"] = 1.0
    result = pipeline.handle(incoming(body))
    assert result.dropped == ("honeywell.pm99",)
    assert all(r.variable != "pm99" for r in store.readings.values())
    assert result.stored == 16


def test_a_message_with_only_unassigned_sensors_is_rejected(pipeline, store):
    body = message_for(sensors={"fantasma": {"pm25": 10}})
    result = pipeline.handle(incoming(body))
    assert result.outcome is Outcome.REJECTED
    assert result.reason is Reason.NO_ASSIGNED_SENSORS


def test_a_rejected_message_raises_one_informative_alert_per_episode(pipeline, store):
    for _ in range(5):
        pipeline.handle(incoming(raw=b"no es json"))
    assert len(store.open_alerts(AlertKind.INVALID_MESSAGE)) == 1
    assert len(store.rejections) == 5  # cada rechazo se registra
    # Un mensaje válido cierra el episodio; el siguiente problema abre otra alerta.
    pipeline.handle(incoming(message_for()))
    assert store.open_alerts(AlertKind.INVALID_MESSAGE) == []
    pipeline.handle(incoming(raw=b"otra vez"))
    assert len(store.open_alerts(AlertKind.INVALID_MESSAGE)) == 1
    assert len(store.alerts) == 2


def test_a_failing_station_does_not_affect_the_others(pipeline, store):
    pipeline.handle(incoming(raw=b"basura", topic_station="est-001"))
    result = pipeline.handle(incoming(message_for("est-002"), topic_station="est-002"))
    assert result.outcome is Outcome.ACCEPTED
    assert store.get_station("est-002").state is StationState.ACTIVE
    assert store.get_station("est-001").state is StationState.NO_DATA
    assert {r.station_id for r in store.readings.values()} == {2}


def test_a_topic_outside_the_contract_is_discarded(pipeline, store):
    msg = IncomingMessage("otro/tema", None, b"{}", NOW)
    result = pipeline.handle(msg)
    assert result.outcome is Outcome.DISCARDED
    assert store.rejections == [] and store.alerts == []


# -- HU-2.2.4: marca de tiempo -------------------------------------------------------------


def test_an_iso_timestamp_is_accepted_without_correction(pipeline, store):
    result = pipeline.handle(incoming(message_for(ts="2026-11-18T14:30:00Z")))
    assert not result.corrected
    assert store.alerts == []


def test_a_legible_other_format_is_converted_and_the_reading_is_marked(pipeline, store):
    result = pipeline.handle(incoming(message_for(ts="18/11/2026 14:30:00")))
    assert result.corrected
    assert all(r.corrected for r in store.readings.values())
    assert {r.instant for r in store.readings.values()} == {
        datetime(2026, 11, 18, 14, 30, 0, tzinfo=UTC)
    }


@pytest.mark.parametrize("ts", ["ayer a las tres", "2031-01-01T00:00:00Z", "2026-11-15T14:30:00Z"])
def test_an_unreadable_future_or_old_timestamp_uses_the_arrival_time(pipeline, store, ts):
    result = pipeline.handle(incoming(message_for(ts=ts)))
    assert result.corrected
    assert {r.instant for r in store.readings.values()} == {NOW}
    assert all(r.corrected for r in store.readings.values())


def test_a_bad_timestamp_episode_raises_a_single_alert_until_it_is_fixed(pipeline, store):
    for i in range(4):
        received = NOW + timedelta(seconds=30 * i)
        pipeline.handle(incoming(message_for(ts="ilegible"), received_at=received))
    assert len(store.open_alerts(AlertKind.INVALID_TIMESTAMP)) == 1
    assert len(store.alerts) == 1
    # La estación vuelve a enviar marcas válidas: la alerta se cierra.
    good = NOW + timedelta(minutes=3)
    pipeline.handle(incoming(message_for(ts=good.strftime("%Y-%m-%dT%H:%M:%SZ")), received_at=good))
    assert store.open_alerts(AlertKind.INVALID_TIMESTAMP) == []
    # Si vuelve a fallar, es otro episodio.
    later = NOW + timedelta(minutes=4)
    pipeline.handle(incoming(message_for(ts="otra vez"), received_at=later))
    assert len(store.open_alerts(AlertKind.INVALID_TIMESTAMP)) == 1
    assert len(store.alerts) == 2


def test_the_alert_keeps_the_timestamp_that_was_received(pipeline, store):
    pipeline.handle(incoming(message_for(ts="ayer a las tres")))
    [alert] = store.open_alerts(AlertKind.INVALID_TIMESTAMP)
    assert alert.evidence["received_ts"] == "ayer a las tres"


# -- HU-2.2.3: valores -----------------------------------------------------------------------


def test_a_value_outside_the_physical_range_is_not_stored():
    limits = {"temperature": VariableLimits(low=-40, high=80)}
    store = MemoryStore.demo(1)
    store._limits = limits
    pipeline = IngestionPipeline(store, store, store)
    body = message_for(sensors={"am2305b": {"temperature": 500, "humidity": 60}})
    result = pipeline.handle(incoming(body))
    assert result.outcome is Outcome.ACCEPTED
    assert result.reason is Reason.OUT_OF_RANGE
    assert {r.variable for r in store.readings.values()} == {"humidity"}
    assert any("out_of_range" in r.reason for r in store.rejections)


def test_range_is_not_checked_when_the_catalog_has_no_limits(pipeline, store):
    body = message_for(sensors={"am2305b": {"temperature": 500, "humidity": 60}})
    pipeline.handle(incoming(body))
    assert len(store.readings) == 2  # sin límites definidos no se descarta nada


def test_a_null_value_puts_the_sensor_offline_and_is_not_stored_as_a_measurement(pipeline, store):
    body = message_for()
    body["sensors"]["honeywell"] = {"pm10": None, "pm25": None, "pm1": None}
    result = pipeline.handle(incoming(body))
    assert result.failed_sensors == ("honeywell",)
    assert result.station_state is StationState.ERROR
    assert store.sensor_states[1]["honeywell"] is SensorState.OFFLINE
    assert store.sensor_states[1]["winsen"] is SensorState.OK
    assert not any(r.sensor == "honeywell" for r in store.readings.values())
    assert result.stored == 13


def test_an_error_code_puts_the_sensor_offline(pipeline, store):
    body = message_for()
    body["sensors"]["honeywell"] = {"error_code": 2, "pm10": None, "pm25": None, "pm1": None}
    result = pipeline.handle(incoming(body))
    assert result.failed_sensors == ("honeywell",)
    assert result.station_state is StationState.ERROR


def test_a_sentinel_value_is_a_sensor_failure_and_is_not_graphed():
    store = MemoryStore.demo(1)
    store._limits = {"pm25": VariableLimits(sentinels=frozenset({-1.0}))}
    pipeline = IngestionPipeline(store, store, store)
    body = message_for()
    body["sensors"]["honeywell"]["pm25"] = -1
    result = pipeline.handle(incoming(body))
    assert result.failed_sensors == ("honeywell",)
    assert not any(
        r.sensor == "honeywell" and r.variable == "pm25" for r in store.readings.values()
    )


def test_minus_one_is_a_normal_value_when_it_is_not_a_sentinel(pipeline, store):
    body = message_for(sensors={"am2305b": {"temperature": -1, "humidity": 60}})
    pipeline.handle(incoming(body))
    assert {r.value for r in store.readings.values() if r.variable == "temperature"} == {-1.0}


def test_an_assigned_sensor_that_sends_nothing_is_offline(pipeline, store):
    body = message_for(sensors={"am2305b": {"temperature": 24, "humidity": 60}})
    result = pipeline.handle(incoming(body))
    assert store.sensor_states[1]["winsen"] is SensorState.OFFLINE
    assert store.sensor_states[1]["honeywell"] is SensorState.OFFLINE
    assert result.station_state is StationState.ERROR


# -- reconexión ----------------------------------------------------------------------------------


def test_a_message_after_a_disconnection_closes_the_alert_and_restores_the_state(pipeline, store):
    pipeline.handle(incoming(message_for()))
    monitor = ConnectionMonitor(store, store, store, now_fn=lambda: NOW + timedelta(minutes=11))
    assert monitor.check() == ["est-001"]
    assert store.get_station("est-001").state is StationState.NO_DATA
    assert len(store.open_alerts(AlertKind.OFFLINE)) == 1

    back = NOW + timedelta(minutes=12)
    pipeline.handle(incoming(message_for(ts=back.strftime("%Y-%m-%dT%H:%M:%SZ")), received_at=back))
    assert store.get_station("est-001").state is StationState.ACTIVE
    assert store.open_alerts(AlertKind.OFFLINE) == []
