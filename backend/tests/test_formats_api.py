"""HTTP de los formatos del mensaje (V-27)."""

BASE = "/api/v1/admin"
STATION = {
    "name": "Casera",
    "latitude": 6.1552,
    "longitude": -75.3738,
    "sensors": ["honeywell"],
    "code": "casera-a",
}
DEFINITION = {
    "station": {"path": "id"},
    "timestamp": {"path": "fecha", "format": "%d/%m/%Y %H:%M:%S"},
    "values": [{"sensor": "honeywell", "variable": "pm25", "path": "datos.pm25"}],
}


def test_the_template_is_available(admin_api):
    template = admin_api.get(f"{BASE}/formats/template").json()
    assert template["timestamp"]["path"] == "ts" and len(template["values"]) == 16


def test_save_list_version_and_restore_a_format(admin_api):
    created = admin_api.post(
        f"{BASE}/formats", json={"name": "Casera", "description": "x", "definition": DEFINITION}
    )
    assert created.status_code == 201 and created.json()["version"] == 1
    fid = created.json()["id"]

    v2 = dict(
        DEFINITION, values=[{"sensor": "honeywell", "variable": "pm25", "path": "lecturas.pm25"}]
    )
    bumped = admin_api.post(f"{BASE}/formats/{fid}/versions", json={"definition": v2})
    assert bumped.status_code == 201 and bumped.json()["version"] == 2

    history = admin_api.get(f"{BASE}/formats/{fid}/versions").json()
    assert [(v["number"], v["active"]) for v in history] == [(2, True), (1, False)]
    assert history[0]["created_by"] and history[0]["valid_from"]

    restored = admin_api.post(f"{BASE}/formats/{fid}/versions/1/restore")
    assert restored.status_code == 201 and restored.json()["version"] == 3
    assert restored.json()["definition"]["values"][0]["path"] == "datos.pm25"
    assert [f["name"] for f in admin_api.get(f"{BASE}/formats").json()] == ["Casera"]


def test_an_invalid_format_returns_400_with_the_failing_fields(admin_api):
    response = admin_api.post(
        f"{BASE}/formats",
        json={"name": "Malo", "definition": {"timestamp": {"path": "a b"}, "values": []}},
    )
    assert response.status_code == 400
    assert {"timestamp.path", "values"} <= set(response.json()["errors"]["fields"])
    assert admin_api.get(f"{BASE}/formats").json() == []


def test_assign_a_format_to_a_station_and_use_it(admin_api):
    fid = admin_api.post(
        f"{BASE}/formats", json={"name": "Casera", "definition": DEFINITION}
    ).json()["id"]
    sid = admin_api.post(f"{BASE}/stations", json=STATION).json()["station"]["id"]
    assert (
        admin_api.put(f"{BASE}/stations/{sid}/format", json={"format_id": fid}).status_code == 204
    )
    assert admin_api.get(f"{BASE}/formats/{fid}").json()["stations"] == ["casera-a"]
    assert (
        admin_api.put(f"{BASE}/stations/{sid}/format", json={"format_id": None}).status_code == 204
    )
    assert admin_api.get(f"{BASE}/formats/{fid}").json()["stations"] == []
    assert (
        admin_api.put(f"{BASE}/stations/{sid}/format", json={"format_id": 999}).status_code == 404
    )


def test_test_endpoint_interprets_a_sample_without_saving(admin_api):
    sample = '{"id": "casera-a", "fecha": "18/11/2026 14:30:00", "datos": {"pm25": 8.5}}'
    response = admin_api.post(
        f"{BASE}/formats/test",
        json={"definition": DEFINITION, "sample": sample, "station_code": None},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["valid_definition"] and body["recognized"] == [
        {"sensor": "honeywell", "variable": "pm25", "value": 8.5}
    ]
    assert body["timestamp"]["instant"].startswith("2026-11-18T14:30:00")
    assert admin_api.get(f"{BASE}/formats").json() == []  # no guardó nada


def test_test_endpoint_with_a_broken_sample_or_format(admin_api):
    bad_sample = admin_api.post(
        f"{BASE}/formats/test", json={"definition": DEFINITION, "sample": "{"}
    ).json()
    assert "no es JSON válido" in bad_sample["sample_error"]
    bad_format = admin_api.post(
        f"{BASE}/formats/test", json={"definition": {"values": []}, "sample": {}}
    ).json()
    assert bad_format["valid_definition"] is False and bad_format["definition_errors"]
    assert admin_api.post(f"{BASE}/formats/test", json={"sample": {}}).status_code == 400


def test_unknown_format_is_404(admin_api):
    assert admin_api.get(f"{BASE}/formats/999").status_code == 404
    assert admin_api.get(f"{BASE}/formats/999/versions").status_code == 404


def test_formats_are_for_administrators_only(api):
    assert api.get(f"{BASE}/formats").status_code == 401
    assert api.post(f"{BASE}/formats/test", json={"sample": {}}).status_code == 401
    assert api.put(f"{BASE}/stations/1/format", json={"format_id": None}).status_code == 401
