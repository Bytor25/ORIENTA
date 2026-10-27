def test_lists_four_stations(client):
    response = client.get("/api/v1/stations")
    assert response.status_code == 200
    assert len(response.json()) == 4


def test_allows_configured_frontend_origin(client):
    response = client.get(
        "/api/v1/stations",
        headers={"Origin": "http://192.168.56.1:3000"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == (
        "http://192.168.56.1:3000"
    )


def test_returns_station_history(client):
    response = client.get("/api/v1/stations/station-north/measurements?range=7d")
    assert response.status_code == 200
    assert len(response.json()) == 57
    assert response.json()[0]["station_id"] == "station-north"


def test_rejects_invalid_range(client):
    response = client.get("/api/v1/stations/station-north/measurements?range=year")
    assert response.status_code == 422


def test_returns_not_found(client):
    response = client.get("/api/v1/stations/unknown")
    assert response.status_code == 404


def test_dashboard_summary(client):
    payload = client.get("/api/v1/dashboard/summary").json()
    assert payload["total_stations"] == 4
    assert payload["active_stations"] == 2
    assert payload["warning_stations"] == 1
    assert payload["offline_stations"] == 1
    assert payload["average_temperature"] is not None
