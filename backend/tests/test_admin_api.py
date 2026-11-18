"""HTTP: administración de estaciones y restricción a administradores (HU-2.3.6)."""

import pytest

from app.main import app
from conftest import ADMIN_PASSWORD

LAT, LON = 6.1552, -75.3738
BASE = "/api/v1/admin"


def body(**overrides):
    data = {
        "name": "Estación Parque",
        "latitude": LAT,
        "longitude": LON,
        "sensors": ["winsen", "honeywell", "am2305b"],
        "description": "Parque",
        "address": "Calle 50",
    }
    data.update(overrides)
    return data


# -- HU-2.3.6: solo administradores con sesión --------------------------------------------------


def _admin_routes():
    routes = []
    for route in app.routes:
        path = getattr(route, "path", "")
        if path.startswith(BASE):
            for method in sorted(route.methods - {"HEAD", "OPTIONS"}):
                routes.append((method, path.replace("{station_id}", "1")))
    return routes


def test_there_are_admin_routes_to_check():
    methods_paths = _admin_routes()
    assert ("POST", f"{BASE}/stations") in methods_paths
    assert ("POST", f"{BASE}/stations/1/delete") in methods_paths
    assert len(methods_paths) >= 10


@pytest.mark.parametrize("method,path", _admin_routes())
def test_a_visitor_cannot_call_any_admin_action(api, method, path):
    """El servidor rechaza al visitante en cada endpoint de administración (RQ-01)."""
    response = api.request(method, path, json={} if method != "GET" else None)
    assert response.status_code == 401, (method, path, response.text)


@pytest.mark.parametrize("method,path", _admin_routes())
def test_a_forged_cookie_is_rejected(api, method, path):
    api.cookies.set("idi_session", "inventada")
    api.headers["X-Requested-With"] = "x"
    assert api.request(method, path, json={} if method != "GET" else None).status_code == 401


def test_a_session_without_the_csrf_header_cannot_change_data(admin_api):
    del admin_api.headers["X-Requested-With"]
    response = admin_api.post(f"{BASE}/stations", json=body())
    assert response.status_code == 403
    assert admin_api.get(f"{BASE}/stations").status_code == 200  # consultar no lo exige


def test_after_logout_the_admin_actions_are_rejected(admin_api):
    assert admin_api.get(f"{BASE}/stations").status_code == 200
    admin_api.post("/api/v1/auth/logout")
    assert admin_api.get(f"{BASE}/stations").status_code == 401
    assert admin_api.post(f"{BASE}/stations", json=body()).status_code == 401


def test_the_public_station_endpoints_remain_open(client):
    assert client.get("/api/v1/stations").status_code == 200


# -- flujo completo (escenarios de la Feature) -----------------------------------------------------


def test_create_returns_201_with_credentials_shown_once(admin_api):
    response = admin_api.post(f"{BASE}/stations", json=body())
    assert response.status_code == 201
    data = response.json()
    assert data["station"]["state"] == "NoData"
    assert data["station"]["code"] == "est-001"
    assert data["station"]["action_label"] == "Deshabilitar"
    assert data["station"]["sensors"] == ["am2305b", "honeywell", "winsen"]
    assert data["credentials"]["topic"] == "idi-fr-05/v1/stations/est-001/readings"
    assert data["credentials"]["password"]
    # Consultar de nuevo la estación no devuelve credenciales.
    again = admin_api.get(f"{BASE}/stations/{data['station']['id']}").json()
    assert "credentials" not in again and "password" not in str(again)


def test_a_missing_required_field_returns_a_per_field_error_and_creates_nothing(admin_api):
    response = admin_api.post(f"{BASE}/stations", json={"name": "", "sensors": []})
    assert response.status_code == 400
    fields = response.json()["errors"]["fields"]
    assert {"name", "location", "sensors"} <= set(fields)
    assert admin_api.get(f"{BASE}/stations").json() == []


def test_full_station_lifecycle_through_the_api(admin_api):
    created = admin_api.post(f"{BASE}/stations", json=body()).json()["station"]
    sid = created["id"]

    edited = admin_api.patch(
        f"{BASE}/stations/{sid}", json={"version": created["version"], "name": "Parque Central"}
    )
    assert edited.status_code == 200 and edited.json()["name"] == "Parque Central"

    stale = admin_api.patch(
        f"{BASE}/stations/{sid}", json={"version": created["version"], "name": "Tarde"}
    )
    assert stale.status_code == 409  # edición simultánea

    disabled = admin_api.post(f"{BASE}/stations/{sid}/disable", json={"hide": True}).json()
    assert disabled["state"] == "Hidden" and disabled["action_label"] == "Mostrar"
    listed = admin_api.get(f"{BASE}/stations").json()
    assert [s["state"] for s in listed] == ["Hidden"]  # el administrador la ve en su listado

    assert admin_api.post(f"{BASE}/stations/{sid}/enable").status_code == 409  # primero mostrarla
    shown = admin_api.post(f"{BASE}/stations/{sid}/show").json()
    assert shown["state"] == "Inactive" and shown["action_label"] == "Habilitar"
    enabled = admin_api.post(f"{BASE}/stations/{sid}/enable").json()
    assert enabled["state"] == "NoData"

    bad = admin_api.post(
        f"{BASE}/stations/{sid}/delete", json={"reason": "Retirada", "password": "mal"}
    )
    assert bad.status_code == 400
    assert admin_api.get(f"{BASE}/stations/{sid}").json()["state"] == "NoData"
    deleted = admin_api.post(
        f"{BASE}/stations/{sid}/delete", json={"reason": "Retirada", "password": ADMIN_PASSWORD}
    )
    assert deleted.status_code == 200 and deleted.json()["state"] == "Deleted"
    assert admin_api.get(f"{BASE}/stations").json() == []
    assert admin_api.get(f"{BASE}/stations/{sid}").status_code == 404


def test_disable_without_a_body_does_not_hide(admin_api):
    sid = admin_api.post(f"{BASE}/stations", json=body()).json()["station"]["id"]
    assert admin_api.post(f"{BASE}/stations/{sid}/disable").json()["state"] == "Inactive"


def test_an_unknown_station_is_404(admin_api):
    assert admin_api.get(f"{BASE}/stations/999").status_code == 404
    assert admin_api.post(f"{BASE}/stations/999/disable").status_code == 404


def test_the_edit_endpoint_requires_the_version(admin_api):
    sid = admin_api.post(f"{BASE}/stations", json=body()).json()["station"]["id"]
    assert admin_api.patch(f"{BASE}/stations/{sid}", json={"name": "x"}).status_code == 422


def test_alerts_with_the_administrator_are_recorded_for_each_action(admin_api, db_engine, admin):
    import sqlalchemy as sa

    from app.db import tables as t

    sid = admin_api.post(f"{BASE}/stations", json=body()).json()["station"]["id"]
    admin_api.post(f"{BASE}/stations/{sid}/disable")
    with db_engine.connect() as conn:
        rows = conn.execute(sa.select(t.alerta.c.tipo, t.alerta.c.administrador_id)).all()
    assert len(rows) == 2 and all(r.administrador_id == admin.id for r in rows)


# -- geocodificación (HU-2.3.2) -----------------------------------------------------------------------


def test_address_to_coordinates(admin_api, geocoder):
    response = admin_api.get(f"{BASE}/geocode", params={"q": "Calle 50 Rionegro"})
    assert response.status_code == 200
    assert response.json() == [
        {"latitude": 6.1552, "longitude": -75.3738, "address": "Rionegro, Antioquia, Colombia"}
    ]
    assert geocoder.searches == ["Calle 50 Rionegro"]


def test_coordinates_to_address_and_no_result(admin_api):
    found = admin_api.get(f"{BASE}/geocode/reverse", params={"lat": 6.15, "lon": -75.37})
    assert found.json()["address"] == "Calle 1, Rionegro"
    nothing = admin_api.get(f"{BASE}/geocode/reverse", params={"lat": 0.0, "lon": -30.0})
    assert nothing.status_code == 200 and nothing.json() is None


def test_geocoding_validates_its_inputs(admin_api):
    assert admin_api.get(f"{BASE}/geocode", params={"q": "ab"}).status_code == 422
    assert admin_api.get(f"{BASE}/geocode/reverse", params={"lat": 95, "lon": 0}).status_code == 422


def test_geocoding_is_for_administrators_only(api):
    assert api.get(f"{BASE}/geocode", params={"q": "Rionegro"}).status_code == 401
