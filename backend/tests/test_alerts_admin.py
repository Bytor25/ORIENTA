"""HU-2.6.3, 2.6.4 y 2.6.5: alertas del administrador (lista, filtros, vista individual, detalle)."""

import json
from datetime import timedelta

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient

from app.alerts.repository import AlertFilters, SqlAlertRepository
from app.alerts.service import AlertService
from app.auth.service import AdminPrincipal
from app.core.exceptions import InvalidValidationError, ResourceNotFoundError
from app.db import tables as t
from app.db.store import SqlStore
from app.ingestion.models import AlertKind
from app.ingestion.mqtt_client import IncomingMessage
from app.ingestion.pipeline import IngestionPipeline
from app.ingestion.topics import readings_topic
from app.main import app
from app.stations.models import NewStation
from conftest import ADMIN_PASSWORD

BASE = "/api/v1/admin/alerts"


@pytest.fixture
def alert_service(db_engine, clock) -> AlertService:
    return AlertService(SqlAlertRepository(db_engine), now_fn=clock)


@pytest.fixture
def second_admin(auth_service) -> AdminPrincipal:
    record = auth_service.create_admin("Luis Gómez", "luis@ejemplo.org", "Otra-Clave-9")
    return AdminPrincipal(record.id, record.name, record.email)


def set_threshold(db_engine, variable, warning, critical, clock):
    with db_engine.begin() as conn:
        variable_id = conn.execute(
            sa.select(t.variable.c.id).where(t.variable.c.clave == variable)
        ).scalar_one()
        conn.execute(
            sa.insert(t.umbral).values(
                variable_id=variable_id,
                estacion_id=None,
                advertencia=warning,
                critico=critical,
                actualizado_en=clock.now,
            )
        )


def send(db_engine, station, pm25, clock):
    body = {
        "v": 1,
        "station": station.code,
        "ts": clock.now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sensors": {"honeywell": {"pm10": 20, "pm25": pm25, "pm1": 5}},
    }
    store = SqlStore(db_engine, now_fn=clock)
    IngestionPipeline(store, store, store).handle(
        IncomingMessage(
            readings_topic(station.code), station.code, json.dumps(body).encode(), clock.now
        )
    )
    clock.advance(seconds=30)


@pytest.fixture
def scenario(station_service, admin, db_engine, clock):
    """Dos estaciones; una con una alerta Warning y otra con una Critical, más las informativas de creación."""
    a = station_service.create(admin, NewStation("A", 6.1552, -75.3738, ["honeywell"])).station
    clock.advance(minutes=1)
    b = station_service.create(admin, NewStation("B", 6.16, -75.38, ["honeywell"])).station
    set_threshold(db_engine, "pm25", 35, 75, clock)
    clock.advance(minutes=1)
    send(db_engine, a, 50, clock)  # Warning en A
    clock.advance(minutes=1)
    send(db_engine, b, 90, clock)  # Critical en B
    return a, b


# -- lista (HU-2.6.4) ---------------------------------------------------------------------------


def test_the_list_is_newest_first_with_all_the_card_fields(alert_service, admin, scenario):
    a, b = scenario
    page = alert_service.list_alerts(admin, AlertFilters(), limit=50)
    assert page.total == 4
    assert [(x.type, x.state) for x in page.items] == [
        (AlertKind.THRESHOLD_CRITICAL.value, "Critical"),
        (AlertKind.THRESHOLD_WARNING.value, "Warning"),
        (AlertKind.STATION_CREATED.value, "Informative"),
        (AlertKind.STATION_CREATED.value, "Informative"),
    ]
    assert [x.opened_at for x in page.items] == sorted(
        (x.opened_at for x in page.items), reverse=True
    )
    critical, warning, created_b, _ = page.items
    assert (critical.station_code, critical.sensor, critical.variable) == (
        b.code,
        "honeywell",
        "pm25",
    )
    assert critical.administrator_id is None and critical.closed_at is None
    assert warning.station_name == "A"
    assert created_b.administrator_id == admin.id and created_b.administrator_name == "Ana Pérez"
    assert not created_b.station_deleted and created_b.closed_at is not None


def test_filter_by_station_state_and_dates(alert_service, admin, scenario, clock):
    a, b = scenario
    only_a = alert_service.list_alerts(admin, AlertFilters(station_id=a.id)).items
    assert {x.station_id for x in only_a} == {a.id} and len(only_a) == 2
    thresholds = alert_service.list_alerts(
        admin, AlertFilters(states=("Warning", "Critical"))
    ).items
    assert [x.state for x in thresholds] == ["Critical", "Warning"]
    informative = alert_service.list_alerts(admin, AlertFilters(states=("Informative",))).items
    assert len(informative) == 2
    recent = alert_service.list_alerts(
        admin, AlertFilters(date_from=clock.now - timedelta(minutes=2))
    ).items
    assert {x.state for x in recent} == {"Warning", "Critical"}
    old = alert_service.list_alerts(
        admin, AlertFilters(date_to=clock.now - timedelta(minutes=2, seconds=30))
    ).items
    assert {x.state for x in old} == {"Informative"}


def test_invalid_filters_are_rejected(alert_service, admin, clock):
    with pytest.raises(InvalidValidationError):
        alert_service.list_alerts(admin, AlertFilters(states=("Otra",)))
    with pytest.raises(InvalidValidationError):
        alert_service.list_alerts(
            admin, AlertFilters(date_from=clock.now, date_to=clock.now - timedelta(days=1))
        )


def test_pagination(alert_service, admin, scenario):
    first = alert_service.list_alerts(admin, AlertFilters(), limit=3, offset=0)
    second = alert_service.list_alerts(admin, AlertFilters(), limit=3, offset=3)
    assert first.total == second.total == 4 and len(first.items) == 3 and len(second.items) == 1
    assert {x.id for x in first.items}.isdisjoint({x.id for x in second.items})


def test_an_empty_system_has_no_alerts(alert_service, admin):
    page = alert_service.list_alerts(admin, AlertFilters())
    assert page.items == [] and page.total == 0 and alert_service.unseen_count(admin) == 0


# -- vista individual y contador (RN-09) -----------------------------------------------------------


def test_every_alert_starts_unseen_and_the_counter_counts_them(
    alert_service, admin, second_admin, scenario
):
    assert alert_service.unseen_count(admin) == 4
    assert alert_service.unseen_count(second_admin) == 4
    assert all(not x.seen for x in alert_service.list_alerts(admin, AlertFilters()).items)


def test_the_seen_mark_is_individual(alert_service, admin, second_admin, scenario):
    target = alert_service.list_alerts(admin, AlertFilters(states=("Critical",))).items[0]
    alert_service.set_seen(admin, target.id, True)
    assert alert_service.unseen_count(admin) == 3
    assert alert_service.unseen_count(second_admin) == 4  # para el otro sigue sin ver
    mine = {x.id: x.seen for x in alert_service.list_alerts(admin, AlertFilters()).items}
    theirs = {x.id: x.seen for x in alert_service.list_alerts(second_admin, AlertFilters()).items}
    assert mine[target.id] is True and theirs[target.id] is False


def test_the_mark_can_be_removed_and_is_idempotent(alert_service, admin, scenario):
    target = alert_service.list_alerts(admin, AlertFilters()).items[0]
    alert_service.set_seen(admin, target.id, True)
    alert_service.set_seen(admin, target.id, True)  # repetir no falla ni cuenta doble
    assert alert_service.unseen_count(admin) == 3
    alert_service.set_seen(admin, target.id, False)
    assert alert_service.unseen_count(admin) == 4


def test_filter_by_seen_and_unseen(alert_service, admin, scenario):
    items = alert_service.list_alerts(admin, AlertFilters()).items
    alert_service.set_seen(admin, items[0].id, True)
    alert_service.set_seen(admin, items[1].id, True)
    assert {x.id for x in alert_service.list_alerts(admin, AlertFilters(seen=True)).items} == {
        items[0].id,
        items[1].id,
    }
    assert len(alert_service.list_alerts(admin, AlertFilters(seen=False)).items) == 2


def test_new_alerts_raise_the_counter(alert_service, admin, scenario, db_engine, clock):
    a, _ = scenario
    for item in alert_service.list_alerts(admin, AlertFilters()).items:
        alert_service.set_seen(admin, item.id, True)
    assert alert_service.unseen_count(admin) == 0
    send(db_engine, a, 10, clock)  # vuelve a lo normal: se cierra, no se crea otra
    send(db_engine, a, 90, clock)  # nuevo episodio crítico
    assert alert_service.unseen_count(admin) == 1


def test_marking_an_unknown_alert_is_404(alert_service, admin):
    with pytest.raises(ResourceNotFoundError):
        alert_service.set_seen(admin, 999, True)


# -- detalle (HU-2.6.5) -----------------------------------------------------------------------------


def test_opening_the_detail_marks_it_seen_only_for_me(alert_service, admin, second_admin, scenario):
    target = alert_service.list_alerts(admin, AlertFilters(states=("Warning",))).items[0]
    detail = alert_service.detail(admin, target.id)
    assert detail.alert.seen is True
    assert alert_service.unseen_count(admin) == 3 and alert_service.unseen_count(second_admin) == 4


def test_warning_and_critical_show_the_evidence_table(alert_service, admin, scenario):
    warning = alert_service.detail(
        admin, alert_service.list_alerts(admin, AlertFilters(states=("Warning",))).items[0].id
    )
    assert [r["value"] for r in warning.evidence_table] == [50.0]
    assert warning.extra["level"] == "Warning" and warning.extra["threshold"] == 35.0
    critical = alert_service.detail(
        admin, alert_service.list_alerts(admin, AlertFilters(states=("Critical",))).items[0].id
    )
    assert [r["value"] for r in critical.evidence_table] == [90.0]
    assert all({"time", "value"} <= set(r) for r in critical.evidence_table)


def test_an_informative_alert_has_an_explanation_and_no_table(alert_service, admin, scenario):
    item = alert_service.list_alerts(admin, AlertFilters(states=("Informative",))).items[0]
    detail = alert_service.detail(admin, item.id)
    assert detail.evidence_table is None
    assert "Se creó la estación" in detail.alert.description


def test_an_informative_alert_can_carry_extra_information(
    alert_service, admin, station_service, db_engine, clock
):
    station = station_service.create(
        admin, NewStation("A", 6.1552, -75.3738, ["honeywell"])
    ).station
    store = SqlStore(db_engine, now_fn=clock)
    IngestionPipeline(store, store, store).handle(
        IncomingMessage(
            readings_topic(station.code),
            station.code,
            b'{"v": 1, "station": "est-001", ',
            clock.now,
        )
    )
    item = alert_service.list_alerts(admin, AlertFilters(states=("Informative",))).items[0]
    assert item.type == AlertKind.INVALID_MESSAGE.value
    detail = alert_service.detail(admin, item.id)
    assert detail.evidence_table is None and '{"v": 1' in detail.extra["fragment"]


def test_a_deleted_station_is_flagged_so_the_link_goes_to_the_deleted_list(
    alert_service, admin, scenario, station_service
):
    a, _ = scenario
    station_service.delete(admin, a.id, "Retirada", ADMIN_PASSWORD)
    alert = alert_service.list_alerts(admin, AlertFilters(station_id=a.id)).items[0]
    assert (
        alert.station_deleted is True and alert.station_code == a.code
    )  # V-17: el enlace lleva a V-18


def test_an_anonymized_administrator_has_no_name(alert_service, admin, scenario, db_engine):
    with db_engine.begin() as conn:
        conn.execute(
            sa.update(t.administrador)
            .where(t.administrador.c.id == admin.id)
            .values(estado="Deleted")
        )
    created = [
        x for x in alert_service.list_alerts(admin, AlertFilters(states=("Informative",))).items
    ]
    assert all(
        x.administrator_id == admin.id and x.administrator_name is None for x in created
    )  # PA-40


def test_an_unknown_alert_detail_is_404(alert_service, admin):
    with pytest.raises(ResourceNotFoundError):
        alert_service.detail(admin, 999)


# -- HTTP ------------------------------------------------------------------------------------------------------


def test_http_list_filter_counter_and_detail(admin_api, scenario):
    assert admin_api.get(f"{BASE}/unseen-count").json() == {"count": 4}
    listing = admin_api.get(BASE).json()
    assert listing["total"] == 4 and listing["items"][0]["state"] == "Critical"
    first = listing["items"][0]
    assert (
        first["station"]["code"] == "est-002"
        and first["sensor"] == "honeywell"
        and first["seen"] is False
    )

    both = admin_api.get(BASE, params=[("state", "Warning"), ("state", "Critical")]).json()
    assert [i["state"] for i in both["items"]] == ["Critical", "Warning"]
    assert admin_api.get(BASE, params={"state": "Otra"}).status_code == 400
    assert admin_api.get(BASE, params={"limit": 0}).status_code == 422

    detail = admin_api.get(f"{BASE}/{first['id']}").json()
    assert detail["seen"] is True and detail["evidence_table"][0]["value"] == 90.0
    assert admin_api.get(f"{BASE}/unseen-count").json() == {
        "count": 3
    }  # abrir el detalle la marcó como vista
    assert admin_api.get(f"{BASE}/999").status_code == 404


def test_http_mark_seen_and_unseen(admin_api, scenario):
    alert_id = admin_api.get(BASE).json()["items"][1]["id"]
    assert admin_api.put(f"{BASE}/{alert_id}/seen", json={"seen": True}).json() == {"seen": True}
    assert admin_api.get(f"{BASE}/unseen-count").json()["count"] == 3
    assert admin_api.put(f"{BASE}/{alert_id}/seen", json={"seen": False}).json() == {"seen": False}
    assert admin_api.get(f"{BASE}/unseen-count").json()["count"] == 4
    assert admin_api.put(f"{BASE}/999/seen", json={"seen": True}).status_code == 404


def test_http_the_mark_is_per_administrator(admin_api, second_admin, scenario):
    alert_id = admin_api.get(BASE).json()["items"][0]["id"]
    admin_api.put(f"{BASE}/{alert_id}/seen", json={"seen": True})
    other = TestClient(app)  # segunda sesión: otro administrador
    assert (
        other.post(
            "/api/v1/auth/login", json={"email": "luis@ejemplo.org", "password": "Otra-Clave-9"}
        ).status_code
        == 200
    )
    other.headers["X-Requested-With"] = "pruebas"
    assert other.get(f"{BASE}/unseen-count").json()["count"] == 4
    assert admin_api.get(f"{BASE}/unseen-count").json()["count"] == 3


def test_alerts_are_for_administrators_only(api):
    assert api.get(BASE).status_code == 401
    assert api.get(f"{BASE}/unseen-count").status_code == 401
    assert api.get(f"{BASE}/1").status_code == 401
    assert api.put(f"{BASE}/1/seen", json={"seen": True}).status_code == 401


def test_the_full_http_flow_from_message_to_the_alert_list(admin_api, db_engine, clock):
    """Escenarios 2 y 3 de la Feature: la lectura supera el umbral, el contador sube y se ve la evidencia."""
    sid = admin_api.post(
        "/api/v1/admin/stations",
        json={
            "name": "Parque",
            "latitude": 6.1552,
            "longitude": -75.3738,
            "sensors": ["honeywell"],
        },
    ).json()["station"]
    assert (
        admin_api.put(
            "/api/v1/admin/thresholds/pm25", json={"warning": 35, "critical": 75}
        ).status_code
        == 200
    )
    before = admin_api.get(f"{BASE}/unseen-count").json()["count"]
    send(db_engine, type("S", (), {"code": "est-001"}), 80, clock)
    assert admin_api.get(f"{BASE}/unseen-count").json()["count"] == before + 1
    critical = admin_api.get(BASE, params={"state": "Critical"}).json()["items"][0]
    detail = admin_api.get(f"{BASE}/{critical['id']}").json()
    assert detail["evidence_table"][0]["value"] == 80.0 and detail["station"]["code"] == "est-001"
    assert sid
