"""HU-2.2.5: huecos "sin datos" y estaciones desconectadas; estado de la estación (RN-15)."""

from datetime import datetime, timedelta, timezone

from app.ingestion.gaps import DEFAULT_GAP_THRESHOLD, Gap, find_gaps
from app.ingestion.memory import MemoryStore
from app.ingestion.models import AlertKind, SensorState, StationState
from app.ingestion.monitor import DEFAULT_MAX_SILENCE, ConnectionMonitor
from app.ingestion.states import compute_station_state

T0 = datetime(2026, 11, 18, 14, 0, 0, tzinfo=timezone.utc)


def at(seconds: float) -> datetime:
    return T0 + timedelta(seconds=seconds)


# -- huecos ---------------------------------------------------------------------


def test_threshold_is_60_seconds():
    assert DEFAULT_GAP_THRESHOLD == timedelta(seconds=60)


def test_regular_30_second_messages_have_no_gaps():
    assert find_gaps(at(i * 30) for i in range(20)) == []


def test_losing_two_consecutive_sends_is_a_gap():
    arrivals = [at(0), at(30), at(60), at(150), at(180)]  # faltan 90 y 120
    assert find_gaps(arrivals) == [Gap(at(60), at(150))]


def test_losing_one_send_is_not_a_gap():
    # 0, 30, (60 perdido), 90: diferencia de 60 s, no supera el umbral
    assert find_gaps([at(0), at(30), at(90)]) == []


def test_gaps_are_measured_with_arrival_times_in_any_order():
    gaps = find_gaps([at(300), at(0), at(30), at(31)])
    assert gaps == [Gap(at(31), at(300))]
    assert gaps[0].duration == timedelta(seconds=269)


# -- estado de la estación ---------------------------------------------------------


def test_station_state_priority():
    ok, warn, off = SensorState.OK, SensorState.WARNING, SensorState.OFFLINE
    assert compute_station_state([ok, ok], has_data=True) is StationState.ACTIVE
    assert compute_station_state([ok, warn], has_data=True) is StationState.WARNING
    assert compute_station_state([warn, off], has_data=True) is StationState.ERROR
    assert compute_station_state([ok, off], has_data=True) is StationState.ERROR
    assert compute_station_state([ok, ok], has_data=False) is StationState.NO_DATA
    assert compute_station_state([], has_data=True) is StationState.NO_DATA


# -- desconexión --------------------------------------------------------------------


def _store_with_active_station(last_message_at):
    store = MemoryStore.demo(2)
    store.update_station(1, state=StationState.ACTIVE, last_message_at=last_message_at)
    return store


def test_default_max_silence_is_10_minutes():
    assert DEFAULT_MAX_SILENCE == timedelta(minutes=10)


def test_a_silent_station_becomes_no_data_with_one_alert():
    store = _store_with_active_station(at(0))
    monitor = ConnectionMonitor(store, store, store, now_fn=lambda: at(11 * 60))
    assert monitor.check() == ["est-001"]
    assert store.get_station("est-001").state is StationState.NO_DATA
    assert len(store.open_alerts(AlertKind.OFFLINE)) == 1
    # Otra revisión no repite la alerta ni cambia nada.
    assert monitor.check() == []
    assert len(store.alerts) == 1


def test_a_station_within_the_limit_stays_connected():
    store = _store_with_active_station(at(0))
    monitor = ConnectionMonitor(store, store, store, now_fn=lambda: at(10 * 60))
    assert monitor.check() == []
    assert store.get_station("est-001").state is StationState.ACTIVE
    assert store.alerts == []


def test_a_station_that_never_sent_does_not_raise_the_alert():
    store = MemoryStore.demo(1)  # NoData, sin mensajes
    monitor = ConnectionMonitor(store, store, store, now_fn=lambda: at(3600))
    assert monitor.check() == []
    assert store.alerts == []


def test_disabled_stations_are_not_monitored():
    store = MemoryStore.demo(1)
    store.update_station(1, state=StationState.INACTIVE, last_message_at=at(0))
    monitor = ConnectionMonitor(store, store, store, now_fn=lambda: at(3600))
    assert monitor.check() == []


def test_the_limit_is_configurable():
    store = _store_with_active_station(at(0))
    monitor = ConnectionMonitor(
        store, store, store, max_silence=timedelta(minutes=5), now_fn=lambda: at(6 * 60)
    )
    assert monitor.check() == ["est-001"]
