"""HU-2.3.1, 2.3.3, 2.3.4 y 2.3.5: administración de estaciones (servicio + SQLite)."""

import json

import pytest
import sqlalchemy as sa

from app.core.exceptions import (
    InvalidValidationError,
    ResourceConflictError,
    ResourceNotFoundError,
)
from app.db import tables as t
from app.db.store import SqlStore
from app.ingestion.models import AlertKind, Outcome, Reason, StationState
from app.ingestion.mqtt_client import IncomingMessage
from app.ingestion.pipeline import IngestionPipeline
from app.ingestion.topics import readings_topic
from app.stations.models import NewStation, StationChanges
from conftest import ADMIN_PASSWORD

LAT, LON = 6.1552, -75.3738  # Rionegro, Antioquia


def new_station(**overrides):
    base = dict(
        name="Estación Parque",
        latitude=LAT,
        longitude=LON,
        sensors=["winsen", "honeywell", "am2305b"],
        description="Frente al parque principal",
        address="Calle 50 # 50-10, Rionegro",
    )
    base.update(overrides)
    return NewStation(**base)


def count(engine, table):
    with engine.connect() as conn:
        return conn.execute(sa.select(sa.func.count()).select_from(table)).scalar_one()


# -- crear (HU-2.3.1) ---------------------------------------------------------------------


def test_create_leaves_the_station_in_no_data_with_its_sensors(station_service, admin):
    created = station_service.create(admin, new_station())
    s = created.station
    assert (
        s.state is StationState.NO_DATA
    )  # RF-133 (la historia decía Active; la especificación v6, NoData)
    assert s.code == "est-001"
    assert s.sensors == ("am2305b", "honeywell", "winsen")
    assert (s.latitude, s.longitude) == (LAT, LON)
    assert s.created_by == admin.id and s.version == 1


def test_create_returns_the_credentials_and_topic_once(station_service, admin, broker):
    created = station_service.create(admin, new_station())
    c = created.credentials
    assert c.username == "est-001"
    assert c.password == "clave-de-est-001"
    assert c.topic == "idi-fr-05/v1/stations/est-001/readings"
    assert broker.calls == [("create", "est-001")]


def test_the_password_is_not_stored_in_the_database(station_service, admin, db_engine):
    created = station_service.create(admin, new_station())
    with db_engine.connect() as conn:
        row = conn.execute(sa.select(t.credencial_estacion)).one()
        dump = json.dumps(
            [list(map(str, r)) for r in conn.execute(sa.text("SELECT * FROM credencial_estacion"))]
        )
    assert row.usuario_broker == "est-001" and row.sincronizada_con_broker is True
    assert created.credentials.password not in dump  # RQ-61, RQ-93


def test_codes_are_assigned_in_sequence_and_a_custom_code_is_allowed(station_service, admin):
    assert station_service.create(admin, new_station()).station.code == "est-001"
    assert station_service.create(admin, new_station(name="Otra")).station.code == "est-002"
    assert (
        station_service.create(admin, new_station(name="Casera", code="casera-07")).station.code
        == "casera-07"
    )
    assert station_service.create(admin, new_station(name="Otra más")).station.code == "est-004"


def test_create_raises_an_informative_alert_with_the_administrator(
    station_service, admin, db_engine
):
    created = station_service.create(admin, new_station())
    with db_engine.connect() as conn:
        alert = conn.execute(sa.select(t.alerta)).one()
    assert alert.tipo == AlertKind.STATION_CREATED.value
    assert alert.estado == "Informative"
    assert alert.estacion_id == created.station.id
    assert alert.administrador_id == admin.id
    # El texto no lleva el nombre: así la anonimización de la cuenta no deja datos personales (RN-20).
    assert admin.name not in alert.descripcion and admin.email not in alert.descripcion


@pytest.mark.parametrize(
    "overrides,field",
    [
        ({"name": ""}, "name"),
        ({"name": "   "}, "name"),
        ({"name": "x" * 129}, "name"),
        ({"latitude": None}, "location"),
        ({"longitude": None}, "location"),
        ({"latitude": 95.0}, "location"),
        ({"latitude": 40.4, "longitude": -3.7}, "location"),  # fuera de la zona esperada (RQ-39)
        ({"sensors": []}, "sensors"),
        ({"sensors": ["no-existe"]}, "sensors"),
        ({"network": "lora"}, "network"),
        ({"code": "Código Inválido"}, "code"),
        ({"description": "x" * 2001}, "description"),
    ],
)
def test_invalid_data_is_rejected_per_field_and_nothing_is_created(
    station_service, admin, broker, db_engine, overrides, field
):
    with pytest.raises(InvalidValidationError) as error:
        station_service.create(admin, new_station(**overrides))
    assert field in error.value.details["fields"]
    assert count(db_engine, t.estacion) == 0
    assert broker.calls == []  # ni siquiera se tocó el bróker


def test_all_errors_are_reported_together(station_service, admin):
    with pytest.raises(InvalidValidationError) as error:
        station_service.create(
            admin, NewStation(name="", latitude=None, longitude=None, sensors=[])
        )
    assert set(error.value.details["fields"]) == {"name", "location", "sensors"}


def test_a_duplicate_code_is_rejected(station_service, admin):
    station_service.create(admin, new_station(code="casera-07"))
    with pytest.raises(InvalidValidationError) as error:
        station_service.create(admin, new_station(name="Otra", code="casera-07"))
    assert "code" in error.value.details["fields"]


def test_repeated_sensors_are_assigned_once(station_service, admin):
    created = station_service.create(admin, new_station(sensors=["winsen", "winsen", "am2305b"]))
    assert created.station.sensors == ("am2305b", "winsen")


def test_if_the_broker_fails_nothing_is_created(station_service, admin, broker, db_engine):
    broker.fail_create = True
    with pytest.raises(RuntimeError):
        station_service.create(admin, new_station())
    assert count(db_engine, t.estacion) == 0 and count(db_engine, t.alerta) == 0


def test_if_saving_fails_the_broker_user_is_removed(station_service, admin, broker, monkeypatch):
    def boom(**kwargs):
        raise RuntimeError("falló la base de datos")

    monkeypatch.setattr(station_service._repo, "create", boom)
    with pytest.raises(RuntimeError):
        station_service.create(admin, new_station())
    assert broker.calls == [("create", "est-001"), ("revoke", "est-001")]


# -- listar y consultar --------------------------------------------------------------------


def test_the_admin_list_includes_hidden_but_not_deleted_stations(station_service, admin):
    station_service.create(admin, new_station(name="A"))
    b = station_service.create(admin, new_station(name="B")).station
    c = station_service.create(admin, new_station(name="C")).station
    station_service.disable(admin, b.id, hide=True)
    station_service.delete(admin, c.id, "Retirada", ADMIN_PASSWORD)
    listed = {s.name: s.state for s in station_service.list_for_admin()}
    assert listed == {"A": StationState.NO_DATA, "B": StationState.HIDDEN}
    assert [d.station.name for d in station_service.list_deleted()] == ["C"]


def test_a_deleted_station_is_not_found(station_service, admin):
    s = station_service.create(admin, new_station()).station
    station_service.delete(admin, s.id, "Retirada", ADMIN_PASSWORD)
    with pytest.raises(ResourceNotFoundError):
        station_service.get(s.id)
    with pytest.raises(ResourceNotFoundError):
        station_service.get(9999)


# -- editar (HU-2.3.3) ---------------------------------------------------------------------


def test_edit_changes_name_description_and_location(station_service, admin, db_engine):
    s = station_service.create(admin, new_station()).station
    updated = station_service.update(
        admin,
        s.id,
        StationChanges(
            version=s.version,
            name="Nuevo nombre",
            description="Otra",
            latitude=6.16,
            longitude=-75.38,
        ),
    )
    assert (updated.name, updated.description, updated.latitude, updated.longitude) == (
        "Nuevo nombre",
        "Otra",
        6.16,
        -75.38,
    )
    assert updated.version == s.version + 1
    assert updated.code == s.code  # el código no se edita
    with db_engine.connect() as conn:
        kinds = [r.tipo for r in conn.execute(sa.select(t.alerta).order_by(t.alerta.c.id))]
    assert kinds == [AlertKind.STATION_CREATED.value, AlertKind.STATION_EDITED.value]


def test_edit_validates_like_create(station_service, admin):
    s = station_service.create(admin, new_station()).station
    with pytest.raises(InvalidValidationError) as error:
        station_service.update(
            admin, s.id, StationChanges(version=1, name=" ", latitude=40.4, longitude=-3.7)
        )
    assert set(error.value.details["fields"]) == {"name", "location"}
    assert station_service.get(s.id).name == s.name  # no cambió nada


def test_edit_with_nothing_to_change_is_an_error(station_service, admin):
    s = station_service.create(admin, new_station()).station
    with pytest.raises(InvalidValidationError):
        station_service.update(admin, s.id, StationChanges(version=1))


def test_two_administrators_editing_at_once_do_not_overwrite_each_other(station_service, admin):
    """RQ-37: control de versión optimista."""
    s = station_service.create(admin, new_station()).station
    station_service.update(admin, s.id, StationChanges(version=1, name="Cambio del primero"))
    with pytest.raises(ResourceConflictError) as error:
        station_service.update(admin, s.id, StationChanges(version=1, name="Cambio del segundo"))
    assert error.value.details["current_version"] == 2
    assert station_service.get(s.id).name == "Cambio del primero"


def test_a_partial_location_edit_keeps_the_other_coordinate(station_service, admin):
    s = station_service.create(admin, new_station()).station
    updated = station_service.update(admin, s.id, StationChanges(version=1, latitude=6.2))
    assert (updated.latitude, updated.longitude) == (6.2, LON)


def test_the_address_can_be_corrected_by_hand(station_service, admin):
    s = station_service.create(admin, new_station()).station
    updated = station_service.update(
        admin, s.id, StationChanges(version=1, address="Dirección corregida")
    )
    assert updated.address == "Dirección corregida"


# -- deshabilitar, habilitar y mostrar (HU-2.3.4) ----------------------------------------------


def test_disable_without_hiding_keeps_the_station_visible_and_stops_listening(
    station_service, admin, broker
):
    s = station_service.create(admin, new_station()).station
    result = station_service.disable(admin, s.id, hide=False)
    assert result.state is StationState.INACTIVE
    assert ("suspend", s.code) in broker.calls


def test_disable_hiding_goes_to_hidden(station_service, admin):
    s = station_service.create(admin, new_station()).station
    assert station_service.disable(admin, s.id, hide=True).state is StationState.HIDDEN


def test_a_hidden_station_must_be_shown_before_it_is_enabled(station_service, admin, broker):
    s = station_service.create(admin, new_station()).station
    station_service.disable(admin, s.id, hide=True)
    with pytest.raises(ResourceConflictError):
        station_service.enable(admin, s.id)
    shown = station_service.show(admin, s.id)
    assert shown.state is StationState.INACTIVE
    enabled = station_service.enable(admin, s.id)
    assert enabled.state is StationState.NO_DATA
    assert ("resume", s.code) in broker.calls


def test_every_state_action_raises_an_informative_alert(station_service, admin, db_engine):
    s = station_service.create(admin, new_station()).station
    station_service.disable(admin, s.id, hide=True)
    station_service.show(admin, s.id)
    station_service.enable(admin, s.id)
    with db_engine.connect() as conn:
        rows = conn.execute(sa.select(t.alerta).order_by(t.alerta.c.id)).all()
    assert [r.tipo for r in rows] == [
        AlertKind.STATION_CREATED.value,
        AlertKind.STATION_DISABLED.value,
        AlertKind.STATION_SHOWN.value,
        AlertKind.STATION_ENABLED.value,
    ]
    assert all(r.administrador_id == admin.id and r.estado == "Informative" for r in rows)


def test_invalid_actions_change_nothing(station_service, admin):
    s = station_service.create(admin, new_station()).station
    with pytest.raises(ResourceConflictError):
        station_service.enable(admin, s.id)  # no está deshabilitada
    with pytest.raises(ResourceConflictError):
        station_service.show(admin, s.id)  # no está oculta
    station_service.disable(admin, s.id)
    with pytest.raises(ResourceConflictError):
        station_service.disable(admin, s.id)  # ya está inactiva
    assert station_service.get(s.id).state is StationState.INACTIVE


def test_the_version_increases_with_every_state_change(station_service, admin):
    s = station_service.create(admin, new_station()).station
    assert station_service.disable(admin, s.id).version == 2
    assert station_service.enable(admin, s.id).version == 3


# -- eliminar (HU-2.3.5) -----------------------------------------------------------------------------


def test_delete_requires_a_reason_and_a_password(station_service, admin):
    s = station_service.create(admin, new_station()).station
    for reason, password, field in (
        ("", ADMIN_PASSWORD, "reason"),
        ("Motivo", "", "password"),
        ("  ", "", None),
    ):
        with pytest.raises(InvalidValidationError) as error:
            station_service.delete(admin, s.id, reason, password)
        if field:
            assert field in error.value.details["fields"]
    assert station_service.get(s.id).state is StationState.NO_DATA


def test_a_wrong_password_does_not_delete(station_service, admin, broker):
    s = station_service.create(admin, new_station()).station
    with pytest.raises(InvalidValidationError) as error:
        station_service.delete(admin, s.id, "Motivo", "contraseña-incorrecta")
    assert "password" in error.value.details["fields"]
    assert station_service.get(s.id).state is StationState.NO_DATA
    assert ("revoke", s.code) not in broker.calls


def test_a_valid_delete_marks_it_deleted_with_date_administrator_and_reason(
    station_service, admin, db_engine, clock, broker
):
    s = station_service.create(admin, new_station()).station
    clock.advance(hours=1)
    deleted = station_service.delete(admin, s.id, "  Retirada por mantenimiento  ", ADMIN_PASSWORD)
    assert deleted.state is StationState.DELETED
    assert deleted.deleted_by == admin.id
    assert deleted.delete_reason == "Retirada por mantenimiento"
    assert deleted.deleted_at == clock.now
    assert ("revoke", s.code) in broker.calls
    with db_engine.connect() as conn:
        assert conn.execute(sa.select(t.credencial_estacion.c.revocada_en)).scalar_one() is not None
        last = conn.execute(sa.select(t.alerta).order_by(t.alerta.c.id.desc())).first()
    assert last.tipo == AlertKind.STATION_DELETED.value and last.administrador_id == admin.id


def test_deleting_keeps_the_historical_data(station_service, admin, db_engine):
    """RN-04: eliminación lógica, los datos se conservan."""
    s = station_service.create(admin, new_station(sensors=["am2305b"])).station
    store = SqlStore(db_engine)
    pipeline = IngestionPipeline(store, store, store)
    body = {
        "v": 1,
        "station": s.code,
        "ts": "2026-11-18T14:00:00Z",
        "sensors": {"am2305b": {"temperature": 22.0, "humidity": 60.0}},
    }
    pipeline.handle(
        IncomingMessage(
            readings_topic(s.code), s.code, json.dumps(body).encode(), station_service._now()
        )
    )
    before = count(db_engine, t.lectura)
    assert before == 2
    station_service.delete(admin, s.id, "Retirada", ADMIN_PASSWORD)
    assert count(db_engine, t.lectura) == before
    assert count(db_engine, t.estacion) == 1


def test_a_deleted_station_cannot_be_deleted_or_edited_again(station_service, admin):
    s = station_service.create(admin, new_station()).station
    station_service.delete(admin, s.id, "Retirada", ADMIN_PASSWORD)
    with pytest.raises(ResourceNotFoundError):
        station_service.delete(admin, s.id, "Otra vez", ADMIN_PASSWORD)
    with pytest.raises(ResourceNotFoundError):
        station_service.update(admin, s.id, StationChanges(version=1, name="x"))


# -- relación con la ingesta (RN-38) ------------------------------------------------------------------


def _message(code, when):
    body = {
        "v": 1,
        "station": code,
        "ts": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sensors": {"am2305b": {"temperature": 22.0, "humidity": 60.0}},
    }
    return IncomingMessage(readings_topic(code), code, json.dumps(body).encode(), when)


def test_a_disabled_station_stops_being_listened_to_and_resumes_when_enabled(
    station_service, admin, db_engine, clock
):
    s = station_service.create(admin, new_station(sensors=["am2305b"])).station
    store = SqlStore(db_engine)
    pipeline = IngestionPipeline(store, store, store)

    first = pipeline.handle(_message(s.code, clock.now))
    assert first.outcome is Outcome.ACCEPTED and first.station_state is StationState.ACTIVE

    station_service.disable(admin, s.id)
    clock.advance(seconds=30)
    ignored = pipeline.handle(_message(s.code, clock.now))
    assert ignored.reason is Reason.STATION_NOT_LISTENING  # RN-38
    assert count(db_engine, t.lectura) == 2

    station_service.enable(admin, s.id)
    assert station_service.get(s.id).state is StationState.NO_DATA  # hasta el primer mensaje
    clock.advance(seconds=30)
    again = pipeline.handle(_message(s.code, clock.now))
    assert again.outcome is Outcome.ACCEPTED and again.station_state is StationState.ACTIVE
    assert count(db_engine, t.lectura) == 4


def test_a_newly_created_station_accepts_its_first_message(
    station_service, admin, db_engine, clock
):
    s = station_service.create(admin, new_station()).station
    assert s.state is StationState.NO_DATA
    store = SqlStore(db_engine)
    body = {
        "v": 1,
        "station": s.code,
        "ts": clock.now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sensors": {
            "am2305b": {"temperature": 22.0, "humidity": 60.0},
            "honeywell": {"pm10": 1, "pm25": 1, "pm1": 1},
            "winsen": {"temperature": 22.0, "humidity": 60.0, "pm25": 5},
        },
    }
    result = IngestionPipeline(store, store, store).handle(
        IncomingMessage(readings_topic(s.code), s.code, json.dumps(body).encode(), clock.now)
    )
    assert result.outcome is Outcome.ACCEPTED
    assert result.stored == 2 + 3 + 3
