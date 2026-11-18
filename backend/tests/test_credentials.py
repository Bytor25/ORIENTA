"""F2.5: credenciales de estación (HU-2.5.1 y HU-2.5.2) y administración de Mosquitto."""

import json
import threading
from types import SimpleNamespace

import pytest
import sqlalchemy as sa

from app.api import deps
from app.config.settings import Settings
from app.core.exceptions import ExternalServiceError, InvalidValidationError
from app.db import tables as t
from app.ingestion.models import AlertKind
from app.stations.broker import LocalBrokerAdmin
from app.stations.dynsec import (
    COMMAND_TOPIC,
    RESPONSE_TOPIC,
    DynsecBrokerAdmin,
    MqttDynsecTransport,
    role_name,
)
from app.stations.models import NewStation
from conftest import ADMIN_PASSWORD

LAT, LON = 6.1552, -75.3738


def new_station(name="Parque"):
    return NewStation(name=name, latitude=LAT, longitude=LON, sensors=["winsen"])


# -- HU-2.5.2: regenerar ------------------------------------------------------------------------


def test_regenerate_returns_new_credentials_and_calls_the_broker(station_service, admin, broker):
    s = station_service.create(admin, new_station()).station
    first = broker.create_credentials  # noqa: F841 (la creación ya llamó al bróker)
    result = station_service.regenerate_credentials(admin, s.id, ADMIN_PASSWORD)
    assert result.username == s.code
    assert result.password == "clave-nueva-1-de-est-001"
    assert result.password != "clave-de-est-001"  # distinta de la inicial
    assert result.topic == "idi-fr-05/v1/stations/est-001/readings"
    assert ("regenerate", s.code) in broker.calls


def test_every_regeneration_gives_different_credentials(station_service, admin):
    s = station_service.create(admin, new_station()).station
    a = station_service.regenerate_credentials(admin, s.id, ADMIN_PASSWORD)
    b = station_service.regenerate_credentials(admin, s.id, ADMIN_PASSWORD)
    assert a.password != b.password


def test_a_wrong_or_empty_password_does_not_regenerate(station_service, admin, broker):
    s = station_service.create(admin, new_station()).station
    for password in ("mal", ""):
        with pytest.raises(InvalidValidationError) as error:
            station_service.regenerate_credentials(admin, s.id, password)
        assert "password" in error.value.details["fields"]
    assert ("regenerate", s.code) not in broker.calls


def test_regeneration_raises_an_informative_alert_with_the_administrator(
    station_service, admin, db_engine
):
    s = station_service.create(admin, new_station()).station
    station_service.regenerate_credentials(admin, s.id, ADMIN_PASSWORD)
    with db_engine.connect() as conn:
        alert = conn.execute(sa.select(t.alerta).order_by(t.alerta.c.id.desc())).first()
    assert alert.tipo == AlertKind.STATION_CREDENTIALS.value
    assert alert.administrador_id == admin.id and alert.estado == "Informative"
    assert "clave" not in alert.descripcion.lower()  # nunca la contraseña


def test_the_regenerated_password_is_not_stored(station_service, admin, db_engine):
    s = station_service.create(admin, new_station()).station
    new = station_service.regenerate_credentials(admin, s.id, ADMIN_PASSWORD)
    with db_engine.connect() as conn:
        row = conn.execute(sa.select(t.credencial_estacion)).one()
        everything = " ".join(
            str(v) for r in conn.execute(sa.text("SELECT * FROM credencial_estacion")) for v in r
        )
    assert row.regenerada_en is not None
    assert new.password not in everything


def test_a_deleted_station_cannot_have_its_credentials_regenerated(station_service, admin):
    from app.core.exceptions import ResourceNotFoundError

    s = station_service.create(admin, new_station()).station
    station_service.delete(admin, s.id, "Retirada", ADMIN_PASSWORD)
    with pytest.raises(ResourceNotFoundError):
        station_service.regenerate_credentials(admin, s.id, ADMIN_PASSWORD)


def test_regenerate_through_the_api_and_the_visitor_is_rejected(admin_api, api):
    sid = admin_api.post(
        "/api/v1/admin/stations",
        json={"name": "Parque", "latitude": LAT, "longitude": LON, "sensors": ["winsen"]},
    ).json()["station"]["id"]
    url = f"/api/v1/admin/stations/{sid}/credentials/regenerate"
    assert admin_api.post(url, json={"password": "mal"}).status_code == 400
    ok = admin_api.post(url, json={"password": ADMIN_PASSWORD})
    assert ok.status_code == 200 and ok.json()["password"] and ok.json()["broker_synced"] is True
    # Consultar la estación después no devuelve credenciales.
    assert "password" not in str(admin_api.get(f"/api/v1/admin/stations/{sid}").json())
    admin_api.post("/api/v1/auth/logout")
    assert api.post(url, json={"password": ADMIN_PASSWORD}).status_code == 401


# -- LocalBrokerAdmin ---------------------------------------------------------------------------


def test_the_local_broker_admin_is_honest_about_not_installing_anything():
    local = LocalBrokerAdmin()
    created = local.create_credentials("est-001")
    again = local.regenerate_credentials("est-001")
    assert created.broker_synced is False and again.broker_synced is False
    assert created.password != again.password
    assert len(created.password) >= 24


# -- DynsecBrokerAdmin: comandos ----------------------------------------------------------------


class RecordingTransport:
    def __init__(self, errors=None):
        self.sent: list[list[dict]] = []
        self.errors = errors or {}  # comando -> mensaje de error

    def send(self, commands):
        self.sent.append(commands)
        return [
            {
                "command": c["command"],
                **({"error": self.errors[c["command"]]} if c["command"] in self.errors else {}),
            }
            for c in commands
        ]

    @property
    def names(self):
        return [[c["command"] for c in batch] for batch in self.sent]


def test_creating_credentials_installs_a_role_that_only_publishes_in_its_own_topics():
    transport = RecordingTransport()
    creds = DynsecBrokerAdmin(transport).create_credentials("est-007")
    assert creds.broker_synced is True and creds.username == "est-007"
    batch = transport.sent[0]
    assert [c["command"] for c in batch] == [
        "createRole",
        "addRoleACL",
        "addRoleACL",
        "createClient",
        "addClientRole",
    ]
    acls = [c for c in batch if c["command"] == "addRoleACL"]
    assert {a["topic"] for a in acls} == {
        "idi-fr-05/v1/stations/est-007/readings",
        "idi-fr-05/v1/stations/est-007/status",
    }
    assert all(a["acltype"] == "publishClientSend" and a["allow"] is True for a in acls)
    assert all(a["rolename"] == role_name("est-007") == "station-est-007" for a in acls)
    client = next(c for c in batch if c["command"] == "createClient")
    assert client["username"] == "est-007" and client["password"] == creds.password
    # Solo se concede publicar: no hay permisos de suscripción para la estación.
    assert not any("subscribe" in str(a["acltype"]).lower() for a in acls)


def test_the_acl_type_is_configurable_for_other_mosquitto_versions():
    transport = RecordingTransport()
    DynsecBrokerAdmin(transport, publish_acl="publishClientToBroker").create_credentials("est-007")
    assert {c["acltype"] for c in transport.sent[0] if c["command"] == "addRoleACL"} == {
        "publishClientToBroker"
    }


def test_each_station_gets_a_distinct_strong_password():
    admin = DynsecBrokerAdmin(RecordingTransport())
    a, b = admin.create_credentials("est-001"), admin.create_credentials("est-002")
    assert a.password != b.password and len(a.password) >= 24


def test_if_the_broker_rejects_a_command_the_partial_setup_is_removed():
    transport = RecordingTransport(errors={"createClient": "Client already exists"})
    with pytest.raises(ExternalServiceError) as error:
        DynsecBrokerAdmin(transport).create_credentials("est-001")
    assert "createClient" in error.value.message
    # Limpieza: se intentó borrar el cliente y el rol.
    assert transport.names[1:] == [["deleteClient"], ["deleteRole"]]


def test_regenerating_changes_the_password_and_kicks_the_open_connection():
    transport = RecordingTransport()
    creds = DynsecBrokerAdmin(transport).regenerate_credentials("est-001")
    batch = transport.sent[0]
    assert [c["command"] for c in batch] == ["setClientPassword", "disableClient", "enableClient"]
    assert batch[0]["password"] == creds.password and creds.broker_synced


def test_suspend_disables_the_client_and_resume_enables_it():
    transport = RecordingTransport()
    admin = DynsecBrokerAdmin(transport)
    admin.suspend("est-001")
    admin.resume("est-001")
    assert transport.names == [["disableClient"], ["enableClient"]]


def test_revoke_deletes_client_and_role_and_tolerates_missing_ones():
    transport = RecordingTransport(
        errors={"deleteClient": "Client not found", "deleteRole": "Role not found"}
    )
    DynsecBrokerAdmin(transport).revoke("est-001")  # no lanza: ya no existían
    assert transport.names == [["deleteClient"], ["deleteRole"]]


def test_a_broker_error_on_suspend_is_reported():
    with pytest.raises(ExternalServiceError):
        DynsecBrokerAdmin(RecordingTransport(errors={"disableClient": "Client not found"})).suspend(
            "est-001"
        )


def test_an_incomplete_response_is_an_error():
    class Short:
        def send(self, commands):
            return []

    with pytest.raises(ExternalServiceError):
        DynsecBrokerAdmin(Short()).suspend("est-001")


# -- transporte MQTT (con cliente falso) -------------------------------------------------------------


class FakeMqtt:
    """Cliente MQTT falso que responde como lo haría el plugin."""

    def __init__(self, client_id, respond=True, error=None):
        self.client_id = client_id
        self.calls: list[tuple] = []
        self.respond, self.error = respond, error
        self.on_connect = self.on_message = None

    def username_pw_set(self, u, p):
        self.calls.append(("username_pw_set", u))

    def tls_set(self, **kw):
        self.calls.append(("tls_set", kw.get("ca_certs")))

    def connect_async(self, host, port, keepalive):
        self.calls.append(("connect_async", host, port))

    def loop_start(self):
        # Al arrancar, el bróker acepta la conexión.
        self.on_connect(self, None, {}, SimpleNamespace(is_failure=False), None)

    def loop_stop(self):
        pass

    def disconnect(self):
        pass

    def subscribe(self, topic, qos=0):
        self.calls.append(("subscribe", topic))

    def publish(self, topic, payload, qos=0):
        self.calls.append(("publish", topic))
        if not self.respond:
            return
        commands = json.loads(payload)["commands"]
        responses = [
            {
                "command": c["command"],
                "correlationData": c["correlationData"],
                **({"error": self.error} if self.error else {}),
            }
            for c in commands
        ]
        answer = json.dumps({"responses": responses}).encode()
        threading.Thread(
            target=self.on_message,
            args=(self, None, SimpleNamespace(topic=RESPONSE_TOPIC, payload=answer)),
        ).start()


def make_transport(**kwargs):
    holder = {}

    def factory(client_id):
        holder["client"] = FakeMqtt(client_id, **kwargs.pop("fake", {}))
        return holder["client"]

    transport = MqttDynsecTransport(
        "broker.ejemplo",
        8883,
        "admin-dynsec",
        "s3creto",
        ca_file="/ca.pem",
        timeout=1.0,
        client_factory=factory,
    )
    return transport, holder


def test_the_transport_connects_with_tls_and_credentials_and_listens_for_responses():
    transport, holder = make_transport()
    transport.send([{"command": "disableClient", "username": "est-001"}])
    calls = holder["client"].calls
    assert ("username_pw_set", "admin-dynsec") in calls
    assert ("tls_set", "/ca.pem") in calls
    assert ("connect_async", "broker.ejemplo", 8883) in calls
    assert ("subscribe", RESPONSE_TOPIC) in calls
    assert ("publish", COMMAND_TOPIC) in calls


def test_the_transport_matches_the_response_by_correlation_data():
    transport, _ = make_transport()
    responses = transport.send(
        [
            {"command": "disableClient", "username": "est-001"},
            {"command": "enableClient", "username": "est-001"},
        ]
    )
    assert [r["command"] for r in responses] == ["disableClient", "enableClient"]


def test_the_transport_returns_the_broker_error():
    transport, _ = make_transport(fake={"error": "Client not found"})
    [response] = transport.send([{"command": "disableClient", "username": "x"}])
    assert response["error"] == "Client not found"


def test_the_transport_times_out_when_the_broker_does_not_answer():
    transport, _ = make_transport(fake={"respond": False})
    with pytest.raises(ExternalServiceError) as error:
        transport.send([{"command": "disableClient", "username": "est-001"}])
    assert "no respondió" in error.value.message


def test_the_transport_fails_clearly_when_it_cannot_connect():
    class NeverConnects(FakeMqtt):
        def loop_start(self):
            pass

    transport = MqttDynsecTransport(
        "x", 1, "", "", use_tls=False, timeout=0.2, client_factory=lambda cid: NeverConnects(cid)
    )
    with pytest.raises(ExternalServiceError) as error:
        transport.send([{"command": "disableClient", "username": "est-001"}])
    assert "conexión" in error.value.message


# -- selección del administrador del bróker -------------------------------------------------------------


def test_the_default_broker_admin_is_local():
    settings = Settings(_env_file=None)
    assert isinstance(deps.get_broker_admin(settings), LocalBrokerAdmin)


def test_dynsec_requires_a_host():
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as error:
        deps.get_broker_admin(Settings(_env_file=None, broker_admin="dynsec"))
    assert error.value.status_code == 503
