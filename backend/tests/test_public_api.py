"""F3.1 y F3.2: consulta pública sin sesión (mapa, listado, detalle, gráficos y tablas)."""

from datetime import timedelta

import pytest
import sqlalchemy as sa

from app.api import deps
from app.db import tables as t
from app.main import app
from app.stations.models import NewStation

BASE = "/api/v1/public"


@pytest.fixture
def public_api(api, clock):
    app.dependency_overrides[deps.get_clock] = lambda: clock
    return api


def make(station_service, admin, name, sensors=("honeywell",)):
    return station_service.create(
        admin, NewStation(name, 6.1552, -75.3738, list(sensors), address="Calle 1")
    ).station


def put(engine, station_id, sensor, variable, when, value):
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
                corregida=False,
            )
        )


# -- visibilidad (RN-39) -------------------------------------------------------------------------


def test_anyone_can_list_stations_without_logging_in(public_api, station_service, admin):
    make(station_service, admin, "Parque")
    response = public_api.get(f"{BASE}/stations")
    assert response.status_code == 200
    [item] = response.json()
    assert item["code"] == "est-001" and item["name"] == "Parque" and item["address"] == "Calle 1"
    assert item["state"] == "NoData" and item["sensors"][0]["key"] == "honeywell"


def test_hidden_and_deleted_stations_never_appear(public_api, station_service, admin):
    visible = make(station_service, admin, "Visible")
    hidden = make(station_service, admin, "Oculta")
    gone = make(station_service, admin, "Borrada")
    station_service.disable(admin, hidden.id, hide=True)
    from conftest import ADMIN_PASSWORD

    station_service.delete(admin, gone.id, "Retirada", ADMIN_PASSWORD)
    assert [s["code"] for s in public_api.get(f"{BASE}/stations").json()] == [visible.code]
    assert public_api.get(f"{BASE}/stations/{hidden.code}").status_code == 404
    assert public_api.get(f"{BASE}/stations/{gone.code}").status_code == 404


def test_hidden_stations_are_excluded_from_charts_and_tables_too(
    public_api, station_service, admin, db_engine, clock
):
    visible = make(station_service, admin, "Visible")
    hidden = make(station_service, admin, "Oculta")
    for s in (visible, hidden):
        put(db_engine, s.id, "honeywell", "pm25", clock.now - timedelta(minutes=5), 10.0)
    station_service.disable(admin, hidden.id, hide=True)
    series = public_api.get(
        f"{BASE}/series", params={"sensor": "honeywell", "variable": "pm25"}
    ).json()
    assert [s["station_code"] for s in series["series"]] == [visible.code]
    explicit = public_api.get(
        f"{BASE}/series", params={"sensor": "honeywell", "variable": "pm25", "station": hidden.code}
    )
    assert explicit.json()["series"] == []  # pedirla por nombre tampoco la revela
    rows = public_api.get(f"{BASE}/readings").json()
    assert {r["station_code"] for r in rows} == {visible.code}


def test_no_stations_gives_an_empty_list(public_api):
    assert public_api.get(f"{BASE}/stations").json() == []


def test_public_responses_carry_no_admin_data(public_api, station_service, admin):
    make(station_service, admin, "Parque")
    body = public_api.get(f"{BASE}/stations").text
    for secret in ("password", "credential", "deleted_by", "email", "admin"):
        assert secret not in body.lower()


# -- detalle y alertas -----------------------------------------------------------------------------


def test_detail_shows_last_value_of_each_variable_with_unit(
    public_api, station_service, admin, db_engine, clock
):
    s = make(station_service, admin, "Parque")
    put(db_engine, s.id, "honeywell", "pm25", clock.now - timedelta(minutes=10), 20.0)
    put(db_engine, s.id, "honeywell", "pm25", clock.now - timedelta(minutes=1), 22.5)
    detail = public_api.get(f"{BASE}/stations/{s.code}").json()
    [values] = [x["values"] for x in detail["sensors"] if x["key"] == "honeywell"]
    pm25 = next(v for v in values if v["variable"] == "pm25")
    assert pm25["value"] == 22.5 and pm25["unit"]  # solo el último valor


def test_detail_of_a_station_without_data_has_no_values(public_api, station_service, admin):
    s = make(station_service, admin, "Parque")
    detail = public_api.get(f"{BASE}/stations/{s.code}").json()
    assert detail["last_message_at"] is None and detail["sensors"][0]["values"] == []


def test_unknown_station_is_404(public_api):
    assert public_api.get(f"{BASE}/stations/no-existe").status_code == 404


def test_open_alerts_are_shown_with_their_level(
    public_api, station_service, admin, db_engine, clock
):
    s = make(station_service, admin, "Parque")
    with db_engine.begin() as conn:
        sid = conn.execute(
            sa.select(t.sensor_catalogo.c.id).where(t.sensor_catalogo.c.clave == "honeywell")
        ).scalar_one()
        vid = conn.execute(
            sa.select(t.variable.c.id).where(t.variable.c.clave == "pm25")
        ).scalar_one()
        conn.execute(
            sa.insert(t.alerta).values(
                tipo="threshold",
                estado="Critical",
                estacion_id=s.id,
                sensor_id=sid,
                variable_id=vid,
                abierta_en=clock.now,
                descripcion="PM2.5 alto",
            )
        )
        conn.execute(
            sa.insert(t.alerta).values(
                tipo="threshold",
                estado="Warning",
                estacion_id=s.id,
                sensor_id=sid,
                variable_id=vid,
                abierta_en=clock.now - timedelta(days=1),
                cerrada_en=clock.now - timedelta(hours=1),
                descripcion="cerrada",
            )
        )
    detail = public_api.get(f"{BASE}/stations/{s.code}").json()
    assert detail["alerts"] == [{"sensor": "honeywell", "variable": "pm25", "level": "Critical"}]
    assert "PM2.5 alto" not in str(detail)  # el texto interno de la alerta no se publica


# -- catálogo ------------------------------------------------------------------------------------------


def test_catalog_lists_the_variables_of_each_sensor(public_api):
    catalog = {
        s["key"]: {v["key"] for v in s["variables"]}
        for s in public_api.get(f"{BASE}/catalog").json()
    }
    assert "pm25" in catalog["honeywell"]
    assert catalog["honeywell"] != set()


# -- series --------------------------------------------------------------------------------------------


def test_series_aggregates_by_interval_with_min_max_and_count(
    public_api, station_service, admin, db_engine, clock
):
    s = make(station_service, admin, "Parque")
    start = clock.now.replace(minute=0, second=0, microsecond=0) - timedelta(hours=2)
    for minute, value in ((1, 10.0), (4, 20.0), (8, 30.0)):
        put(db_engine, s.id, "honeywell", "pm25", start + timedelta(minutes=minute), value)
    body = public_api.get(
        f"{BASE}/series", params={"sensor": "honeywell", "variable": "pm25", "range": "24h"}
    ).json()
    assert body["interval_seconds"] == 600 and body["unit"] and body["variable_name"]
    [point] = body["series"][0]["points"]
    assert (point["average"], point["minimum"], point["maximum"], point["count"]) == (
        20.0,
        10.0,
        30.0,
        3,
    )


def test_gaps_are_not_interpolated(public_api, station_service, admin, db_engine, clock):
    s = make(station_service, admin, "Parque")
    hour = clock.now.replace(minute=0, second=0, microsecond=0)
    put(db_engine, s.id, "honeywell", "pm25", hour - timedelta(hours=10), 5.0)
    put(db_engine, s.id, "honeywell", "pm25", hour - timedelta(hours=2), 9.0)
    points = public_api.get(
        f"{BASE}/series", params={"sensor": "honeywell", "variable": "pm25"}
    ).json()["series"][0]["points"]
    assert len(points) == 2  # nada entre los dos: el hueco queda sin puntos


def test_the_range_limits_the_data(public_api, station_service, admin, db_engine, clock):
    s = make(station_service, admin, "Parque")
    put(db_engine, s.id, "honeywell", "pm25", clock.now - timedelta(days=3), 5.0)
    put(db_engine, s.id, "honeywell", "pm25", clock.now - timedelta(hours=1), 9.0)

    def count(rng):
        body = public_api.get(
            f"{BASE}/series", params={"sensor": "honeywell", "variable": "pm25", "range": rng}
        ).json()
        return sum(p["count"] for p in body["series"][0]["points"])

    assert (count("24h"), count("7d"), count("1y")) == (1, 2, 2)


def test_long_ranges_use_daily_intervals_to_stay_light(public_api):
    for rng, seconds in (("24h", 600), ("7d", 3600), ("30d", 21600), ("1y", 86400), ("2y", 86400)):
        body = public_api.get(
            f"{BASE}/series", params={"sensor": "honeywell", "variable": "pm25", "range": rng}
        ).json()
        assert body["interval_seconds"] == seconds


def test_several_stations_give_one_series_each(
    public_api, station_service, admin, db_engine, clock
):
    a = make(station_service, admin, "A")
    b = make(station_service, admin, "B")
    for s, v in ((a, 10.0), (b, 40.0)):
        put(db_engine, s.id, "honeywell", "pm25", clock.now - timedelta(hours=1), v)
    body = public_api.get(
        f"{BASE}/series", params={"sensor": "honeywell", "variable": "pm25"}
    ).json()
    assert {s["station_code"]: s["points"][0]["average"] for s in body["series"]} == {
        a.code: 10.0,
        b.code: 40.0,
    }
    only_b = public_api.get(
        f"{BASE}/series", params={"sensor": "honeywell", "variable": "pm25", "station": b.code}
    ).json()
    assert [s["station_code"] for s in only_b["series"]] == [b.code]


def test_two_sensors_measuring_the_same_variable_can_be_compared(
    public_api, station_service, admin, db_engine, clock
):
    s = make(station_service, admin, "Parque", sensors=("honeywell", "winsen"))
    put(db_engine, s.id, "honeywell", "pm25", clock.now - timedelta(hours=1), 10.0)
    put(db_engine, s.id, "winsen", "pm25", clock.now - timedelta(hours=1), 14.0)

    def avg(sensor):
        params = {"sensor": sensor, "variable": "pm25", "station": s.code}
        return public_api.get(f"{BASE}/series", params=params).json()["series"][0]["points"][0][
            "average"
        ]

    assert (avg("honeywell"), avg("winsen")) == (10.0, 14.0)  # no se mezclan


def test_invalid_range_is_rejected(public_api):
    response = public_api.get(
        f"{BASE}/series", params={"sensor": "honeywell", "variable": "pm25", "range": "5y"}
    )
    assert response.status_code == 422


def test_series_for_unknown_variable_is_empty_not_an_error(public_api, station_service, admin):
    make(station_service, admin, "Parque")
    body = public_api.get(
        f"{BASE}/series", params={"sensor": "honeywell", "variable": "nada"}
    ).json()
    assert body["series"][0]["points"] == []


# -- tabla de últimos registros -------------------------------------------------------------------------


def test_readings_are_newest_first_and_respect_the_limit(
    public_api, station_service, admin, db_engine, clock
):
    s = make(station_service, admin, "Parque")
    for i in range(15):
        put(db_engine, s.id, "honeywell", "pm25", clock.now - timedelta(minutes=i + 1), float(i))
    rows = public_api.get(f"{BASE}/readings", params={"limit": 10}).json()
    assert len(rows) == 10 and rows[0]["value"] == 0.0 and rows[-1]["value"] == 9.0
    assert rows[0]["time"] > rows[1]["time"]


@pytest.mark.parametrize("limit", [10, 20, 50, 100])
def test_allowed_limits_are_accepted(public_api, limit):
    assert public_api.get(f"{BASE}/readings", params={"limit": limit}).status_code == 200


@pytest.mark.parametrize("limit", [0, 5, 30, 1000])
def test_other_limits_are_rejected(public_api, limit):
    assert public_api.get(f"{BASE}/readings", params={"limit": limit}).status_code == 422


def test_readings_can_be_filtered_by_station_sensor_and_variable(
    public_api, station_service, admin, db_engine, clock
):
    a = make(station_service, admin, "A", sensors=("honeywell", "winsen"))
    b = make(station_service, admin, "B")
    when = clock.now - timedelta(minutes=1)
    put(db_engine, a.id, "honeywell", "pm25", when, 1.0)
    put(db_engine, a.id, "winsen", "pm25", when, 2.0)
    put(db_engine, b.id, "honeywell", "pm25", when, 3.0)

    def got(**p):
        return sorted(r["value"] for r in public_api.get(f"{BASE}/readings", params=p).json())

    assert got() == [1.0, 2.0, 3.0]
    assert got(station=a.code) == [1.0, 2.0]
    assert got(station=a.code, sensor="winsen") == [2.0]
    assert got(variable="pm25", sensor="honeywell") == [1.0, 3.0]


def test_null_values_are_not_listed(public_api, station_service, admin, db_engine, clock):
    s = make(station_service, admin, "Parque")
    put(db_engine, s.id, "honeywell", "pm25", clock.now - timedelta(minutes=1), None)
    assert public_api.get(f"{BASE}/readings").json() == []
