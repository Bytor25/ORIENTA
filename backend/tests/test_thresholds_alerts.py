"""F2.6: umbrales, estado de sensores y estaciones, y alertas por umbral (HU-2.6.1 y HU-2.6.2)."""

import json
from datetime import UTC, datetime, timedelta

import pytest
import sqlalchemy as sa

from app.db import tables as t
from app.db.store import SqlStore
from app.ingestion.memory import MemoryStore
from app.ingestion.models import (
    AlertKind,
    AlertLevel,
    Outcome,
    SensorState,
    StationState,
    Threshold,
)
from app.ingestion.mqtt_client import IncomingMessage
from app.ingestion.pipeline import IngestionPipeline
from app.ingestion.thresholds import NO_LEVEL, level_for, station_alert_level
from app.ingestion.topics import readings_topic
from app.stations.models import NewStation

START = datetime(2026, 11, 18, 14, 0, 0, tzinfo=UTC)
PM25 = Threshold(warning=35.0, critical=75.0)


def message(code="est-001", pm25=10, *, when=START, honeywell=None, extra=None):
    sensors = {
        "honeywell": honeywell if honeywell is not None else {"pm10": 20, "pm25": pm25, "pm1": 5},
        "am2305b": {"temperature": 24.0, "humidity": 60.0},
        **(extra or {}),
    }
    body = {"v": 1, "station": code, "ts": when.strftime("%Y-%m-%dT%H:%M:%SZ"), "sensors": sensors}
    return IncomingMessage(readings_topic(code), code, json.dumps(body).encode(), when)


@pytest.fixture
def memory():
    store = MemoryStore()
    sensors = {
        "honeywell": frozenset({"pm10", "pm25", "pm1"}),
        "am2305b": frozenset({"temperature", "humidity"}),
    }
    store.add_station(1, "est-001", sensors)
    store.add_station(2, "est-002", sensors)
    store.set_threshold("pm25", PM25.warning, PM25.critical)
    return store


@pytest.fixture
def pipeline(memory):
    return IngestionPipeline(memory, memory, memory)


def at(seconds):
    return START + timedelta(seconds=seconds)


# -- nivel de un valor (RN-10) -----------------------------------------------------------------


@pytest.mark.parametrize(
    "value,expected",
    [
        (0, None),
        (35.0, None),  # igual al umbral: no lo supera
        (35.1, AlertLevel.WARNING),
        (75.0, AlertLevel.WARNING),  # igual al crítico: sigue siendo advertencia
        (75.1, AlertLevel.CRITICAL),
        (1000, AlertLevel.CRITICAL),
    ],
)
def test_level_for_a_value(value, expected):
    assert level_for(value, PM25) is expected


def test_a_variable_without_thresholds_never_alerts():
    assert level_for(10_000, None) is None


def test_the_station_level_is_the_highest_among_its_variables():
    warning, critical = AlertLevel.WARNING, AlertLevel.CRITICAL
    assert station_alert_level([]) == NO_LEVEL
    assert station_alert_level([None, None]) == NO_LEVEL
    assert station_alert_level([None, warning]) == "Warning"
    assert station_alert_level([warning, critical, None]) == "Critical"


# -- HU-2.6.2: alertas por umbral -----------------------------------------------------------------


def test_a_value_over_the_warning_threshold_raises_a_warning_alert(pipeline, memory):
    pipeline.handle(message(pm25=50, when=at(0)))
    [alert] = memory.open_alerts(AlertKind.THRESHOLD_WARNING)
    assert alert.level is AlertLevel.WARNING and alert.station_id == 1
    assert (alert.sensor, alert.variable) == ("honeywell", "pm25")
    assert "pm25" in alert.description and "50" in alert.description and "35" in alert.description
    assert memory.open_alerts(AlertKind.THRESHOLD_CRITICAL) == []


def test_a_value_over_the_critical_threshold_raises_a_critical_alert(pipeline, memory):
    pipeline.handle(message(pm25=90, when=at(0)))
    [alert] = memory.open_alerts(AlertKind.THRESHOLD_CRITICAL)
    assert (
        alert.level is AlertLevel.CRITICAL
        and "crítico" in alert.description
        and "75" in alert.description
    )
    assert memory.open_alerts(AlertKind.THRESHOLD_WARNING) == []


def test_a_variable_without_thresholds_does_not_alert(pipeline, memory):
    pipeline.handle(
        message(pm25=10, honeywell={"pm10": 5000, "pm25": 10, "pm1": 5}, when=at(0))
    )  # pm10 sin umbral
    assert memory.alerts == []


def test_a_normal_value_raises_nothing(pipeline, memory):
    pipeline.handle(message(pm25=35, when=at(0)))
    assert memory.alerts == []


def test_one_alert_per_episode_not_one_per_reading(pipeline, memory):
    for i in range(10):
        pipeline.handle(
            message(pm25=50 + i, when=at(30 * i))
        )  # 10 lecturas seguidas sobre el umbral
    assert len(memory.alerts) == 1 and len(memory.open_alerts()) == 1


def test_the_alert_closes_when_the_value_returns_to_normal_and_a_new_episode_opens_another(
    pipeline, memory
):
    pipeline.handle(message(pm25=50, when=at(0)))
    pipeline.handle(message(pm25=20, when=at(30)))
    assert memory.open_alerts() == [] and len(memory.alerts) == 1 and memory.alerts[0].closed
    pipeline.handle(message(pm25=60, when=at(60)))
    assert len(memory.alerts) == 2 and len(memory.open_alerts()) == 1


def test_escalating_from_warning_to_critical_closes_the_old_alert_and_opens_the_new(
    pipeline, memory
):
    pipeline.handle(message(pm25=50, when=at(0)))
    pipeline.handle(message(pm25=90, when=at(30)))
    assert [(a.level, a.closed) for a in memory.alerts] == [
        (AlertLevel.WARNING, True),
        (AlertLevel.CRITICAL, False),
    ]


def test_dropping_from_critical_to_warning_closes_the_critical_and_opens_a_warning(
    pipeline, memory
):
    pipeline.handle(message(pm25=90, when=at(0)))
    pipeline.handle(message(pm25=50, when=at(30)))
    assert [(a.level, a.closed) for a in memory.alerts] == [
        (AlertLevel.CRITICAL, True),
        (AlertLevel.WARNING, False),
    ]


def test_each_sensor_and_variable_has_its_own_alert(pipeline, memory):
    memory.set_threshold("pm10", 50, 100)
    pipeline.handle(message(honeywell={"pm10": 120, "pm25": 50, "pm1": 5}, when=at(0)))
    assert {(a.variable, a.level) for a in memory.open_alerts()} == {
        ("pm25", AlertLevel.WARNING),
        ("pm10", AlertLevel.CRITICAL),
    }


def test_the_same_variable_in_two_sensors_alerts_separately(pipeline, memory):
    memory.set_threshold("temperature", 30, 40)
    hot = {"temperature": 35, "humidity": 50}
    pipeline.handle(
        message(extra={"am2305b": hot}, honeywell={"pm10": 1, "pm25": 1, "pm1": 1}, when=at(0))
    )
    assert {(a.sensor, a.variable) for a in memory.open_alerts()} == {("am2305b", "temperature")}


def test_stations_alert_independently(pipeline, memory):
    pipeline.handle(message("est-001", pm25=90, when=at(0)))
    pipeline.handle(message("est-002", pm25=10, when=at(0)))
    assert [a.station_id for a in memory.open_alerts()] == [1]


def test_a_station_threshold_overrides_the_global_one(pipeline, memory):
    memory.set_threshold("pm25", 100, 200, station_id=2)  # est-002 es menos estricta
    pipeline.handle(message("est-001", pm25=50, when=at(0)))
    pipeline.handle(message("est-002", pm25=50, when=at(0)))
    assert [a.station_id for a in memory.open_alerts()] == [1]


def test_removing_the_threshold_closes_the_open_alert_on_the_next_reading(pipeline, memory):
    pipeline.handle(message(pm25=90, when=at(0)))
    memory._thresholds.clear()
    pipeline.handle(message(pm25=90, when=at(30)))
    assert memory.open_alerts() == []


def test_a_sensor_that_stops_reporting_keeps_its_open_alert(pipeline, memory):
    """Sin lectura nueva no hay información para cerrarla."""
    pipeline.handle(message(pm25=90, when=at(0)))
    pipeline.handle(message(honeywell={"pm10": None, "pm25": None, "pm1": None}, when=at(30)))
    assert len(memory.open_alerts()) == 1


def test_the_evidence_is_a_snapshot_of_the_last_readings_in_the_band(pipeline, memory):
    """V-17: Warning = entre advertencia y crítico; Critical = sobre el crítico; máximo 10."""
    for i in range(12):  # 12 lecturas en la banda de advertencia, para ver el tope de 10
        pipeline.handle(message(pm25=36 + i, when=at(30 * i)))
    warning = next(a for a in memory.alerts if a.level is AlertLevel.WARNING)
    # La foto se tomó al abrir la alerta (primera lectura): solo contenía ese valor.
    assert [r["value"] for r in warning.evidence["readings"]] == [36.0]
    assert warning.evidence["level"] == "Warning" and warning.evidence["threshold"] == 35.0
    pipeline.handle(message(pm25=80, when=at(400)))
    critical = next(a for a in memory.alerts if a.level is AlertLevel.CRITICAL)
    assert [r["value"] for r in critical.evidence["readings"]] == [
        80.0
    ]  # solo lo que supera el crítico
    # Lecturas posteriores no cambian la evidencia ya guardada.
    pipeline.handle(message(pm25=85, when=at(430)))
    assert [r["value"] for r in critical.evidence["readings"]] == [80.0]


def test_the_evidence_keeps_at_most_ten_readings_newest_first(memory):
    for _ in range(15):
        memory.save_readings([])  # sin efecto: asegura que la API acepta listas vacías
    from app.ingestion.models import ReadingRow

    memory.save_readings([ReadingRow(1, "honeywell", "pm25", at(i), 40.0 + i) for i in range(15)])
    readings = memory.recent_readings(1, "honeywell", "pm25", 35.0, 75.0, 10)
    assert len(readings) == 10
    assert [v for _, v in readings] == [54.0 - i for i in range(10)]  # la más reciente primero


# -- HU-2.6.1: estados -------------------------------------------------------------------------------


def test_a_sensor_over_a_threshold_is_warning_and_so_is_the_station(pipeline, memory):
    result = pipeline.handle(message(pm25=50, when=at(0)))
    assert result.sensor_states["honeywell"] is SensorState.WARNING
    assert result.sensor_states["am2305b"] is SensorState.OK
    assert result.station_state is StationState.WARNING
    assert memory.get_station("est-001").state is StationState.WARNING


def test_a_critical_value_also_leaves_the_sensor_in_warning(pipeline):
    """No existe un estado *Critical* de sensor (PA-31 a)."""
    result = pipeline.handle(message(pm25=90, when=at(0)))
    assert result.sensor_states["honeywell"] is SensorState.WARNING


def test_an_offline_sensor_makes_the_station_error_even_with_another_in_warning(pipeline):
    result = pipeline.handle(
        message(pm25=90, extra={"am2305b": {"temperature": None, "humidity": None}}, when=at(0))
    )
    assert result.sensor_states == {
        "honeywell": SensorState.WARNING,
        "am2305b": SensorState.OFFLINE,
    }
    assert result.station_state is StationState.ERROR  # Error tiene prioridad sobre Warning (RN-15)


def test_the_station_goes_back_to_active_when_everything_is_normal(pipeline, memory):
    pipeline.handle(message(pm25=90, when=at(0)))
    result = pipeline.handle(message(pm25=10, when=at(30)))
    assert result.station_state is StationState.ACTIVE
    assert memory.alert_levels[1] == NO_LEVEL


def test_the_station_alert_level_is_updated_for_the_map(pipeline, memory):
    pipeline.handle(message(pm25=10, when=at(0)))
    assert memory.alert_levels[1] == "Ninguno"
    pipeline.handle(message(pm25=50, when=at(30)))
    assert memory.alert_levels[1] == "Warning"
    pipeline.handle(message(pm25=90, when=at(60)))
    assert memory.alert_levels[1] == "Critical"


def test_the_alert_level_takes_the_highest_among_variables(pipeline, memory):
    memory.set_threshold("pm10", 50, 100)
    pipeline.handle(message(honeywell={"pm10": 120, "pm25": 50, "pm1": 5}, when=at(0)))
    assert memory.alert_levels[1] == "Critical"


# -- con la base de datos ------------------------------------------------------------------------------


@pytest.fixture
def sql(db_engine, clock):
    return SqlStore(db_engine, now_fn=clock)


def make_station(station_service, admin, name="Parque", code=None):
    return station_service.create(
        admin, NewStation(name, 6.1552, -75.3738, ["honeywell", "am2305b"], code=code)
    ).station


def set_threshold(db_engine, variable, warning, critical, station_id=None):
    with db_engine.begin() as conn:
        variable_id = conn.execute(
            sa.select(t.variable.c.id).where(t.variable.c.clave == variable)
        ).scalar_one()
        conn.execute(
            sa.insert(t.umbral).values(
                variable_id=variable_id,
                estacion_id=station_id,
                advertencia=warning,
                critico=critical,
                actualizado_en=START,
            )
        )


def send(sql, code, pm25, clock):
    return IngestionPipeline(sql, sql, sql).handle(message(code, pm25=pm25, when=clock.now))


def alerts(db_engine):
    """Solo las alertas por umbral (las informativas de creación de estaciones no cuentan aquí)."""
    with db_engine.connect() as conn:
        return conn.execute(
            sa.select(t.alerta)
            .where(t.alerta.c.estado.in_(["Warning", "Critical"]))
            .order_by(t.alerta.c.id)
        ).all()


def test_sql_alerts_open_once_and_store_state_sensor_variable_and_evidence(
    station_service, admin, sql, db_engine, clock
):
    station = make_station(station_service, admin)
    set_threshold(db_engine, "pm25", 35, 75)
    clock.now = START
    for i in range(3):
        send(sql, station.code, 50 + i, clock)
        clock.advance(seconds=30)
    rows = [r for r in alerts(db_engine) if r.estado in ("Warning", "Critical")]
    assert len(rows) == 1
    alert = rows[0]
    assert alert.estado == "Warning" and alert.tipo == AlertKind.THRESHOLD_WARNING.value
    assert alert.estacion_id == station.id and alert.cerrada_en is None
    assert alert.sensor_id is not None and alert.variable_id is not None
    assert alert.evidencia["readings"][0]["value"] == 50.0 and alert.evidencia["variable"] == "pm25"


def test_sql_escalation_and_normalization(station_service, admin, sql, db_engine, clock):
    station = make_station(station_service, admin)
    set_threshold(db_engine, "pm25", 35, 75)
    for value in (50, 90, 10):
        send(sql, station.code, value, clock)
        clock.advance(seconds=30)
    states = [(r.estado, r.cerrada_en is not None) for r in alerts(db_engine)]
    assert states == [("Warning", True), ("Critical", True)]  # ambas cerradas al normalizarse
    with db_engine.connect() as conn:
        level = conn.execute(sa.select(t.estacion.c.nivel_alerta)).scalar_one()
        state = conn.execute(sa.select(t.estacion.c.estado)).scalar_one()
    assert level == "Ninguno" and state == "Active"


def test_sql_station_override_and_global_threshold(station_service, admin, sql, db_engine, clock):
    a = make_station(station_service, admin, "A")
    b = make_station(station_service, admin, "B")
    set_threshold(db_engine, "pm25", 35, 75)
    set_threshold(db_engine, "pm25", 100, 200, station_id=b.id)
    assert sql.thresholds(a.id)["pm25"] == Threshold(35, 75)
    assert sql.thresholds(b.id)["pm25"] == Threshold(100, 200)
    send(sql, a.code, 50, clock)
    send(sql, b.code, 50, clock)
    assert [r.estacion_id for r in alerts(db_engine)] == [a.id]


def test_sql_station_level_and_sensor_state_are_stored(
    station_service, admin, sql, db_engine, clock
):
    station = make_station(station_service, admin)
    set_threshold(db_engine, "pm25", 35, 75)
    result = send(sql, station.code, 90, clock)
    assert result.outcome is Outcome.ACCEPTED and result.station_state is StationState.WARNING
    with db_engine.connect() as conn:
        row = conn.execute(sa.select(t.estacion.c.estado, t.estacion.c.nivel_alerta)).one()
        sensor_states = {
            r[0]: r[1]
            for r in conn.execute(
                sa.select(t.sensor_catalogo.c.clave, t.estacion_sensor.c.estado).select_from(
                    t.estacion_sensor.join(
                        t.sensor_catalogo, t.sensor_catalogo.c.id == t.estacion_sensor.c.sensor_id
                    )
                )
            )
        }
    assert (row.estado, row.nivel_alerta) == ("Warning", "Critical")
    assert sensor_states == {"honeywell": "Warning", "am2305b": "Ok"}


def test_sql_without_thresholds_creates_no_threshold_alerts(
    station_service, admin, sql, db_engine, clock
):
    station = make_station(station_service, admin)
    send(sql, station.code, 9999, clock)
    assert [r for r in alerts(db_engine) if r.estado in ("Warning", "Critical")] == []
