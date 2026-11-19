"""HU-3.2.1: el administrador ve en el listado las estaciones ocultas; el público nunca."""

from app.stations.models import NewStation

URL = "/api/v1/admin/hidden-stations"


def make(station_service, admin, name):
    return station_service.create(
        admin, NewStation(name, 6.1552, -75.3738, ["honeywell"], address="Calle 1")
    ).station


def test_it_needs_an_administrator_session(api):
    assert api.get(URL).status_code == 401


def test_it_lists_only_hidden_stations_with_their_id(admin_api, station_service, admin):
    make(station_service, admin, "Visible")
    hidden = make(station_service, admin, "Oculta")
    disabled = make(station_service, admin, "Deshabilitada")
    station_service.disable(admin, hidden.id, hide=True)
    station_service.disable(admin, disabled.id, hide=False)
    [item] = admin_api.get(URL).json()
    assert item["id"] == hidden.id and item["code"] == hidden.code
    assert item["name"] == "Oculta" and item["sensors"][0]["key"] == "honeywell"


def test_hidden_stations_stay_out_of_the_public_listing(admin_api, station_service, admin):
    hidden = make(station_service, admin, "Oculta")
    station_service.disable(admin, hidden.id, hide=True)
    assert admin_api.get(URL).json()
    assert admin_api.get("/api/v1/public/stations").json() == []
