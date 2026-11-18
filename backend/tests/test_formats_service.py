"""F2.5: formatos del mensaje (HU-2.5.3, 2.5.4 y 2.5.5): servicio, versionado e ingesta."""

import json

import pytest
import sqlalchemy as sa

from app.catalog.repository import SqlCatalogRepository
from app.core.exceptions import InvalidValidationError, ResourceNotFoundError
from app.db import tables as t
from app.db.store import SqlStore
from app.formats.repository import SqlFormatRepository
from app.formats.service import FormatService
from app.ingestion.models import Outcome, Reason, StationState
from app.ingestion.mqtt_client import IncomingMessage
from app.ingestion.pipeline import IngestionPipeline
from app.ingestion.topics import readings_topic
from app.stations.models import NewStation
from app.stations.repository import SqlStationRepository

LAT, LON = 6.1552, -75.3738


@pytest.fixture
def formats(db_engine, clock) -> FormatService:
    return FormatService(
        SqlFormatRepository(db_engine),
        SqlCatalogRepository(db_engine),
        SqlStationRepository(db_engine),
        now_fn=clock,
    )


def casera_definition(prefix="datos"):
    return {
        "station": {"path": "id"},
        "timestamp": {"path": "fecha", "format": "%d/%m/%Y %H:%M:%S"},
        "values": [
            {"sensor": "honeywell", "variable": "pm25", "path": f"{prefix}.pm25"},
            {"sensor": "honeywell", "variable": "pm10", "path": f"{prefix}.pm10"},
            {"sensor": "honeywell", "variable": "pm1", "path": f"{prefix}.pm1"},
        ],
    }


def casera_message(code, clock, prefix="datos", pm25=8.5):
    return {
        "id": code,
        "fecha": clock.now.strftime("%d/%m/%Y %H:%M:%S"),
        prefix: {"pm25": pm25, "pm10": 12, "pm1": 5},
    }


def make_station(station_service, admin, name="Casera", sensors=("honeywell",), code=None):
    return station_service.create(
        admin, NewStation(name=name, latitude=LAT, longitude=LON, sensors=list(sensors), code=code)
    ).station


def send(db_engine, station, data, clock):
    store = SqlStore(db_engine)
    return IngestionPipeline(store, store, store).handle(
        IncomingMessage(
            readings_topic(station.code), station.code, json.dumps(data).encode(), clock.now
        )
    )


def count(engine, table):
    with engine.connect() as conn:
        return conn.execute(sa.select(sa.func.count()).select_from(table)).scalar_one()


# -- HU-2.5.3: configurar --------------------------------------------------------------------------


def test_save_a_format_for_a_station(formats, admin):
    saved = formats.create(admin, "Casera DHT", "Formato de las caseras", casera_definition())
    assert saved.name == "Casera DHT" and saved.version == 1
    assert saved.definition == casera_definition() | {"station": {"path": "id"}}
    assert saved.stations == ()
    assert [f.name for f in formats.list_formats()] == ["Casera DHT"]


def test_an_invalid_format_is_rejected_and_not_applied(formats, admin, db_engine):
    with pytest.raises(InvalidValidationError) as error:
        formats.create(admin, "Malo", None, {"timestamp": {"path": "a b"}, "values": []})
    assert {"timestamp.path", "values"} <= set(error.value.details["fields"])
    assert count(db_engine, t.formato_mensaje) == 0


def test_the_format_must_use_sensors_and_variables_of_the_catalog(formats, admin):
    bad_sensor = casera_definition()
    bad_sensor["values"].append({"sensor": "no_existe", "variable": "pm25", "path": "x"})
    with pytest.raises(InvalidValidationError) as error:
        formats.create(admin, "F1", None, bad_sensor)
    assert "no existe en el catálogo" in error.value.details["fields"]["values[3].sensor"]
    bad_variable = casera_definition()
    bad_variable["values"].append({"sensor": "honeywell", "variable": "co2", "path": "x"})
    with pytest.raises(InvalidValidationError) as error:
        formats.create(admin, "F2", None, bad_variable)
    assert "no mide co2" in error.value.details["fields"]["values[3].variable"]


def test_name_is_required_and_unique(formats, admin):
    formats.create(admin, "Casera", None, casera_definition())
    for name, field in (("", "name"), ("  ", "name"), ("casera", "name"), ("x" * 65, "name")):
        with pytest.raises(InvalidValidationError) as error:
            formats.create(admin, name, None, casera_definition())
        assert field in error.value.details["fields"]


def test_the_template_is_the_base_format_built_from_the_catalog(formats):
    template = formats.base_template()
    assert template["timestamp"] == {"path": "ts", "format": "auto"}
    assert len(template["values"]) == 16 and len(template["errors"]) == 3
    assert {
        "sensor": "honeywell",
        "variable": "pm25",
        "path": "sensors.honeywell.pm25",
    } in template["values"]


def test_the_template_interprets_a_base_message_like_the_base_format(
    formats, admin, station_service, db_engine, clock
):
    """Un formato equivalente al base se comporta igual que no tener formato."""
    base = make_station(station_service, admin, "Base", ("winsen", "honeywell", "am2305b"))
    custom = make_station(station_service, admin, "Equivalente", ("winsen", "honeywell", "am2305b"))
    saved = formats.create(admin, "Equivalente al base", None, formats.base_template())
    formats.assign_to_station(custom.id, saved.id)
    message = lambda code: {  # noqa: E731
        "v": 1,
        "station": code,
        "ts": clock.now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sensors": {
            "winsen": {"temperature": 24.1, "humidity": 61.2, "pm25": 9},
            "honeywell": {"pm10": 13, "pm25": 8, "pm1": 5},
            "am2305b": {"temperature": 24.3, "humidity": 60.8},
        },
    }
    a = send(db_engine, base, message(base.code), clock)
    b = send(db_engine, custom, message(custom.code), clock)
    assert (
        (a.outcome, a.stored, a.corrected)
        == (b.outcome, b.stored, b.corrected)
        == (Outcome.ACCEPTED, 8, False)
    )


# -- asignación y uso por estación -----------------------------------------------------------------------


def test_each_station_interprets_its_messages_with_its_own_format(
    formats, admin, station_service, db_engine, clock
):
    """HU-2.5.3, criterio 3."""
    a = make_station(station_service, admin, "A", code="casera-a")
    b = make_station(station_service, admin, "B", code="casera-b")
    fa = formats.create(admin, "Formato A", None, casera_definition("datos"))
    fb = formats.create(admin, "Formato B", None, casera_definition("lecturas.hw"))
    formats.assign_to_station(a.id, fa.id)
    formats.assign_to_station(b.id, fb.id)
    assert formats.get(fa.id).stations == ("casera-a",)

    ra = send(db_engine, a, casera_message(a.code, clock, "datos"), clock)
    rb = send(
        db_engine,
        b,
        {
            "id": b.code,
            "fecha": clock.now.strftime("%d/%m/%Y %H:%M:%S"),
            "lecturas": {"hw": {"pm25": 7, "pm10": 11, "pm1": 4}},
        },
        clock,
    )
    assert ra.outcome is rb.outcome is Outcome.ACCEPTED and ra.stored == rb.stored == 3
    # El mensaje de A llega a B (que espera otra estructura): se rechaza, no se interpreta mal.
    wrong = send(db_engine, b, casera_message(b.code, clock, "datos"), clock)
    assert wrong.outcome is Outcome.REJECTED and wrong.reason is Reason.SCHEMA_INVALID
    assert "Formato B" in wrong.detail and "lecturas.hw" in wrong.detail


def test_a_station_without_format_keeps_using_the_base_one(
    formats, admin, station_service, db_engine, clock
):
    s = make_station(station_service, admin, "Base", ("honeywell",))
    result = send(
        db_engine,
        s,
        {
            "v": 1,
            "station": s.code,
            "ts": clock.now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sensors": {"honeywell": {"pm10": 1, "pm25": 1, "pm1": 1}},
        },
        clock,
    )
    assert result.outcome is Outcome.ACCEPTED
    # Y un mensaje con la forma de otra estación se rechaza.
    assert send(db_engine, s, casera_message(s.code, clock), clock).reason is Reason.SCHEMA_INVALID


def test_a_station_can_go_back_to_the_base_format(
    formats, admin, station_service, db_engine, clock
):
    s = make_station(station_service, admin, code="casera-a")
    saved = formats.create(admin, "Casera", None, casera_definition())
    formats.assign_to_station(s.id, saved.id)
    assert send(db_engine, s, casera_message(s.code, clock), clock).outcome is Outcome.ACCEPTED
    formats.assign_to_station(s.id, None)
    clock.advance(seconds=30)
    assert send(db_engine, s, casera_message(s.code, clock), clock).reason is Reason.SCHEMA_INVALID


def test_assign_validates_station_and_format(formats, admin, station_service):
    s = make_station(station_service, admin)
    with pytest.raises(ResourceNotFoundError):
        formats.assign_to_station(s.id, 999)
    with pytest.raises(ResourceNotFoundError):
        formats.assign_to_station(999, None)


def test_a_custom_timestamp_pattern_and_missing_timestamp(
    formats, admin, station_service, db_engine, clock
):
    s = make_station(station_service, admin, code="casera-a")
    formats.assign_to_station(s.id, formats.create(admin, "Casera", None, casera_definition()).id)
    ok = send(db_engine, s, casera_message(s.code, clock), clock)
    assert (
        ok.outcome is Outcome.ACCEPTED and not ok.corrected
    )  # el patrón indicado la convierte sin marcarla
    clock.advance(seconds=30)
    data = casera_message(s.code, clock)
    del data["fecha"]
    missing = send(db_engine, s, data, clock)
    assert (
        missing.outcome is Outcome.ACCEPTED and missing.corrected
    )  # hora de llegada, marcada (RN-33)


def test_the_station_in_the_message_must_match_the_topic_even_with_a_custom_format(
    formats, admin, station_service, db_engine, clock
):
    s = make_station(station_service, admin, code="casera-a")
    formats.assign_to_station(s.id, formats.create(admin, "Casera", None, casera_definition()).id)
    result = send(db_engine, s, casera_message("otra-estacion", clock), clock)
    assert result.reason is Reason.IDENTITY_MISMATCH


# -- HU-2.5.5: versiones ------------------------------------------------------------------------------


def test_a_change_creates_a_new_version_and_the_old_one_is_kept(formats, admin):
    saved = formats.create(admin, "Casera", None, casera_definition("datos"))
    updated = formats.new_version(admin, saved.id, casera_definition("lecturas"))
    assert updated.version == 2 and updated.definition["values"][0]["path"] == "lecturas.pm25"
    history = formats.history(saved.id)
    assert [(v.number, v.active) for v in history] == [(2, True), (1, False)]
    assert history[1].definition["values"][0]["path"] == "datos.pm25"  # la anterior no se tocó
    assert all(v.created_by == admin.id and v.valid_from for v in history)


def test_saving_the_same_content_is_not_a_new_version(formats, admin):
    saved = formats.create(admin, "Casera", None, casera_definition())
    with pytest.raises(InvalidValidationError):
        formats.new_version(admin, saved.id, casera_definition())
    assert len(formats.history(saved.id)) == 1


def test_an_invalid_new_version_keeps_the_current_one(formats, admin):
    saved = formats.create(admin, "Casera", None, casera_definition())
    with pytest.raises(InvalidValidationError):
        formats.new_version(admin, saved.id, {"timestamp": {"path": "x y"}, "values": []})
    assert formats.get(saved.id).version == 1


def test_messages_after_a_new_version_use_it_and_the_old_shape_is_rejected(
    formats, admin, station_service, db_engine, clock
):
    """HU-2.5.5, criterios 1 y 3."""
    s = make_station(station_service, admin, code="casera-a")
    saved = formats.create(admin, "Casera", None, casera_definition("datos"))
    formats.assign_to_station(s.id, saved.id)
    assert (
        send(db_engine, s, casera_message(s.code, clock, "datos"), clock).outcome
        is Outcome.ACCEPTED
    )

    formats.new_version(admin, saved.id, casera_definition("lecturas"))
    clock.advance(seconds=30)
    old_shape = send(db_engine, s, casera_message(s.code, clock, "datos"), clock)
    assert old_shape.outcome is Outcome.REJECTED  # no cumple la versión vigente
    assert count(db_engine, t.mensaje_rechazado) >= 1  # y se registra
    clock.advance(seconds=30)
    new_shape = send(db_engine, s, casera_message(s.code, clock, "lecturas"), clock)
    assert new_shape.outcome is Outcome.ACCEPTED


def test_restoring_an_old_version_creates_a_new_one_with_its_content(
    formats, admin, station_service, db_engine, clock
):
    s = make_station(station_service, admin, code="casera-a")
    saved = formats.create(admin, "Casera", None, casera_definition("datos"))
    formats.assign_to_station(s.id, saved.id)
    formats.new_version(admin, saved.id, casera_definition("lecturas"))
    restored = formats.restore(admin, saved.id, 1)
    assert restored.version == 3 and restored.definition["values"][0]["path"] == "datos.pm25"
    assert [v.number for v in formats.history(saved.id)] == [3, 2, 1]  # nada se borra
    assert (
        send(db_engine, s, casera_message(s.code, clock, "datos"), clock).outcome
        is Outcome.ACCEPTED
    )
    with pytest.raises(ResourceNotFoundError):
        formats.restore(admin, saved.id, 99)


def test_an_unknown_format_is_404(formats, admin):
    with pytest.raises(ResourceNotFoundError):
        formats.get(1)
    with pytest.raises(ResourceNotFoundError):
        formats.new_version(admin, 1, casera_definition())
    with pytest.raises(ResourceNotFoundError):
        formats.history(1)


# -- HU-2.5.4: probar ------------------------------------------------------------------------------------


def test_testing_shows_station_date_values_and_what_is_missing(formats, clock):
    sample = {
        "id": "casera-a",
        "fecha": clock.now.strftime("%d/%m/%Y %H:%M:%S"),
        "datos": {"pm25": 8.5, "pm10": 12},
    }
    result = formats.test(sample, definition=casera_definition(), station_code=None)
    assert result["valid_definition"] and result["sample_error"] is None
    assert result["station"]["value"] == "casera-a"
    assert {(r["variable"], r["value"]) for r in result["recognized"]} == {
        ("pm25", 8.5),
        ("pm10", 12.0),
    }
    assert result["missing"] == [{"sensor": "honeywell", "variable": "pm1", "path": "datos.pm1"}]
    ts = result["timestamp"]
    assert (
        ts["readable"] and ts["contract_format"] is True and ts["within_tolerance_of_now"] is True
    )


def test_testing_reports_which_field_fails(formats):
    result = formats.test(
        {"id": "x-1", "fecha": "ayer", "datos": {"pm25": "alto"}}, definition=casera_definition()
    )
    assert any("alto" in p for p in result["problems"])
    assert result["timestamp"]["readable"] is False
    assert {m["variable"] for m in result["missing"]} == {"pm10", "pm1"}


def test_testing_accepts_pasted_json_text_and_reports_syntax_errors(formats):
    ok = formats.test(
        '{"id": "x-1", "fecha": "18/11/2026 14:30:00", "datos": {"pm25": 1}}',
        definition=casera_definition(),
    )
    assert ok["sample_error"] is None and len(ok["recognized"]) == 1
    bad = formats.test('{"id": "x-1", "datos": ', definition=casera_definition())
    assert "no es JSON válido" in bad["sample_error"]
    assert (
        "debe ser un objeto"
        in formats.test("[1, 2]", definition=casera_definition())["sample_error"]
    )
    assert (
        "demasiado grande"
        in formats.test("{" + " " * 9000 + "}", definition=casera_definition())["sample_error"]
    )


def test_testing_an_invalid_format_returns_its_errors_instead_of_raising(formats):
    result = formats.test({"id": 1}, definition={"timestamp": {"path": "a b"}, "values": []})
    assert result["valid_definition"] is False and "timestamp.path" in result["definition_errors"]


def test_testing_a_saved_format_by_id_and_requires_one_of_them(formats, admin):
    saved = formats.create(admin, "Casera", None, casera_definition())
    result = formats.test({"id": "x-1", "datos": {"pm25": 1}}, format_id=saved.id)
    assert result["valid_definition"] and len(result["recognized"]) == 1
    with pytest.raises(InvalidValidationError):
        formats.test({"id": "x"})


def test_testing_flags_values_the_station_has_not_assigned(formats, admin, station_service):
    s = make_station(station_service, admin, "Con un sensor", ("am2305b",), code="casera-a")
    sample = {
        "id": "casera-a",
        "fecha": "18/11/2026 14:30:00",
        "datos": {"pm25": 1, "pm10": 2, "pm1": 3},
    }
    result = formats.test(sample, definition=casera_definition(), station_code=s.code)
    assert result["station"]["matches_station"] is True
    assert set(result["unassigned"]) == {"honeywell.pm25", "honeywell.pm10", "honeywell.pm1"}
    unknown = formats.test(sample, definition=casera_definition(), station_code="no-existe")
    assert any("no existe" in p for p in unknown["problems"])


def test_testing_stores_no_reading_and_changes_nothing(
    formats, admin, station_service, db_engine, clock
):
    """HU-2.5.4, criterio 3."""
    s = make_station(station_service, admin, code="casera-a")
    saved = formats.create(admin, "Casera", None, casera_definition())
    before = (
        count(db_engine, t.lectura),
        count(db_engine, t.recepcion),
        count(db_engine, t.alerta),
        count(db_engine, t.formato_version),
        count(db_engine, t.mensaje_rechazado),
    )
    for _ in range(3):
        formats.test(casera_message(s.code, clock), format_id=saved.id, station_code=s.code)
    formats.test("no es json", definition=casera_definition())
    after = (
        count(db_engine, t.lectura),
        count(db_engine, t.recepcion),
        count(db_engine, t.alerta),
        count(db_engine, t.formato_version),
        count(db_engine, t.mensaje_rechazado),
    )
    assert after == before
    assert station_service.get(s.id).state is StationState.NO_DATA
