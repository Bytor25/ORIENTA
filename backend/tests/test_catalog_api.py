"""HTTP del catálogo (V-25) y de los sensores de la estación (V-26)."""

BASE = "/api/v1/admin"
STATION = {
    "name": "Parque",
    "latitude": 6.1552,
    "longitude": -75.3738,
    "sensors": ["winsen", "honeywell"],
}


def test_the_catalog_lists_the_three_initial_sensors(admin_api):
    sensors = admin_api.get(f"{BASE}/sensors").json()
    assert [s["key"] for s in sensors] == ["winsen", "honeywell", "am2305b"]
    am = sensors[2]
    assert [v["key"] for v in am["variables"]] == ["temperature", "humidity"]
    assert am["variables"][0]["unit"] == "°C" and am["station_count"] == 0


def test_register_edit_and_delete_a_sensor(admin_api):
    created = admin_api.post(
        f"{BASE}/sensors",
        json={
            "short_name": "SDS011",
            "model": "Nova SDS011",
            "variables": [{"key": "pm25", "unit": "µg/m³", "minimum": 0, "maximum": 999}],
        },
    )
    assert created.status_code == 201 and created.json()["key"] == "sds011"
    dup = admin_api.post(
        f"{BASE}/sensors",
        json={
            "short_name": "sds011",
            "model": "x",
            "variables": [{"key": "pm25", "unit": "µg/m³"}],
        },
    )
    assert dup.status_code == 400 and "short_name" in dup.json()["errors"]["fields"]
    edited = admin_api.patch(f"{BASE}/sensors/sds011", json={"manufacturer": "Nova Fitness"})
    assert edited.json()["manufacturer"] == "Nova Fitness"
    assert admin_api.delete(f"{BASE}/sensors/sds011").status_code == 204
    assert admin_api.get(f"{BASE}/sensors/sds011").status_code == 404


def test_an_assigned_sensor_cannot_be_deleted(admin_api):
    admin_api.post(f"{BASE}/stations", json=STATION)
    response = admin_api.delete(f"{BASE}/sensors/winsen")
    assert response.status_code == 409
    assert response.json()["errors"]["station_count"] == 1


def test_assign_and_retire_sensors_of_a_station(admin_api):
    sid = admin_api.post(f"{BASE}/stations", json=STATION).json()["station"]["id"]
    assert [s["key"] for s in admin_api.get(f"{BASE}/stations/{sid}/sensors").json()] == [
        "winsen",
        "honeywell",
    ]
    added = admin_api.post(f"{BASE}/stations/{sid}/sensors", json={"sensors": ["am2305b"]})
    assert {s["key"] for s in added.json()} == {"winsen", "honeywell", "am2305b"}
    retired = admin_api.delete(f"{BASE}/stations/{sid}/sensors/honeywell")
    assert {s["key"] for s in retired.json()} == {"winsen", "am2305b"}
    assert admin_api.get(f"{BASE}/stations/{sid}").json()["sensors"] == ["am2305b", "winsen"]


def test_variables_are_public_for_the_filters(api):
    response = api.get("/api/v1/catalog/variables")  # sin sesión
    assert response.status_code == 200
    keys = [v["key"] for v in response.json()]
    assert "pm25" in keys and len(keys) == 11
    assert {"key", "name", "symbol", "unit"} == set(response.json()[0])


def test_the_catalog_is_for_administrators_only(api):
    assert api.get(f"{BASE}/sensors").status_code == 401
    assert api.post(f"{BASE}/sensors", json={}).status_code == 401
