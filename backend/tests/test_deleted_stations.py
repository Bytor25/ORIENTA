"""F2.7: estaciones eliminadas (V-18, HU-2.7.1)."""

import sqlalchemy as sa

from app.db import tables as t
from app.stations.models import NewStation
from conftest import ADMIN_PASSWORD

URL = "/api/v1/admin/stations/deleted"


def make(station_service, admin, name, address=None):
    return station_service.create(
        admin, NewStation(name, 6.1552, -75.3738, ["honeywell"], address=address)
    ).station


# -- servicio ---------------------------------------------------------------------------------------


def test_no_deleted_stations_gives_an_empty_list(station_service, admin):
    make(station_service, admin, "Activa")
    assert station_service.list_deleted() == []


def test_each_deleted_station_shows_name_id_address_date_administrator_and_reason(
    station_service, admin, clock
):
    s = make(station_service, admin, "Parque", address="Calle 50 # 50-10")
    clock.advance(hours=2)
    station_service.delete(admin, s.id, "Retirada por mantenimiento", ADMIN_PASSWORD)
    [item] = station_service.list_deleted()
    assert item.station.name == "Parque" and item.station.code == "est-001"
    assert item.station.address == "Calle 50 # 50-10"
    assert item.station.deleted_at == clock.now
    assert item.station.delete_reason == "Retirada por mantenimiento"
    assert item.station.deleted_by == admin.id and item.deleted_by_name == "Ana Pérez"


def test_the_list_is_newest_first_and_excludes_active_and_hidden_stations(
    station_service, admin, clock
):
    a = make(station_service, admin, "A")
    b = make(station_service, admin, "B")
    c = make(station_service, admin, "C")
    hidden = make(station_service, admin, "Oculta")
    station_service.disable(admin, hidden.id, hide=True)
    for station in (a, b):
        clock.advance(minutes=5)
        station_service.delete(admin, station.id, f"Motivo {station.name}", ADMIN_PASSWORD)
    assert [d.station.name for d in station_service.list_deleted()] == [
        "B",
        "A",
    ]  # la más reciente primero
    assert c.id not in {d.station.id for d in station_service.list_deleted()}
    assert hidden.id not in {d.station.id for d in station_service.list_deleted()}


def test_an_anonymized_administrator_has_no_name(station_service, admin, db_engine):
    s = make(station_service, admin, "Parque")
    station_service.delete(admin, s.id, "Retirada", ADMIN_PASSWORD)
    with db_engine.begin() as conn:
        conn.execute(
            sa.update(t.administrador)
            .where(t.administrador.c.id == admin.id)
            .values(estado="Deleted")
        )
    [item] = station_service.list_deleted()
    assert item.station.deleted_by == admin.id  # el identificador se conserva (RN-20)
    assert item.deleted_by_name is None  # la vista muestra "Usuario no disponible" (PA-40)


def test_deleted_stations_keep_their_data_and_are_still_listed_after_more_activity(
    station_service, admin
):
    s = make(station_service, admin, "Parque")
    station_service.delete(admin, s.id, "Retirada", ADMIN_PASSWORD)
    other = make(station_service, admin, "Nueva")
    assert [d.station.name for d in station_service.list_deleted()] == ["Parque"]
    assert other.state.value == "NoData"


# -- HTTP ----------------------------------------------------------------------------------------------


def test_http_empty_list(admin_api):
    response = admin_api.get(URL)
    assert response.status_code == 200 and response.json() == []


def test_http_lists_deleted_stations_with_traceability(admin_api):
    station = {
        "name": "Parque",
        "address": "Calle 50",
        "latitude": 6.1552,
        "longitude": -75.3738,
        "sensors": ["honeywell"],
    }
    sid = admin_api.post("/api/v1/admin/stations", json=station).json()["station"]["id"]
    admin_api.post("/api/v1/admin/stations", json={**station, "name": "Sigue activa"})
    admin_api.post(
        f"/api/v1/admin/stations/{sid}/delete",
        json={"reason": "Retirada", "password": ADMIN_PASSWORD},
    )
    items = admin_api.get(URL).json()
    assert len(items) == 1
    item = items[0]
    assert (item["id"], item["code"], item["name"], item["address"]) == (
        sid,
        "est-001",
        "Parque",
        "Calle 50",
    )
    assert item["reason"] == "Retirada" and item["deleted_at"]
    assert item["deleted_by"]["name"] == "Ana Pérez" and item["deleted_by"]["id"]


def test_the_fixed_route_is_not_confused_with_a_station_id(admin_api):
    """/stations/deleted y /stations/{id} conviven: el primero no es un identificador."""
    assert admin_api.get(URL).status_code == 200
    assert admin_api.get("/api/v1/admin/stations/999").status_code == 404
    assert admin_api.get("/api/v1/admin/stations/texto").status_code == 422


def test_a_visitor_cannot_open_the_deleted_stations_view(api):
    """HU-2.7.1, criterio 4."""
    assert api.get(URL).status_code == 401


def test_a_deleted_station_is_no_longer_in_the_normal_admin_list_but_is_in_this_one(admin_api):
    station = {
        "name": "Parque",
        "latitude": 6.1552,
        "longitude": -75.3738,
        "sensors": ["honeywell"],
    }
    sid = admin_api.post("/api/v1/admin/stations", json=station).json()["station"]["id"]
    admin_api.post(
        f"/api/v1/admin/stations/{sid}/delete",
        json={"reason": "Retirada", "password": ADMIN_PASSWORD},
    )
    assert admin_api.get("/api/v1/admin/stations").json() == []
    assert [i["id"] for i in admin_api.get(URL).json()] == [sid]
