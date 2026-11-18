"""Capa SQL de la ingesta, probada con SQLite en memoria.

Lo propio de PostgreSQL con TimescaleDB (hypertables, compresión, agregados
continuos) no se ejecuta aquí: hay que probarlo con ``SPK-03``.
"""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config

from app.db import tables as t
from app.db.seed import SENSORS, VARIABLES, seed_catalog
from app.db.store import SqlStore, create_engine_from_url, normalize_url
from app.ingestion.models import (
    AlertKind,
    Outcome,
    Reason,
    StationState,
)
from app.ingestion.monitor import ConnectionMonitor
from app.ingestion.mqtt_client import IncomingMessage
from app.ingestion.pipeline import IngestionPipeline
from app.ingestion.topics import readings_topic

NOW = datetime(2026, 11, 18, 14, 30, 5, tzinfo=UTC)
BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture
def engine():
    eng = create_engine_from_url("sqlite+pysqlite:///:memory:")
    t.metadata.create_all(eng)
    with eng.begin() as conn:
        seed_catalog(conn)
    return eng


def add_station(engine, code="est-001", sensors=("winsen", "honeywell", "am2305b"), state="NoData"):
    with engine.begin() as conn:
        sid = conn.execute(
            sa.insert(t.estacion).values(codigo=code, nombre=f"Estación {code}", estado=state)
        ).inserted_primary_key[0]
        for key in sensors:
            sensor_id = conn.execute(
                sa.select(t.sensor_catalogo.c.id).where(t.sensor_catalogo.c.clave == key)
            ).scalar_one()
            conn.execute(sa.insert(t.estacion_sensor).values(estacion_id=sid, sensor_id=sensor_id))
    return sid


@pytest.fixture
def store(engine):
    return SqlStore(engine, now_fn=lambda: NOW)


def body(station="est-001", ts="2026-11-18T14:30:00Z", sensors=None):
    return {
        "v": 1,
        "station": station,
        "ts": ts,
        "sensors": sensors
        or {
            "winsen": {"temperature": 24.1, "humidity": 61.2, "pm25": 9},
            "honeywell": {"pm10": 13, "pm25": 8, "pm1": 5},
            "am2305b": {"temperature": 24.3, "humidity": 60.8},
        },
    }


def incoming(data, station="est-001", received_at=NOW, raw=None):
    payload = raw if raw is not None else json.dumps(data).encode()
    return IncomingMessage(readings_topic(station), station, payload, received_at)


# -- catálogo y directorio ---------------------------------------------------------------------


def test_seed_loads_the_initial_catalog_and_is_idempotent(engine):
    with engine.begin() as conn:
        seed_catalog(conn)  # segunda vez: no duplica
    with engine.connect() as conn:
        assert (
            conn.execute(sa.select(sa.func.count()).select_from(t.variable)).scalar_one()
            == len(VARIABLES)
            == 11
        )
        assert (
            conn.execute(sa.select(sa.func.count()).select_from(t.sensor_catalogo)).scalar_one()
            == 3
        )
        links = conn.execute(sa.select(sa.func.count()).select_from(t.sensor_variable)).scalar_one()
    assert links == sum(len(s[3]) for s in SENSORS) == 16


def test_the_directory_returns_the_station_with_its_assigned_variables(store, engine):
    add_station(engine)
    station = store.get_station("est-001")
    assert station.state is StationState.NO_DATA
    assert station.sensors["honeywell"] == frozenset({"pm10", "pm25", "pm1"})
    assert len(station.sensors["winsen"]) == 11
    assert store.get_station("est-999") is None


def test_a_station_with_a_subset_of_sensors(store, engine):
    add_station(engine, "casera-07", sensors=("am2305b",))
    assert set(store.get_station("casera-07").sensors) == {"am2305b"}


def test_variable_limits_are_empty_until_the_catalog_defines_them(store):
    limits = store.variable_limits()
    assert limits["temperature"].low is None and limits["temperature"].high is None
    assert limits["temperature"].sentinels == frozenset()


def test_variable_limits_read_the_catalog(store, engine):
    with engine.begin() as conn:
        conn.execute(
            sa.update(t.variable)
            .where(t.variable.c.clave == "temperature")
            .values(minimo_fisico=-40, maximo_fisico=80, valor_centinela=-999)
        )
    rule = store.variable_limits()["temperature"]
    assert (rule.low, rule.high, rule.sentinels) == (-40, 80, frozenset({-999.0}))


# -- almacenamiento -------------------------------------------------------------------------------


def test_the_pipeline_stores_readings_in_the_database(store, engine):
    sid = add_station(engine)
    pipeline = IngestionPipeline(store, store, store)
    result = pipeline.handle(incoming(body()))
    assert result.outcome is Outcome.ACCEPTED
    assert result.stored == 3 + 3 + 2
    with engine.connect() as conn:
        rows = conn.execute(sa.select(t.lectura)).all()
    assert len(rows) == 8
    assert {r.estacion_id for r in rows} == {sid}
    values = {r.valor for r in rows}
    assert 24.1 in values and 9.0 in values


def test_a_repeated_message_does_not_duplicate_rows(store, engine):
    add_station(engine)
    pipeline = IngestionPipeline(store, store, store)
    msg = incoming(body())
    pipeline.handle(msg)
    pipeline.handle(msg)
    with engine.connect() as conn:
        assert conn.execute(sa.select(sa.func.count()).select_from(t.lectura)).scalar_one() == 8
        assert conn.execute(sa.select(sa.func.count()).select_from(t.recepcion)).scalar_one() == 1


def test_the_station_state_and_times_are_updated(store, engine):
    add_station(engine)
    IngestionPipeline(store, store, store).handle(incoming(body()))
    station = store.get_station("est-001")
    assert station.state is StationState.ACTIVE
    assert station.last_message_at == NOW
    with engine.connect() as conn:
        first = conn.execute(sa.select(t.estacion.c.primer_mensaje_en)).scalar_one()
        states = dict(
            conn.execute(
                sa.select(t.sensor_catalogo.c.clave, t.estacion_sensor.c.estado).select_from(
                    t.estacion_sensor.join(
                        t.sensor_catalogo, t.sensor_catalogo.c.id == t.estacion_sensor.c.sensor_id
                    )
                )
            ).all()
        )
    assert first is not None
    assert set(states.values()) == {"Ok"}


def test_the_first_message_time_is_not_overwritten(store, engine):
    add_station(engine)
    pipeline = IngestionPipeline(store, store, store)
    pipeline.handle(incoming(body(), received_at=NOW))
    later = NOW + timedelta(minutes=1)
    pipeline.handle(incoming(body(ts="2026-11-18T14:31:00Z"), received_at=later))
    with engine.connect() as conn:
        first, last = conn.execute(
            sa.select(t.estacion.c.primer_mensaje_en, t.estacion.c.ultimo_mensaje_en)
        ).one()
    assert first.replace(tzinfo=UTC) == NOW
    assert last.replace(tzinfo=UTC) == later


def test_a_sensor_failure_is_stored_in_the_sensor_state(store, engine):
    add_station(engine)
    data = body(
        sensors={
            "winsen": {"temperature": 24.1, "humidity": 61.2, "pm25": 9},
            "honeywell": {"error_code": 2, "pm10": None, "pm25": None, "pm1": None},
            "am2305b": {"temperature": 24.3, "humidity": 60.8},
        }
    )
    result = IngestionPipeline(store, store, store).handle(incoming(data))
    assert result.station_state is StationState.ERROR
    assert store.get_station("est-001").state is StationState.ERROR
    with engine.connect() as conn:
        honeywell = conn.execute(
            sa.select(t.estacion_sensor.c.estado, t.estacion_sensor.c.ultimo_dato_en)
            .select_from(
                t.estacion_sensor.join(
                    t.sensor_catalogo, t.sensor_catalogo.c.id == t.estacion_sensor.c.sensor_id
                )
            )
            .where(t.sensor_catalogo.c.clave == "honeywell")
        ).one()
    assert honeywell.estado == "Offline"
    assert honeywell.ultimo_dato_en is None


def test_a_corrected_timestamp_is_stored_with_the_flag(store, engine):
    add_station(engine)
    IngestionPipeline(store, store, store).handle(incoming(body(ts="ayer a las tres")))
    with engine.connect() as conn:
        rows = conn.execute(sa.select(t.lectura.c.tiempo, t.lectura.c.corregida)).all()
    assert rows and all(r.corregida for r in rows)
    assert {r.tiempo.replace(tzinfo=UTC) for r in rows} == {NOW}


# -- rechazos y alertas ----------------------------------------------------------------------------


def test_rejections_and_one_alert_per_episode_are_stored(store, engine):
    add_station(engine)
    pipeline = IngestionPipeline(store, store, store)
    for _ in range(3):
        result = pipeline.handle(incoming(None, raw=b"no es json"))
        assert result.reason is Reason.INVALID_JSON
    with engine.connect() as conn:
        rejected = conn.execute(sa.select(t.mensaje_rechazado)).all()
        alerts = conn.execute(sa.select(t.alerta)).all()
    assert len(rejected) == 3
    assert rejected[0].fragmento == "no es json" and rejected[0].estacion_codigo == "est-001"
    assert len(alerts) == 1
    assert alerts[0].tipo == AlertKind.INVALID_MESSAGE.value
    assert alerts[0].estado == "Informative"
    assert alerts[0].cerrada_en is None
    # Un mensaje válido cierra el episodio.
    pipeline.handle(incoming(body()))
    with engine.connect() as conn:
        assert conn.execute(sa.select(t.alerta.c.cerrada_en)).scalar_one() is not None


def test_a_station_that_is_not_registered_is_recorded_without_an_alert(store, engine):
    result = IngestionPipeline(store, store, store).handle(
        incoming(body("est-404"), station="est-404")
    )
    assert result.reason is Reason.STATION_NOT_REGISTERED
    with engine.connect() as conn:
        assert (
            conn.execute(sa.select(sa.func.count()).select_from(t.mensaje_rechazado)).scalar_one()
            == 1
        )
        assert conn.execute(sa.select(sa.func.count()).select_from(t.alerta)).scalar_one() == 0


def test_a_disabled_station_stores_nothing(store, engine):
    add_station(engine, state="Inactive")
    result = IngestionPipeline(store, store, store).handle(incoming(body()))
    assert result.reason is Reason.STATION_NOT_LISTENING
    with engine.connect() as conn:
        assert conn.execute(sa.select(sa.func.count()).select_from(t.lectura)).scalar_one() == 0


def test_alert_episodes_are_independent_per_kind_and_station(store, engine):
    a, b = add_station(engine, "est-001"), add_station(engine, "est-002")
    assert store.open_episode(AlertKind.OFFLINE, a, "x", {}) is True
    assert store.open_episode(AlertKind.OFFLINE, a, "x", {}) is False
    assert store.open_episode(AlertKind.OFFLINE, b, "x", {}) is True
    assert store.open_episode(AlertKind.INVALID_TIMESTAMP, a, "x", {}) is True
    assert store.close_episode(AlertKind.OFFLINE, a) is True
    assert store.close_episode(AlertKind.OFFLINE, a) is False
    assert store.open_episode(AlertKind.OFFLINE, a, "x", {}) is True  # nuevo episodio
    assert store.open_episode(AlertKind.OFFLINE, None, "broker", {}) is True  # sin estación
    assert store.open_episode(AlertKind.OFFLINE, None, "broker", {}) is False


# -- huecos y desconexión ----------------------------------------------------------------------------


def test_gaps_are_measured_with_the_arrival_time(store, engine):
    sid = add_station(engine)
    pipeline = IngestionPipeline(store, store, store)
    # Llegadas: 0, 30, 60, 150, 180 s -> hueco de 90 s entre 60 y 150.
    for seconds in (0, 30, 60, 150, 180):
        received = NOW + timedelta(seconds=seconds)
        # La marca de la estación es siempre la misma y errónea: no debe usarse.
        pipeline.handle(incoming(body(ts="2026-11-18T14:30:00Z"), received_at=received))
    gaps = store.gaps(sid, NOW - timedelta(minutes=1), NOW + timedelta(minutes=10))
    assert len(gaps) == 1
    assert gaps[0].start == NOW + timedelta(seconds=60)
    assert gaps[0].end == NOW + timedelta(seconds=150)


def test_invalid_messages_do_not_count_as_data_in_the_gaps(store, engine):
    sid = add_station(engine)
    pipeline = IngestionPipeline(store, store, store)
    pipeline.handle(incoming(body(), received_at=NOW))
    pipeline.handle(incoming(None, raw=b"basura", received_at=NOW + timedelta(seconds=30)))
    pipeline.handle(incoming(body(), received_at=NOW + timedelta(seconds=120)))
    gaps = store.gaps(sid, NOW - timedelta(minutes=1), NOW + timedelta(minutes=10))
    assert len(gaps) == 1 and gaps[0].duration == timedelta(seconds=120)


def test_disconnection_updates_the_database_and_raises_one_alert(store, engine):
    add_station(engine)
    pipeline = IngestionPipeline(store, store, store)
    pipeline.handle(incoming(body()))
    monitor = ConnectionMonitor(store, store, store, now_fn=lambda: NOW + timedelta(minutes=11))
    assert monitor.check() == ["est-001"]
    assert monitor.check() == []
    assert store.get_station("est-001").state is StationState.NO_DATA
    with engine.connect() as conn:
        alerts = conn.execute(sa.select(t.alerta.c.tipo, t.alerta.c.cerrada_en)).all()
    assert [(a.tipo, a.cerrada_en) for a in alerts] == [(AlertKind.OFFLINE.value, None)]
    # Vuelve a enviar: la alerta se cierra y la estación se recupera.
    back = NOW + timedelta(minutes=12)
    pipeline.handle(incoming(body(ts=back.strftime("%Y-%m-%dT%H:%M:%SZ")), received_at=back))
    assert store.get_station("est-001").state is StationState.ACTIVE
    with engine.connect() as conn:
        assert conn.execute(sa.select(t.alerta.c.cerrada_en)).scalar_one() is not None


# -- utilidades -----------------------------------------------------------------------------------------


def test_the_postgresql_url_is_normalized_to_psycopg3():
    assert normalize_url("postgresql://u:p@host/db") == "postgresql+psycopg://u:p@host/db"
    assert normalize_url("postgres://u:p@host/db") == "postgresql+psycopg://u:p@host/db"
    assert normalize_url("sqlite:///x.db") == "sqlite:///x.db"


# -- migraciones ------------------------------------------------------------------------------------------


def _alembic_config(connection) -> Config:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "migrations"))
    cfg.attributes["connection"] = connection
    return cfg


def test_migrations_create_the_same_tables_as_the_model_and_load_the_catalog():
    engine = create_engine_from_url("sqlite+pysqlite:///:memory:")
    with engine.begin() as conn:
        command.upgrade(_alembic_config(conn), "head")
    inspector = sa.inspect(engine)
    migrated = set(inspector.get_table_names()) - {"alembic_version"}
    assert migrated == set(t.metadata.tables)
    for name, table in t.metadata.tables.items():
        columns = {c["name"]: c for c in inspector.get_columns(name)}
        assert set(columns) == {c.name for c in table.columns}, name
        for column in table.columns:
            assert columns[column.name]["nullable"] == column.nullable or column.primary_key, (
                name,
                column.name,
            )
        pk = inspector.get_pk_constraint(name)["constrained_columns"]
        assert set(pk) == {c.name for c in table.primary_key.columns}, name
    with engine.connect() as conn:
        assert conn.execute(sa.select(sa.func.count()).select_from(t.variable)).scalar_one() == 11
        assert (
            conn.execute(sa.select(sa.func.count()).select_from(t.sensor_variable)).scalar_one()
            == 16
        )


def test_migrations_can_be_reverted():
    engine = create_engine_from_url("sqlite+pysqlite:///:memory:")
    with engine.begin() as conn:
        cfg = _alembic_config(conn)
        command.upgrade(cfg, "head")
        command.downgrade(cfg, "base")
    assert set(sa.inspect(engine).get_table_names()) <= {"alembic_version"}
