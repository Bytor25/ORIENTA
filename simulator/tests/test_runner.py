import json
from datetime import UTC, datetime, timedelta

import pytest

from idi_simulator.__main__ import main
from idi_simulator.faults import parse_fault
from idi_simulator.payloads import SimStation, default_station_codes
from idi_simulator.runner import DEFAULT_INTERVAL_SECONDS, Simulator

START = datetime(2026, 11, 18, 14, 0, 0, tzinfo=UTC)


class FakePublisher:
    def __init__(self):
        self.messages = []
        self.closed = False

    def publish(self, station, topic, payload):
        self.messages.append((station, topic, payload))

    def close(self):
        self.closed = True


class Clock:
    """Reloj falso: cada espera lo adelanta, sin dormir de verdad."""

    def __init__(self):
        self.now = START

    def now_fn(self):
        return self.now

    def sleep(self, seconds):
        self.now += timedelta(seconds=seconds)


def _simulator(faults=(), stations=5, interval=DEFAULT_INTERVAL_SECONDS):
    clock = Clock()
    publisher = FakePublisher()
    sim = Simulator(
        [SimStation(c, seed=1) for c in default_station_codes(stations)],
        publisher,
        faults=faults,
        interval=interval,
        now_fn=clock.now_fn,
        sleep_fn=clock.sleep,
        seed=1,
    )
    return sim, publisher


def test_default_interval_is_30_seconds():
    assert DEFAULT_INTERVAL_SECONDS == 30


def test_five_stations_publish_one_message_each_per_round(validator):
    sim, publisher = _simulator()
    total = sim.run(ticks=3)
    assert total == 15
    assert len(publisher.messages) == 15
    assert publisher.closed
    per_station = {}
    for station, topic, payload in publisher.messages:
        assert topic == f"idi-fr-05/v1/stations/{station}/readings"
        assert validator.is_valid(json.loads(payload))
        per_station[station] = per_station.get(station, 0) + 1
    assert set(per_station.values()) == {3}


def test_timestamps_advance_30_seconds_per_round():
    sim, publisher = _simulator(stations=1)
    sim.run(ticks=3)
    stamps = [json.loads(p)["ts"] for _, _, p in publisher.messages]
    assert stamps == [
        "2026-11-18T14:00:00Z",
        "2026-11-18T14:00:30Z",
        "2026-11-18T14:01:00Z",
    ]


def test_duration_limits_the_number_of_rounds():
    sim, publisher = _simulator(stations=1)
    sim.run(duration=90)
    assert len(publisher.messages) == 3  # t = 0, 30, 60


def test_offline_longer_than_60_seconds_stops_publishing():
    """HU-2.1.4: una estación sin conexión más de 60 s deja de publicar."""
    fault = parse_fault("est-002:offline:start=30:duration=90")
    sim, publisher = _simulator(faults=[fault], stations=3)
    sim.run(ticks=6)  # t = 0, 30, 60, 90, 120, 150
    stamps = [json.loads(p)["ts"] for s, _, p in publisher.messages if s == "est-002"]
    # Publica en t=0, 120 y 150; calla en 30, 60 y 90 (90 s sin mensajes).
    assert stamps == [
        "2026-11-18T14:00:00Z",
        "2026-11-18T14:02:00Z",
        "2026-11-18T14:02:30Z",
    ]
    # Las demás estaciones no se ven afectadas.
    assert sum(1 for s, _, _ in publisher.messages if s == "est-001") == 6


def test_a_fault_on_one_station_does_not_touch_the_others():
    fault = parse_fault("est-001:invalid_message:variant=not_json")
    sim, publisher = _simulator(faults=[fault], stations=2)
    sim.run(ticks=1)
    by_station = {s: p for s, _, p in publisher.messages}
    with pytest.raises(json.JSONDecodeError):
        json.loads(by_station["est-001"])
    assert json.loads(by_station["est-002"])["station"] == "est-002"


def test_overrides_can_push_a_variable_over_a_threshold():
    sim, publisher = _simulator(stations=1)
    sim.stations[0].set_override("pm25", 80)
    sim.run(ticks=1)
    message = json.loads(publisher.messages[0][2])
    assert message["sensors"]["honeywell"]["pm25"] == 80


def test_cli_dry_run_prints_valid_messages(capsys, validator):
    code = main(["--dry-run", "--stations", "2", "--ticks", "2", "--interval", "0", "--seed", "1"])
    assert code == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 4
    for line in lines:
        topic, payload = line.split(" ", 1)
        assert topic.startswith("idi-fr-05/v1/stations/est-00")
        assert validator.is_valid(json.loads(payload))


def test_cli_accepts_faults_and_overrides(capsys):
    code = main(
        [
            "--dry-run",
            "--stations",
            "1",
            "--ticks",
            "1",
            "--interval",
            "0",
            "--fault",
            "est-001:sensor_fault:sensor=honeywell",
            "--override",
            "temperature=45@est-001",
        ]
    )
    assert code == 0
    payload = capsys.readouterr().out.strip().split(" ", 1)[1]
    message = json.loads(payload)
    assert message["sensors"]["honeywell"]["pm25"] is None
    assert message["sensors"]["winsen"]["temperature"] == 45


@pytest.mark.parametrize(
    "args",
    [
        ["--dry-run", "--fault", "mal-formado"],
        ["--dry-run", "--override", "pm99=1"],
        ["--dry-run", "--override", "pm25=1@est-999"],
        ["--dry-run", "--stations", "0"],
    ],
)
def test_cli_reports_bad_arguments(args, capsys):
    assert main(args + ["--ticks", "1", "--interval", "0"]) == 2
    assert "Error" in capsys.readouterr().err
