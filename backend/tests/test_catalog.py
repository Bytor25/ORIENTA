"""F2.4: catálogo de sensores (V-25) y asignación a estaciones (V-26)."""

import json

import pytest
import sqlalchemy as sa

from app.catalog.models import NewSensor, NewVariable, SensorChanges
from app.catalog.repository import SqlCatalogRepository
from app.catalog.service import CatalogService, SensorAssignmentService, slugify
from app.core.exceptions import (
    InvalidValidationError,
    ResourceConflictError,
    ResourceNotFoundError,
)
from app.db import tables as t
from app.db.store import SqlStore
from app.ingestion.models import AlertKind, Outcome, Reason
from app.ingestion.mqtt_client import IncomingMessage
from app.ingestion.pipeline import IngestionPipeline
from app.ingestion.topics import readings_topic
from app.stations.models import NewStation
from app.stations.repository import SqlStationRepository

LAT, LON = 6.1552, -75.3738


@pytest.fixture
def catalog(db_engine) -> CatalogService:
    return CatalogService(SqlCatalogRepository(db_engine))


@pytest.fixture
def assignment(db_engine, clock) -> SensorAssignmentService:
    return SensorAssignmentService(
        SqlCatalogRepository(db_engine),
        SqlStationRepository(db_engine),
        SqlStore(db_engine, now_fn=clock),
        now_fn=clock,
    )


def make_station(station_service, admin, sensors=("winsen", "honeywell"), name="Estación"):
    return station_service.create(
        admin, NewStation(name=name, latitude=LAT, longitude=LON, sensors=list(sensors))
    ).station


def sds011(**overrides):
    base = dict(
        short_name="SDS011",
        model="Nova SDS011",
        manufacturer="Nova Fitness",
        variables=[
            NewVariable("pm25", "µg/m³", minimum=0, maximum=999.9),
            NewVariable("pm10", "µg/m³", minimum=0, maximum=999.9),
        ],
    )
    base.update(overrides)
    return NewSensor(**base)


def incoming(code, sensors, ts="2026-11-18T14:00:00Z", when=None, clock=None):
    body = {"v": 1, "station": code, "ts": ts, "sensors": sensors}
    return IncomingMessage(readings_topic(code), code, json.dumps(body).encode(), when or clock.now)


# -- HU-2.4.1: catálogo inicial -------------------------------------------------------------------


def test_the_catalog_comes_with_the_three_initial_sensors_and_their_variables(catalog):
    sensors = {s.key: s for s in catalog.list_sensors()}
    assert set(sensors) == {"winsen", "honeywell", "am2305b"}
    assert [v.key for v in sensors["am2305b"].variables] == ["temperature", "humidity"]
    assert len(sensors["winsen"].variables) == 11
    assert [v.key for v in sensors["honeywell"].variables] == ["pm10", "pm25", "pm1"]
    assert all(s.station_count == 0 and s.active for s in sensors.values())


def test_each_variable_shows_its_confirmed_unit(catalog):
    units = {v.key: v.unit for v in catalog.get_sensor("winsen").variables}
    assert units["temperature"] == "°C" and units["humidity"] == "% HR"
    assert units["co2"] == "ppm" and units["ch2o"] == "mg/m³" and units["pm25"] == "µg/m³"


def test_the_station_count_follows_assignments_and_ignores_deleted_stations(
    catalog, station_service, admin
):
    from conftest import ADMIN_PASSWORD

    a = make_station(station_service, admin, ("winsen", "honeywell"), "A")
    make_station(station_service, admin, ("winsen",), "B")
    counts = {s.key: s.station_count for s in catalog.list_sensors()}
    assert counts == {"winsen": 2, "honeywell": 1, "am2305b": 0}
    station_service.delete(admin, a.id, "Retirada", ADMIN_PASSWORD)
    counts = {s.key: s.station_count for s in catalog.list_sensors()}
    assert counts == {"winsen": 1, "honeywell": 0, "am2305b": 0}


def test_the_range_of_a_sensor_overrides_the_range_of_the_variable(catalog, db_engine):
    with db_engine.begin() as conn:
        conn.execute(
            sa.update(t.variable)
            .where(t.variable.c.clave == "temperature")
            .values(minimo_fisico=-50, maximo_fisico=100)
        )
        conn.execute(
            sa.update(t.sensor_variable)
            .where(
                t.sensor_variable.c.sensor_id
                == sa.select(t.sensor_catalogo.c.id)
                .where(t.sensor_catalogo.c.clave == "am2305b")
                .scalar_subquery(),
                t.sensor_variable.c.variable_id
                == sa.select(t.variable.c.id)
                .where(t.variable.c.clave == "temperature")
                .scalar_subquery(),
            )
            .values(minimo_fisico=-40, maximo_fisico=80)
        )
    am = {v.key: v for v in catalog.get_sensor("am2305b").variables}["temperature"]
    winsen = {v.key: v for v in catalog.get_sensor("winsen").variables}["temperature"]
    assert (am.minimum, am.maximum) == (-40, 80)  # el del sensor
    assert (winsen.minimum, winsen.maximum) == (-50, 100)  # el de la variable


# -- HU-2.4.2: registrar y editar -------------------------------------------------------------------


def test_register_a_sensor_with_a_new_variable(catalog):
    sensor = catalog.create_sensor(
        sds011(
            variables=[
                NewVariable("pm25", "µg/m³"),
                NewVariable("so2", "ppb", name="Dióxido de azufre", symbol="SO₂"),
            ]
        )
    )
    assert sensor.key == "sds011" and sensor.manufacturer == "Nova Fitness"
    assert {v.key: v.unit for v in sensor.variables} == {"pm25": "µg/m³", "so2": "ppb"}
    new = {v.key: v for v in sensor.variables}["so2"]
    assert (new.name, new.symbol) == ("Dióxido de azufre", "SO₂")


def test_a_new_variable_is_available_for_filters_and_thresholds_without_code_changes(catalog):
    """RF-242: todo lee el catálogo."""
    before = {v.key for v in catalog.list_variables()}
    catalog.create_sensor(sds011(variables=[NewVariable("so2", "ppb", name="SO₂")]))
    after = {v.key: v for v in catalog.list_variables()}
    assert "so2" not in before and after["so2"].unit == "ppb"


def test_an_existing_variable_is_reused_with_its_unit(catalog):
    catalog.create_sensor(sds011())
    pm25 = [v for v in catalog.list_variables() if v.key == "pm25"]
    assert len(pm25) == 1  # no se duplicó


def test_a_variable_cannot_change_its_unit_by_registering_another_sensor(catalog):
    with pytest.raises(InvalidValidationError) as error:
        catalog.create_sensor(sds011(variables=[NewVariable("pm25", "mg/m³")]))
    assert "unidad" in error.value.details["fields"]["variables[0]"]


@pytest.mark.parametrize("name", ["honeywell", "HONEYWELL", " Honeywell "])
def test_a_duplicate_sensor_name_is_rejected(catalog, name):
    with pytest.raises(InvalidValidationError) as error:
        catalog.create_sensor(sds011(short_name=name))
    assert error.value.details["fields"]["short_name"] == "Ya existe un sensor con ese nombre"


@pytest.mark.parametrize(
    "overrides,field",
    [
        ({"short_name": ""}, "short_name"),
        ({"model": ""}, "model"),
        ({"variables": []}, "variables"),
        ({"key": "Clave Mala"}, "key"),
        ({"key": "winsen"}, "key"),
        ({"variables": [NewVariable("PM 2.5", "µg/m³")]}, "variables[0]"),
        ({"variables": [NewVariable("pm25", "")]}, "variables[0]"),
        ({"variables": [NewVariable("pm25", "µg/m³", minimum=10, maximum=5)]}, "variables[0]"),
        (
            {"variables": [NewVariable("pm25", "µg/m³"), NewVariable("pm25", "µg/m³")]},
            "variables[1]",
        ),
    ],
)
def test_invalid_sensor_data_is_rejected_per_field(catalog, db_engine, overrides, field):
    with pytest.raises(InvalidValidationError) as error:
        catalog.create_sensor(sds011(**overrides))
    assert field in error.value.details["fields"]
    with db_engine.connect() as conn:
        assert (
            conn.execute(sa.select(sa.func.count()).select_from(t.sensor_catalogo)).scalar_one()
            == 3
        )


def test_the_key_is_derived_from_the_short_name():
    assert slugify("Honeywell HPM") == "honeywell_hpm"
    assert slugify("  Sensor Ñandú-2 ") == "sensor_nandu_2"


def test_edit_a_sensor_adds_a_variable_and_updates_a_range(catalog):
    updated = catalog.update_sensor(
        "honeywell",
        SensorChanges(
            manufacturer="Honeywell",
            datasheet_url="https://ejemplo.org/hoja.pdf",
            variables=[
                NewVariable("pm25", "µg/m³", minimum=0, maximum=1000),
                NewVariable("pm4", "µg/m³", name="PM4"),
            ],
        ),
    )
    by_key = {v.key: v for v in updated.variables}
    assert (by_key["pm25"].minimum, by_key["pm25"].maximum) == (0, 1000)
    assert "pm4" in by_key
    assert (
        updated.manufacturer == "Honeywell"
        and updated.datasheet_url == "https://ejemplo.org/hoja.pdf"
    )


def test_edit_validates_the_name_and_requires_changes(catalog):
    with pytest.raises(InvalidValidationError) as error:
        catalog.update_sensor("honeywell", SensorChanges(short_name="Winsen"))
    assert "short_name" in error.value.details["fields"]
    assert (
        catalog.update_sensor("honeywell", SensorChanges(short_name="Honeywell")).short_name
        == "Honeywell"
    )  # el suyo
    with pytest.raises(InvalidValidationError):
        catalog.update_sensor("honeywell", SensorChanges())
    with pytest.raises(ResourceNotFoundError):
        catalog.update_sensor("no-existe", SensorChanges(model="x"))


def test_a_variable_with_readings_cannot_be_removed_but_one_without_can(
    catalog, station_service, admin, db_engine, clock
):
    station = make_station(station_service, admin, ("honeywell",))
    store = SqlStore(db_engine)
    IngestionPipeline(store, store, store).handle(
        incoming(station.code, {"honeywell": {"pm10": 10, "pm25": 5, "pm1": 3}}, clock=clock)
    )
    with pytest.raises(InvalidValidationError) as error:
        catalog.update_sensor("honeywell", SensorChanges(remove_variables=["pm25"]))
    assert "lecturas" in error.value.details["fields"]["remove_variables"]
    catalog.update_sensor("honeywell", SensorChanges(variables=[NewVariable("pm4", "µg/m³")]))
    after = catalog.update_sensor("honeywell", SensorChanges(remove_variables=["pm4"]))
    assert "pm4" not in {v.key for v in after.variables}


def test_a_sensor_can_be_deactivated_and_no_longer_assigned(
    catalog, assignment, station_service, admin
):
    station = make_station(station_service, admin, ("winsen",))
    catalog.update_sensor("honeywell", SensorChanges(active=False))
    with pytest.raises(InvalidValidationError):
        assignment.assign(admin, station.id, ["honeywell"])


# -- HU-2.4.3: proteger sensores asignados --------------------------------------------------------------


def test_an_assigned_sensor_cannot_be_deleted_and_the_message_says_how_many_stations_use_it(
    catalog, station_service, admin
):
    make_station(station_service, admin, ("winsen",), "A")
    make_station(station_service, admin, ("winsen",), "B")
    with pytest.raises(ResourceConflictError) as error:
        catalog.delete_sensor("winsen")
    assert "2 estación" in error.value.message
    assert error.value.details["station_count"] == 2
    assert catalog.get_sensor("winsen")  # sigue en el catálogo


def test_a_sensor_without_stations_or_history_can_be_deleted(catalog):
    catalog.create_sensor(sds011())
    catalog.delete_sensor("sds011")
    with pytest.raises(ResourceNotFoundError):
        catalog.get_sensor("sds011")
    assert {s.key for s in catalog.list_sensors()} == {"winsen", "honeywell", "am2305b"}


def test_a_sensor_with_history_is_not_deleted_only_deactivated(
    catalog, assignment, station_service, admin
):
    station = make_station(station_service, admin, ("winsen", "honeywell"))
    assignment.retire(admin, station.id, "honeywell")  # ya no está asignado, pero tiene historial
    with pytest.raises(ResourceConflictError) as error:
        catalog.delete_sensor("honeywell")
    assert error.value.details["hint"] == "deactivate"


# -- HU-2.4.4: asignar y retirar ------------------------------------------------------------------------


def test_the_station_lists_its_assigned_sensors(assignment, station_service, admin):
    station = make_station(station_service, admin, ("winsen", "am2305b"))
    assert [s.key for s in assignment.list_for_station(station.id)] == ["winsen", "am2305b"]


def test_assign_a_sensor_from_the_catalog(assignment, station_service, admin, db_engine):
    station = make_station(station_service, admin, ("winsen",))
    result = assignment.assign(admin, station.id, ["honeywell", "am2305b"])
    assert {s.key for s in result} == {"winsen", "honeywell", "am2305b"}
    with db_engine.connect() as conn:
        last = conn.execute(sa.select(t.alerta).order_by(t.alerta.c.id.desc())).first()
    assert last.tipo == AlertKind.STATION_SENSORS.value
    assert last.administrador_id == admin.id and last.estado == "Informative"


def test_assign_rejects_unknown_repeated_or_empty_selections(assignment, station_service, admin):
    station = make_station(station_service, admin, ("winsen",))
    with pytest.raises(InvalidValidationError):
        assignment.assign(admin, station.id, [])
    with pytest.raises(InvalidValidationError):
        assignment.assign(admin, station.id, ["no-existe"])
    with pytest.raises(ResourceConflictError):
        assignment.assign(admin, station.id, ["winsen"])  # ya lo tiene


def test_retire_a_sensor_keeps_its_readings_and_raises_an_alert(
    assignment, station_service, admin, db_engine, clock
):
    station = make_station(station_service, admin, ("winsen", "honeywell"))
    store = SqlStore(db_engine)
    pipeline = IngestionPipeline(store, store, store)
    pipeline.handle(
        incoming(
            station.code,
            {"honeywell": {"pm10": 10, "pm25": 5, "pm1": 3}, "winsen": {"pm25": 6}},
            clock=clock,
        )
    )
    with db_engine.connect() as conn:
        before = conn.execute(sa.select(sa.func.count()).select_from(t.lectura)).scalar_one()
    result = assignment.retire(admin, station.id, "honeywell")
    assert [s.key for s in result] == ["winsen"]  # deja de mostrarse en la estación
    with db_engine.connect() as conn:
        assert (
            conn.execute(sa.select(sa.func.count()).select_from(t.lectura)).scalar_one() == before
        )  # datos intactos
        assert (
            conn.execute(sa.select(t.alerta.c.tipo).order_by(t.alerta.c.id.desc())).first()[0]
            == AlertKind.STATION_SENSORS.value
        )


def test_a_station_keeps_at_least_one_sensor(assignment, station_service, admin):
    station = make_station(station_service, admin, ("winsen",))
    with pytest.raises(InvalidValidationError):
        assignment.retire(admin, station.id, "winsen")


def test_retiring_a_sensor_the_station_does_not_have_is_404(assignment, station_service, admin):
    station = make_station(station_service, admin, ("winsen", "honeywell"))
    with pytest.raises(ResourceNotFoundError):
        assignment.retire(admin, station.id, "am2305b")


def test_a_retired_sensor_can_be_assigned_again(assignment, station_service, admin):
    station = make_station(station_service, admin, ("winsen", "honeywell"))
    assignment.retire(admin, station.id, "honeywell")
    assert "honeywell" in {s.key for s in assignment.assign(admin, station.id, ["honeywell"])}


def test_unknown_or_deleted_stations_are_404(assignment, station_service, admin):
    from conftest import ADMIN_PASSWORD

    with pytest.raises(ResourceNotFoundError):
        assignment.list_for_station(999)
    station = make_station(station_service, admin)
    station_service.delete(admin, station.id, "Retirada", ADMIN_PASSWORD)
    with pytest.raises(ResourceNotFoundError):
        assignment.assign(admin, station.id, ["am2305b"])


def test_the_platform_expects_the_assigned_sensors_in_the_messages(
    assignment, station_service, admin, db_engine, clock
):
    """HU-2.4.4, criterio 4: lo asignado determina lo que se acepta (RF-253)."""
    station = make_station(station_service, admin, ("winsen",))
    store = SqlStore(db_engine)
    pipeline = IngestionPipeline(store, store, store)
    honeywell = {"honeywell": {"pm10": 10, "pm25": 5, "pm1": 3}, "winsen": {"pm25": 6}}

    rejected = pipeline.handle(incoming(station.code, honeywell, clock=clock))
    assert rejected.dropped == ("honeywell",)  # aún no está asignado
    assignment.assign(admin, station.id, ["honeywell"])
    clock.advance(seconds=30)
    ts = clock.now.strftime("%Y-%m-%dT%H:%M:%SZ")
    accepted = pipeline.handle(incoming(station.code, honeywell, ts=ts, clock=clock))
    assert accepted.dropped == () and accepted.stored == 4
    assignment.retire(admin, station.id, "honeywell")
    clock.advance(seconds=30)
    ts = clock.now.strftime("%Y-%m-%dT%H:%M:%SZ")
    after = pipeline.handle(incoming(station.code, honeywell, ts=ts, clock=clock))
    assert after.dropped == ("honeywell",)


def test_a_new_sensor_works_end_to_end_without_changing_the_code(
    catalog, assignment, station_service, admin, db_engine, clock
):
    """S-04: se registra el sensor, se asigna y sus lecturas se guardan."""
    catalog.create_sensor(
        sds011(variables=[NewVariable("pm25", "µg/m³"), NewVariable("so2", "ppb", name="SO₂")])
    )
    station = make_station(station_service, admin, ("winsen",))
    assignment.assign(admin, station.id, ["sds011"])
    store = SqlStore(db_engine)
    result = IngestionPipeline(store, store, store).handle(
        incoming(station.code, {"sds011": {"pm25": 12.5, "so2": 3.2}}, clock=clock)
    )
    assert result.outcome is Outcome.ACCEPTED and result.stored == 2
    with db_engine.connect() as conn:
        variables = {
            r[0]
            for r in conn.execute(
                sa.select(t.variable.c.clave).select_from(
                    t.lectura.join(t.variable, t.variable.c.id == t.lectura.c.variable_id)
                )
            )
        }
    assert variables == {"pm25", "so2"}


# -- rango físico por sensor en la ingesta -----------------------------------------------------------------


def test_the_sensor_range_discards_impossible_values_in_the_ingestion(
    station_service, admin, db_engine, clock, catalog
):
    catalog.update_sensor(
        "honeywell",
        SensorChanges(variables=[NewVariable("pm25", "µg/m³", minimum=0, maximum=1000)]),
    )
    station = make_station(station_service, admin, ("honeywell",))
    store = SqlStore(db_engine)
    result = IngestionPipeline(store, store, store).handle(
        incoming(station.code, {"honeywell": {"pm10": 10, "pm25": 5000, "pm1": 3}}, clock=clock)
    )
    assert result.outcome is Outcome.ACCEPTED and result.reason is Reason.OUT_OF_RANGE
    assert result.stored == 2  # pm25 = 5000 no se guarda
    with db_engine.connect() as conn:
        stored = {
            r[0]
            for r in conn.execute(
                sa.select(t.variable.c.clave).select_from(
                    t.lectura.join(t.variable, t.variable.c.id == t.lectura.c.variable_id)
                )
            )
        }
    assert stored == {"pm10", "pm1"}


def test_the_range_of_one_sensor_does_not_affect_another_that_measures_the_same_variable(
    station_service, admin, db_engine, clock, catalog
):
    catalog.update_sensor(
        "am2305b",
        SensorChanges(variables=[NewVariable("temperature", "°C", minimum=-40, maximum=80)]),
    )
    station = make_station(station_service, admin, ("am2305b", "winsen"))
    store = SqlStore(db_engine)
    result = IngestionPipeline(store, store, store).handle(
        incoming(
            station.code,
            {"am2305b": {"temperature": 120, "humidity": 50}, "winsen": {"temperature": 120}},
            clock=clock,
        )
    )
    # El rango de AM2305B descarta 120 °C en ese sensor; el Winsen no tiene rango definido y lo conserva.
    assert result.stored == 2
    with db_engine.connect() as conn:
        rows = conn.execute(
            sa.select(t.sensor_catalogo.c.clave, t.variable.c.clave, t.lectura.c.valor).select_from(
                t.lectura.join(
                    t.sensor_catalogo, t.sensor_catalogo.c.id == t.lectura.c.sensor_id
                ).join(t.variable, t.variable.c.id == t.lectura.c.variable_id)
            )
        ).all()
    assert ("winsen", "temperature", 120.0) in [tuple(r) for r in rows]
    assert not any(r[0] == "am2305b" and r[1] == "temperature" for r in rows)
