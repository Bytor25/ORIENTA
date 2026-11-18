"""V-15: umbrales y parámetros (servicio y HTTP) y monitores que dependen de ellos."""

from datetime import UTC, datetime, timedelta

import pytest

from app.core.exceptions import InvalidValidationError, ResourceNotFoundError
from app.ingestion.memory import MemoryStore
from app.ingestion.models import AlertKind, StationState
from app.ingestion.monitor import BrokerLinkMonitor, ConnectionMonitor
from app.stations.models import NewStation
from app.stations.repository import SqlStationRepository
from app.system_config.repository import SqlConfigRepository
from app.system_config.service import SETTINGS, ConfigService

BASE = "/api/v1/admin"
T0 = datetime(2026, 11, 18, 14, 0, 0, tzinfo=UTC)


@pytest.fixture
def config(db_engine, clock) -> ConfigService:
    return ConfigService(
        SqlConfigRepository(db_engine), SqlStationRepository(db_engine), now_fn=clock
    )


def make_station(station_service, admin, name="Parque"):
    return station_service.create(admin, NewStation(name, 6.1552, -75.3738, ["honeywell"])).station


# -- umbrales ----------------------------------------------------------------------------------


def test_every_variable_of_the_catalog_has_a_row_without_thresholds_by_default(config):
    rows = config.list_thresholds()
    assert len(rows) == 11
    assert all(r.warning is None and r.critical is None and r.overrides == () for r in rows)
    assert {r.variable for r in rows} >= {"pm25", "temperature", "co2"}
    assert next(r for r in rows if r.variable == "pm25").unit == "µg/m³"


def test_set_and_update_a_global_threshold(config, admin):
    saved = config.set_threshold(admin, "pm25", 35, 75)
    assert (saved.warning, saved.critical) == (35, 75)
    updated = config.set_threshold(admin, "pm25", 40, 80)
    assert (updated.warning, updated.critical) == (40, 80)
    assert (
        sum(1 for r in config.list_thresholds() if r.warning is not None) == 1
    )  # actualiza, no duplica


@pytest.mark.parametrize(
    "warning,critical",
    [
        (75, 35),
        (50, 50),
        (None, 75),
        (35, None),
        (None, None),
        (float("nan"), 10),
        (1, float("inf")),
    ],
)
def test_the_warning_threshold_must_be_lower_than_the_critical(config, admin, warning, critical):
    """RF-144."""
    with pytest.raises(InvalidValidationError) as error:
        config.set_threshold(admin, "pm25", warning, critical)
    assert error.value.details["fields"]
    assert next(r for r in config.list_thresholds() if r.variable == "pm25").warning is None


def test_the_order_error_is_reported_on_the_warning_field(config, admin):
    with pytest.raises(InvalidValidationError) as error:
        config.set_threshold(admin, "pm25", 80, 40)
    assert "menor que el crítico" in error.value.details["fields"]["warning"]


def test_negative_thresholds_are_allowed_for_variables_such_as_temperature(config, admin):
    assert config.set_threshold(admin, "temperature", -5, 40).warning == -5


def test_a_station_threshold_overrides_and_is_listed(config, admin, station_service):
    station = make_station(station_service, admin)
    config.set_threshold(admin, "pm25", 35, 75)
    record = config.set_threshold(admin, "pm25", 100, 200, station_id=station.id)
    assert (record.warning, record.critical) == (35, 75)  # el global no cambia
    assert [(o.station_code, o.warning, o.critical) for o in record.overrides] == [
        ("est-001", 100, 200)
    ]


def test_clearing_thresholds(config, admin, station_service):
    station = make_station(station_service, admin)
    config.set_threshold(admin, "pm25", 35, 75)
    config.set_threshold(admin, "pm25", 100, 200, station_id=station.id)
    config.clear_threshold("pm25", station_id=station.id)
    config.clear_threshold("pm25")
    pm25 = next(r for r in config.list_thresholds() if r.variable == "pm25")
    assert pm25.warning is None and pm25.overrides == ()
    with pytest.raises(ResourceNotFoundError):
        config.clear_threshold("pm25")


def test_unknown_variable_or_station_is_404(config, admin):
    with pytest.raises(ResourceNotFoundError):
        config.set_threshold(admin, "no_existe", 1, 2)
    with pytest.raises(ResourceNotFoundError):
        config.set_threshold(admin, "pm25", 1, 2, station_id=999)


def test_overrides_of_deleted_stations_are_not_listed(config, admin, station_service):
    from conftest import ADMIN_PASSWORD

    station = make_station(station_service, admin)
    config.set_threshold(admin, "pm25", 100, 200, station_id=station.id)
    station_service.delete(admin, station.id, "Retirada", ADMIN_PASSWORD)
    assert next(r for r in config.list_thresholds() if r.variable == "pm25").overrides == ()


# -- parámetros ----------------------------------------------------------------------------------


def test_settings_have_defaults(config):
    values = {s["key"]: s["value"] for s in config.get_settings()}
    assert values == {"update_interval_seconds": 30, "max_silence_seconds": 600}
    assert config.max_silence() == timedelta(minutes=10)  # RN-34


def test_update_settings(config, admin):
    config.update_settings(admin, {"max_silence_seconds": 900, "update_interval_seconds": 10})
    values = {s["key"]: s["value"] for s in config.get_settings()}
    assert values == {"update_interval_seconds": 10, "max_silence_seconds": 900}
    assert config.max_silence() == timedelta(minutes=15)


@pytest.mark.parametrize(
    "values",
    [
        {"max_silence_seconds": 60},  # menos de cuatro envíos de 30 s
        {"max_silence_seconds": 10**6},
        {"update_interval_seconds": 1},
        {"update_interval_seconds": "30"},
        {"update_interval_seconds": True},
        {"desconocido": 1},
    ],
)
def test_invalid_settings_are_rejected_and_nothing_changes(config, admin, values):
    with pytest.raises(InvalidValidationError):
        config.update_settings(admin, values)
    assert {s["key"]: s["value"] for s in config.get_settings()} == {
        k: s.default for k, s in SETTINGS.items()
    }


def test_updating_nothing_is_an_error(config, admin):
    with pytest.raises(InvalidValidationError):
        config.update_settings(admin, {})


# -- el monitor usa la configuración ------------------------------------------------------------------


def test_the_connection_monitor_follows_the_configured_limit(config, admin):
    store = MemoryStore.demo(1)
    store.update_station(1, state=StationState.ACTIVE, last_message_at=T0)
    now = T0 + timedelta(minutes=11)
    monitor = ConnectionMonitor(
        store, store, store, max_silence=config.max_silence, now_fn=lambda: now
    )
    assert monitor.check() == ["est-001"]  # 11 min > 10 min (valor por defecto)

    store2 = MemoryStore.demo(1)
    store2.update_station(1, state=StationState.ACTIVE, last_message_at=T0)
    config.update_settings(
        admin, {"max_silence_seconds": 1200}
    )  # el administrador lo sube a 20 min
    monitor2 = ConnectionMonitor(
        store2, store2, store2, max_silence=config.max_silence, now_fn=lambda: now
    )
    assert monitor2.check() == []  # 11 min <= 20 min


# -- monitor de la conexión con el bróker --------------------------------------------------------------


class StatusSource:
    def __init__(self):
        self.status = {"connected": True, "last_disconnected_at": None, "disconnect_count": 0}

    def __call__(self):
        return self.status


def test_the_broker_link_alert_opens_once_after_the_grace_period_and_closes_on_reconnect():
    store, source, clock = MemoryStore(), StatusSource(), {"now": T0}
    monitor = BrokerLinkMonitor(
        store, source, grace=timedelta(seconds=60), now_fn=lambda: clock["now"]
    )
    assert monitor.check() is False and store.alerts == []

    source.status = {"connected": False, "last_disconnected_at": T0, "disconnect_count": 1}
    clock["now"] = T0 + timedelta(seconds=30)
    assert monitor.check() is False and store.alerts == []  # aún dentro del plazo de gracia
    clock["now"] = T0 + timedelta(seconds=90)
    assert monitor.check() is True
    clock["now"] = T0 + timedelta(seconds=150)
    assert monitor.check() is True
    assert len(store.alerts) == 1  # una sola por episodio
    alert = store.alerts[0]
    assert (
        alert.kind is AlertKind.BROKER_DISCONNECTED
        and alert.station_id is None
        and not alert.closed
    )

    source.status = {"connected": True, "last_disconnected_at": T0, "disconnect_count": 1}
    assert monitor.check() is False
    assert store.alerts[0].closed


def test_a_brief_disconnection_does_not_raise_an_alert():
    store, source, clock = MemoryStore(), StatusSource(), {"now": T0}
    monitor = BrokerLinkMonitor(
        store, source, grace=timedelta(seconds=60), now_fn=lambda: clock["now"]
    )
    source.status = {"connected": False, "last_disconnected_at": T0, "disconnect_count": 1}
    clock["now"] = T0 + timedelta(seconds=20)
    monitor.check()
    source.status = {"connected": True, "last_disconnected_at": T0, "disconnect_count": 1}
    clock["now"] = T0 + timedelta(seconds=40)
    monitor.check()
    assert store.alerts == []


# -- HTTP -----------------------------------------------------------------------------------------------------


def test_thresholds_api_flow(admin_api):
    rows = admin_api.get(f"{BASE}/thresholds").json()
    assert len(rows) == 11 and rows[0]["warning"] is None
    ok = admin_api.put(f"{BASE}/thresholds/pm25", json={"warning": 35, "critical": 75})
    assert ok.status_code == 200 and (ok.json()["warning"], ok.json()["critical"]) == (35, 75)
    bad = admin_api.put(f"{BASE}/thresholds/pm25", json={"warning": 90, "critical": 75})
    assert bad.status_code == 400 and "warning" in bad.json()["errors"]["fields"]
    assert (
        admin_api.put(
            f"{BASE}/thresholds/no_existe", json={"warning": 1, "critical": 2}
        ).status_code
        == 404
    )
    assert admin_api.delete(f"{BASE}/thresholds/pm25").status_code == 204
    assert admin_api.delete(f"{BASE}/thresholds/pm25").status_code == 404


def test_station_threshold_and_settings_api(admin_api):
    sid = admin_api.post(
        f"{BASE}/stations",
        json={
            "name": "Parque",
            "latitude": 6.1552,
            "longitude": -75.3738,
            "sensors": ["honeywell"],
        },
    ).json()["station"]["id"]
    admin_api.put(f"{BASE}/thresholds/pm25", json={"warning": 35, "critical": 75})
    over = admin_api.put(
        f"{BASE}/stations/{sid}/thresholds/pm25", json={"warning": 100, "critical": 200}
    )
    assert over.json()["overrides"][0]["station_code"] == "est-001"
    assert admin_api.delete(f"{BASE}/stations/{sid}/thresholds/pm25").status_code == 204

    settings = admin_api.get(f"{BASE}/settings").json()
    assert {s["key"] for s in settings} == {"update_interval_seconds", "max_silence_seconds"}
    saved = admin_api.put(f"{BASE}/settings", json={"values": {"max_silence_seconds": 900}})
    assert {s["key"]: s["value"] for s in saved.json()}["max_silence_seconds"] == 900
    assert (
        admin_api.put(f"{BASE}/settings", json={"values": {"max_silence_seconds": 5}}).status_code
        == 400
    )


def test_the_refresh_interval_is_public_and_follows_the_setting(admin_api, api):
    assert api.get("/api/v1/config/refresh").json() == {"update_interval_seconds": 30}
    admin_api.put(f"{BASE}/settings", json={"values": {"update_interval_seconds": 10}})
    assert admin_api.get("/api/v1/config/refresh").json() == {"update_interval_seconds": 10}


def test_the_station_alert_level_is_part_of_the_admin_station(admin_api):
    created = admin_api.post(
        f"{BASE}/stations",
        json={
            "name": "Parque",
            "latitude": 6.1552,
            "longitude": -75.3738,
            "sensors": ["honeywell"],
        },
    ).json()["station"]
    assert created["alert_level"] == "Ninguno"


def test_config_is_for_administrators_only(api):
    assert api.get(f"{BASE}/thresholds").status_code == 401
    assert api.put(f"{BASE}/settings", json={"values": {}}).status_code == 401
