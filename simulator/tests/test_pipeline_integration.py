"""Integración F2.1 + F2.2: el simulador (con sus fallos) alimenta el pipeline
de validación del backend. Sin bróker ni base de datos (almacén en memoria)."""

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.ingestion.memory import MemoryStore  # noqa: E402
from app.ingestion.models import (  # noqa: E402
    AlertKind,
    Outcome,
    Reason,
    StationState,
    VariableLimits,
)
from app.ingestion.monitor import ConnectionMonitor  # noqa: E402
from app.ingestion.mqtt_client import IncomingMessage  # noqa: E402
from app.ingestion.pipeline import IngestionPipeline  # noqa: E402
from app.ingestion.topics import station_from_readings_topic  # noqa: E402
from idi_simulator.catalog import VARIABLES  # noqa: E402
from idi_simulator.faults import parse_fault  # noqa: E402
from idi_simulator.payloads import SimStation, default_station_codes  # noqa: E402
from idi_simulator.runner import Simulator  # noqa: E402

START = datetime(2026, 11, 18, 14, 0, 0, tzinfo=UTC)


class Clock:
    def __init__(self):
        self.now = START

    def now_fn(self):
        return self.now

    def sleep(self, seconds):
        self.now += timedelta(seconds=seconds)


class PipelinePublisher:
    """Entrega cada mensaje del simulador al pipeline con la hora de llegada del reloj falso."""

    def __init__(self, pipeline, clock):
        self.pipeline = pipeline
        self.clock = clock
        self.results = []

    def publish(self, station, topic, payload):
        message = IncomingMessage(
            topic, station_from_readings_topic(topic), payload.encode("utf-8"), self.clock.now
        )
        self.results.append((station, self.pipeline.handle(message)))

    def close(self):
        pass


def run(faults=(), stations=3, ticks=4, interval=30.0, limits=None, overrides=None):
    clock = Clock()
    store = MemoryStore.demo(stations)
    if limits:
        store._limits = limits
    pipeline = IngestionPipeline(store, store, store)
    publisher = PipelinePublisher(pipeline, clock)
    sim_stations = [SimStation(c, seed=1) for c in default_station_codes(stations)]
    for station in sim_stations:
        for variable, value in (overrides or {}).items():
            station.set_override(variable, value)
    sim = Simulator(
        sim_stations,
        publisher,
        faults=[parse_fault(f) for f in faults],
        interval=interval,
        now_fn=clock.now_fn,
        sleep_fn=clock.sleep,
        seed=1,
    )
    sim.run(ticks=ticks)
    return store, publisher, clock


def results_for(publisher, station):
    return [r for s, r in publisher.results if s == station]


def test_the_five_station_simulation_is_accepted_and_stored():
    store, publisher, _ = run(stations=5, ticks=3)
    assert len(publisher.results) == 15
    assert all(r.outcome is Outcome.ACCEPTED and not r.corrected for _, r in publisher.results)
    assert all(r.stored == 16 for _, r in publisher.results)
    assert len(store.readings) == 5 * 3 * 16
    assert store.alerts == [] and store.rejections == []
    assert {s.state for s in store.list_stations()} == {StationState.ACTIVE}


def test_simulated_values_stay_inside_the_simulation_limits_when_they_are_the_catalog_limits():
    limits = {v: VariableLimits(spec.low, spec.high) for v, spec in VARIABLES.items()}
    store, _, _ = run(stations=2, ticks=20, limits=limits)
    assert store.rejections == []
    assert len(store.readings) == 2 * 20 * 16


def test_a_threshold_override_arrives_as_stored_readings():
    store, _, _ = run(stations=1, ticks=1, overrides={"pm25": 80})
    pm25 = {r.value for r in store.readings.values() if r.variable == "pm25"}
    assert pm25 == {80.0}


@pytest.mark.parametrize("variant", ["no_timezone", "offset"])
def test_legible_alternative_timestamps_are_converted_and_flagged(variant):
    store, publisher, _ = run(
        stations=1, ticks=1, faults=[f"est-001:bad_timestamp:variant={variant}"]
    )
    [result] = results_for(publisher, "est-001")
    assert result.outcome is Outcome.ACCEPTED and result.corrected
    assert all(r.corrected for r in store.readings.values())
    # Se interpretó el mismo instante: la marca "alterna" era la hora real.
    assert {r.instant for r in store.readings.values()} == {START}


@pytest.mark.parametrize("variant", ["unreadable", "future", "past"])
def test_unreadable_future_and_old_timestamps_use_the_arrival_time(variant):
    store, publisher, _ = run(
        stations=1, ticks=1, faults=[f"est-001:bad_timestamp:variant={variant}"]
    )
    assert {r.instant for r in store.readings.values()} == {START}
    assert all(r.corrected for r in store.readings.values())
    assert len(store.open_alerts(AlertKind.INVALID_TIMESTAMP)) == 1


def test_a_whole_bad_timestamp_episode_raises_one_alert_and_closes_afterwards():
    store, _, _ = run(
        stations=1,
        ticks=6,
        faults=["est-001:bad_timestamp:variant=unreadable:start=30:duration=90"],
    )
    kinds = [a for a in store.alerts if a.kind is AlertKind.INVALID_TIMESTAMP]
    assert len(kinds) == 1  # ticks 30, 60 y 90: un solo episodio
    assert kinds[0].closed  # los ticks 120 y 150 traen marcas válidas


@pytest.mark.parametrize("variant", ["truncated", "not_json"])
def test_malformed_messages_are_rejected_without_affecting_other_stations(variant):
    store, publisher, _ = run(
        stations=2, ticks=2, faults=[f"est-001:invalid_message:variant={variant}"]
    )
    assert all(r.reason is Reason.INVALID_JSON for r in results_for(publisher, "est-001"))
    assert all(r.outcome is Outcome.ACCEPTED for r in results_for(publisher, "est-002"))
    assert {r.station_id for r in store.readings.values()} == {2}
    assert len(store.open_alerts(AlertKind.INVALID_MESSAGE)) == 1
    assert store.get_station("est-001").state is StationState.NO_DATA


def test_a_message_without_timestamp_fails_the_structure():
    _, publisher, _ = run(
        stations=1, ticks=1, faults=["est-001:invalid_message:variant=missing_field"]
    )
    assert results_for(publisher, "est-001")[0].reason is Reason.SCHEMA_INVALID


@pytest.mark.parametrize(
    "variant,dropped", [("unassigned_sensor", ("fantasma",)), ("unknown_variable", None)]
)
def test_unassigned_sensors_and_variables_are_dropped_and_the_rest_is_stored(variant, dropped):
    store, publisher, _ = run(
        stations=1, ticks=1, faults=[f"est-001:invalid_message:variant={variant}"]
    )
    [result] = results_for(publisher, "est-001")
    assert result.outcome is Outcome.ACCEPTED and result.dropped
    if dropped:
        assert result.dropped == dropped
    assert result.stored == 16
    assert len(store.open_alerts(AlertKind.INVALID_MESSAGE)) == 1


def test_out_of_range_values_are_not_stored_when_the_catalog_has_limits():
    limits = {v: VariableLimits(spec.low, spec.high) for v, spec in VARIABLES.items()}
    store, publisher, _ = run(
        stations=1, ticks=1, limits=limits, faults=["est-001:invalid_message:variant=out_of_range"]
    )
    [result] = results_for(publisher, "est-001")
    assert result.outcome is Outcome.ACCEPTED
    assert result.reason is Reason.OUT_OF_RANGE
    # El simulador corrompe el primer sensor (winsen): sus 11 valores se descartan.
    assert result.stored == 16 - 11
    assert not any(r.sensor == "winsen" for r in store.readings.values())


@pytest.mark.parametrize("kind", ["null", "error_code"])
def test_a_sensor_fault_leaves_the_station_in_error(kind):
    store, publisher, _ = run(
        stations=1, ticks=1, faults=[f"est-001:sensor_fault:sensor=honeywell:kind={kind}"]
    )
    [result] = results_for(publisher, "est-001")
    assert result.failed_sensors == ("honeywell",)
    assert store.get_station("est-001").state is StationState.ERROR
    assert not any(r.sensor == "honeywell" for r in store.readings.values())


def test_a_station_that_stops_leaves_a_gap_and_recovers():
    """Escenario 4 de la Feature (parte 1): se ve el hueco "sin datos" y la estación se recupera."""
    # 30 s por ronda: calla entre t=60 y t=840 (el fallo vale mientras t < 870) y vuelve a t=870.
    store, publisher, clock = run(
        stations=1,
        ticks=32,
        interval=30.0,
        faults=["est-001:offline:start=60:duration=810"],
    )
    arrivals = store.arrivals(1)
    from app.ingestion.gaps import find_gaps

    gaps = find_gaps(arrivals)
    assert len(gaps) == 1
    assert gaps[0].start == START + timedelta(seconds=30)
    assert gaps[0].end == START + timedelta(seconds=870)
    # La estación volvió a enviar: está activa y la alerta de desconexión se cerró.
    assert store.get_station("est-001").state is StationState.ACTIVE


def test_the_monitor_disconnects_a_station_that_stays_silent():
    """Escenario 4 de la Feature (parte 2): sin mensajes durante el tiempo máximo, queda desconectada."""
    store, _, clock = run(stations=1, ticks=3, faults=["est-001:offline:start=60:duration=100000"])
    last = store.get_station("est-001").last_message_at
    monitor = ConnectionMonitor(store, store, store, now_fn=lambda: last + timedelta(minutes=11))
    assert monitor.check() == ["est-001"]
    assert store.get_station("est-001").state is StationState.NO_DATA
    assert len(store.open_alerts(AlertKind.OFFLINE)) == 1
