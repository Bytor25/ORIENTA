"""HU-4.2.2: alinear por minuto las lecturas de varias estaciones, sin interpolar."""

from datetime import UTC, datetime, timedelta

import pytest
import sqlalchemy as sa

from app.calibration.alignment import (
    MinuteMean,
    SeriesSpec,
    align,
    bucket_readings,
    minute_start,
)
from app.calibration.repository import SqlCalibrationRepository
from app.calibration.service import CalibrationAlignmentService
from app.core.exceptions import InvalidValidationError, ResourceNotFoundError
from app.db import tables as t
from app.stations.models import NewStation

T0 = datetime(2026, 11, 1, 10, 0, 0, tzinfo=UTC)


def at(minutes=0, seconds=0):
    return T0 + timedelta(minutes=minutes, seconds=seconds)


# -- lógica pura ----------------------------------------------------------------------------------


def test_minute_start_rounds_down_and_treats_naive_times_as_utc():
    assert minute_start(at(0, 59)) == minute_start(at(0, 0))
    assert minute_start(at(1, 0)) == minute_start(at(0, 0)) + 60
    assert minute_start(datetime(2026, 11, 1, 10, 0, 30)) == minute_start(at(0, 30))


def test_readings_in_the_same_minute_are_averaged_and_counted():
    out = bucket_readings([(at(0, 5), 10.0), (at(0, 40), 20.0), (at(1, 1), 7.0), (at(2), None)])
    assert out[minute_start(at(0))] == MinuteMean(15.0, 2)
    assert out[minute_start(at(1))] == MinuteMean(7.0, 1)
    assert minute_start(at(2)) not in out  # un valor vacío no cuenta


def test_only_minutes_with_data_in_every_series_are_kept():
    a = bucket_readings([(at(0), 1.0), (at(1), 2.0), (at(2), 3.0), (at(5), 6.0)])
    b = bucket_readings([(at(1), 20.0), (at(2), 30.0), (at(3), 40.0)])
    result = align({"x": a, "ref": b})
    assert [r.minute for r in result.rows] == [at(1), at(2)]
    assert result.column("x") == [2.0, 3.0] and result.column("ref") == [20.0, 30.0]
    reports = {r.label: r for r in result.reports}
    assert reports["x"].minutes_with_data == 4 and reports["ref"].minutes_with_data == 3
    assert reports["x"].minutes_used == reports["ref"].minutes_used == 2


def test_a_gap_is_excluded_and_never_interpolated():
    a = bucket_readings([(at(0), 1.0), (at(10), 11.0)])
    b = bucket_readings([(at(0), 5.0), (at(10), 15.0)])
    result = align({"x": a, "ref": b})
    assert result.count == 2  # los 9 minutos de en medio no se rellenan


def test_disjoint_series_give_an_empty_result():
    a = bucket_readings([(at(0), 1.0)])
    b = bucket_readings([(at(1), 1.0)])
    assert align({"x": a, "ref": b}).count == 0


def test_three_series_need_data_in_all_three():
    a = bucket_readings([(at(0), 1.0), (at(1), 1.0)])
    b = bucket_readings([(at(0), 2.0), (at(1), 2.0)])
    c = bucket_readings([(at(1), 3.0)])
    result = align({"x": a, "ref": b, "aux": c})
    assert [r.minute for r in result.rows] == [at(1)]
    assert result.rows[0].values == {"x": 1.0, "ref": 2.0, "aux": 3.0}


# -- con la base de datos ---------------------------------------------------------------------------------


def make(station_service, admin, name, sensors=("honeywell",)):
    return station_service.create(
        admin, NewStation(name, 6.1552, -75.3738, list(sensors), address="Calle 1")
    ).station


def put(engine, station_id, sensor, variable, when, value, corrected=False):
    with engine.begin() as conn:
        sid = conn.execute(
            sa.select(t.sensor_catalogo.c.id).where(t.sensor_catalogo.c.clave == sensor)
        ).scalar_one()
        vid = conn.execute(
            sa.select(t.variable.c.id).where(t.variable.c.clave == variable)
        ).scalar_one()
        conn.execute(
            sa.insert(t.lectura).values(
                tiempo=when,
                estacion_id=station_id,
                sensor_id=sid,
                variable_id=vid,
                valor=value,
                corregida=corrected,
            )
        )


@pytest.fixture
def service(db_engine) -> CalibrationAlignmentService:
    return CalibrationAlignmentService(SqlCalibrationRepository(db_engine))


def spec(label, station, sensor="honeywell", variable="pm25"):
    return SeriesSpec(label, station.code, sensor, variable)


def test_two_stations_are_aligned_by_minute_with_averages(
    service, station_service, admin, db_engine
):
    home = make(station_service, admin, "Casera")
    ref = make(station_service, admin, "Referencia")
    for minute, (low, high) in enumerate([(10, 12), (20, 22), (30, 32)]):
        put(db_engine, home.id, "honeywell", "pm25", at(minute, 5), low)
        put(db_engine, home.id, "honeywell", "pm25", at(minute, 35), high)  # 2 lecturas por minuto
        put(db_engine, ref.id, "honeywell", "pm25", at(minute, 20), low + 1)
    put(db_engine, ref.id, "honeywell", "pm25", at(7), 99)  # minuto sin datos en la casera
    result = service.align([spec("x", home), spec("ref", ref)], at(0), at(10))
    assert result.column("x") == [11.0, 21.0, 31.0]
    assert result.column("ref") == [11.0, 21.0, 31.0]
    assert [r.minute for r in result.rows] == [at(0), at(1), at(2)]


def test_a_different_variable_can_be_an_auxiliary_series(
    service, station_service, admin, db_engine
):
    home = make(station_service, admin, "Casera", ("honeywell", "am2305b"))
    ref = make(station_service, admin, "Referencia")
    for minute in range(3):
        put(db_engine, home.id, "honeywell", "pm25", at(minute), 10 + minute)
        put(db_engine, home.id, "am2305b", "humidity", at(minute), 60 + minute)
        put(db_engine, ref.id, "honeywell", "pm25", at(minute), 12 + minute)
    result = service.align(
        [spec("x", home), spec("ref", ref), spec("hum", home, "am2305b", "humidity")],
        at(0),
        at(5),
    )
    assert result.column("hum") == [60.0, 61.0, 62.0]


def test_the_period_is_half_open_and_excludes_other_times(
    service, station_service, admin, db_engine
):
    a, b = make(station_service, admin, "A"), make(station_service, admin, "B")
    for minute in (-1, 0, 1, 2):
        for s in (a, b):
            put(db_engine, s.id, "honeywell", "pm25", at(minute), 1.0)
    result = service.align([spec("x", a), spec("ref", b)], at(0), at(2))
    assert [r.minute for r in result.rows] == [at(0), at(1)]


def test_corrected_timestamps_are_excluded_by_default_and_reported(
    service, station_service, admin, db_engine
):
    a, b = make(station_service, admin, "A"), make(station_service, admin, "B")
    for minute in range(3):
        put(db_engine, b.id, "honeywell", "pm25", at(minute), 5.0)
    put(db_engine, a.id, "honeywell", "pm25", at(0), 1.0)
    put(db_engine, a.id, "honeywell", "pm25", at(1), 2.0, corrected=True)
    put(db_engine, a.id, "honeywell", "pm25", at(2), 3.0)
    default = service.align([spec("x", a), spec("ref", b)], at(0), at(5))
    assert [r.minute for r in default.rows] == [at(0), at(2)]
    assert {r.label: r.excluded_corrected_readings for r in default.reports} == {"x": 1, "ref": 0}
    included = service.align([spec("x", a), spec("ref", b)], at(0), at(5), include_corrected=True)
    assert included.count == 3 and included.reports[0].excluded_corrected_readings == 0


def test_hidden_and_unknown_stations_cannot_be_used(service, station_service, admin):
    visible = make(station_service, admin, "Visible")
    hidden = make(station_service, admin, "Oculta")
    station_service.disable(admin, hidden.id, hide=True)
    with pytest.raises(ResourceNotFoundError):
        service.align([spec("x", visible), spec("ref", hidden)], at(0), at(5))
    ghost = SeriesSpec("ref", "est-999", "honeywell", "pm25")
    with pytest.raises(ResourceNotFoundError):
        service.align([spec("x", visible), ghost], at(0), at(5))


def test_invalid_requests_are_rejected(service, station_service, admin):
    a = make(station_service, admin, "A")
    with pytest.raises(InvalidValidationError):
        service.align([spec("x", a)], at(0), at(5))  # una sola serie
    with pytest.raises(InvalidValidationError):
        service.align([spec("x", a), spec("x", a)], at(0), at(5))  # etiquetas repetidas
    with pytest.raises(InvalidValidationError):
        service.align([spec("x", a), spec("ref", a)], at(5), at(0))  # periodo al revés
