"""Pruebas de HU-2.1.2: conexión al bróker, suscripción y reconexión.

Se usa un cliente falso para no depender de un bróker real; la prueba contra
Mosquitto se hace con el simulador (ver simulator/README.md).
"""

from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.config.settings import Settings
from app.ingestion.mqtt_client import IncomingMessage, MqttConfig, MqttSubscriber
from app.ingestion.topics import (
    READINGS_FILTER,
    readings_topic,
    station_from_readings_topic,
    station_from_status_topic,
)

NOW = datetime(2026, 11, 18, 14, 30, 0, tzinfo=UTC)


class FakeClient:
    def __init__(self, client_id: str):
        self.client_id = client_id
        self.calls: list[tuple] = []
        self.on_connect = None
        self.on_disconnect = None
        self.on_message = None

    def username_pw_set(self, username, password):
        self.calls.append(("username_pw_set", username, password))

    def tls_set(self, **kwargs):
        self.calls.append(("tls_set", kwargs))

    def reconnect_delay_set(self, **kwargs):
        self.calls.append(("reconnect_delay_set", kwargs))

    def connect_async(self, host, port, keepalive):
        self.calls.append(("connect_async", host, port, keepalive))

    def loop_start(self):
        self.calls.append(("loop_start",))

    def loop_stop(self):
        self.calls.append(("loop_stop",))

    def disconnect(self):
        self.calls.append(("disconnect",))

    def subscribe(self, topic, qos=0):
        self.calls.append(("subscribe", topic, qos))

    def names(self):
        return [c[0] for c in self.calls]


def _subscriber(config=None, handler=None):
    created: list[FakeClient] = []

    def factory(client_id):
        client = FakeClient(client_id)
        created.append(client)
        return client

    config = config or MqttConfig(host="broker.example", username="plataforma", password="s3creto")
    subscriber = MqttSubscriber(
        config, handler or (lambda m: None), client_factory=factory, now_fn=lambda: NOW
    )
    return subscriber, created[0]


OK = SimpleNamespace(is_failure=False)
FAIL = SimpleNamespace(is_failure=True)


# -- tópicos -------------------------------------------------------------------


def test_topic_filter_covers_all_stations_with_a_wildcard():
    assert READINGS_FILTER == "idi-fr-05/v1/stations/+/readings"


def test_station_code_is_extracted_from_valid_topics():
    assert station_from_readings_topic(readings_topic("est-001")) == "est-001"
    assert station_from_status_topic("idi-fr-05/v1/stations/est-002/status") == "est-002"


@pytest.mark.parametrize(
    "topic",
    [
        "idi-fr-05/v2/stations/est-001/readings",
        "idi-fr-05/v1/stations/est-001/other",
        "idi-fr-05/v1/stations/Est 001/readings",
        "idi-fr-05/v1/stations//readings",
        "idi-fr-05/v1/stations/est-001/readings/extra",
        "otro/est-001/readings",
    ],
)
def test_invalid_topics_give_no_station(topic):
    assert station_from_readings_topic(topic) is None


# -- conexión ------------------------------------------------------------------


def test_start_connects_with_tls_credentials_and_background_loop():
    config = MqttConfig(
        host="broker.example",
        port=8883,
        username="plataforma",
        password="s3creto",
        use_tls=True,
        ca_file="/etc/ssl/ca.pem",
    )
    subscriber, client = _subscriber(config)
    subscriber.start()
    assert ("username_pw_set", "plataforma", "s3creto") in client.calls
    assert ("tls_set", {"ca_certs": "/etc/ssl/ca.pem"}) in client.calls
    assert ("connect_async", "broker.example", 8883, 60) in client.calls
    assert client.names()[-1] == "loop_start"
    assert any(c[0] == "reconnect_delay_set" for c in client.calls)


def test_tls_can_be_disabled_for_local_development():
    config = MqttConfig(host="localhost", port=1883, use_tls=False)
    _, client = _subscriber(config)
    assert "tls_set" not in client.names()
    assert "username_pw_set" not in client.names()  # sin usuario, sin credenciales


def test_a_host_is_required():
    with pytest.raises(ValueError):
        MqttSubscriber(MqttConfig(host=""), lambda m: None, client_factory=FakeClient)


def test_stop_closes_the_connection():
    subscriber, client = _subscriber()
    subscriber.stop()
    assert client.names()[-2:] == ["loop_stop", "disconnect"]


def test_an_intentional_stop_is_not_counted_as_a_broker_drop():
    subscriber, client = _subscriber()
    client.on_connect(client, None, {}, OK, None)
    subscriber.stop()
    client.on_disconnect(client, None, {}, None, None)
    assert not subscriber.connected
    assert subscriber.disconnect_count == 0


# -- suscripción y reconexión ---------------------------------------------------


def test_subscribes_to_the_readings_filter_when_connected():
    subscriber, client = _subscriber()
    assert not subscriber.connected
    client.on_connect(client, None, {}, OK, None)
    assert subscriber.connected
    assert ("subscribe", READINGS_FILTER, 1) in client.calls
    assert subscriber.last_connected_at == NOW


def test_resubscribes_after_every_reconnection_without_manual_action():
    subscriber, client = _subscriber()
    client.on_connect(client, None, {}, OK, None)
    client.on_disconnect(client, None, {}, SimpleNamespace(is_failure=True), None)
    assert not subscriber.connected
    assert subscriber.disconnect_count == 1
    client.on_connect(client, None, {}, OK, None)  # reconexión automática de paho
    assert subscriber.connected
    subscribes = [c for c in client.calls if c[0] == "subscribe"]
    assert len(subscribes) == 2


def test_a_rejected_connection_does_not_subscribe():
    subscriber, client = _subscriber()
    client.on_connect(client, None, {}, FAIL, None)
    assert not subscriber.connected
    assert "subscribe" not in client.names()


def test_status_reports_connection_history():
    subscriber, client = _subscriber()
    client.on_connect(client, None, {}, OK, None)
    client.on_disconnect(client, None, {}, None, None)
    status = subscriber.status()
    assert status["connected"] is False
    assert status["disconnect_count"] == 1
    assert status["last_disconnected_at"] == NOW


# -- mensajes ------------------------------------------------------------------


def test_messages_are_delivered_with_station_and_arrival_time():
    received: list[IncomingMessage] = []
    subscriber, client = _subscriber(handler=received.append)
    client.on_message(
        client, None, SimpleNamespace(topic=readings_topic("est-003"), payload=b'{"v":1}')
    )
    [message] = received
    assert message.station == "est-003"
    assert message.payload == b'{"v":1}'
    assert message.received_at == NOW  # hora de llegada al servidor (RN-34)
    assert subscriber.last_message_at == NOW


def test_a_topic_outside_the_contract_is_delivered_without_station():
    received: list[IncomingMessage] = []
    _, client = _subscriber(handler=received.append)
    client.on_message(client, None, SimpleNamespace(topic="otro/tema", payload=b"x"))
    assert received[0].station is None


def test_an_error_in_the_handler_does_not_stop_ingestion():
    def boom(message):
        raise RuntimeError("fallo")

    received: list[IncomingMessage] = []
    calls = {"n": 0}

    def handler(message):
        calls["n"] += 1
        if calls["n"] == 1:
            boom(message)
        received.append(message)

    _, client = _subscriber(handler=handler)
    msg = SimpleNamespace(topic=readings_topic("est-001"), payload=b"{}")
    client.on_message(client, None, msg)  # no propaga la excepción
    client.on_message(client, None, msg)
    assert len(received) == 1


# -- credenciales fuera del código ----------------------------------------------


def test_password_never_appears_in_repr_or_str():
    config = MqttConfig(host="broker.example", username="plataforma", password="s3creto-unico")
    assert "s3creto-unico" not in repr(config)
    assert "s3creto-unico" not in str(config)


def test_credentials_come_from_the_environment(monkeypatch):
    monkeypatch.setenv("MQTT_HOST", "broker.uco.example")
    monkeypatch.setenv("MQTT_PORT", "8883")
    monkeypatch.setenv("MQTT_USERNAME", "plataforma")
    monkeypatch.setenv("MQTT_PASSWORD", "desde-el-entorno")
    monkeypatch.setenv("MQTT_CA_FILE", "/ruta/ca.pem")
    settings = Settings(_env_file=None)
    config = MqttConfig.from_settings(settings)
    assert config.host == "broker.uco.example"
    assert config.password == "desde-el-entorno"
    assert config.use_tls is True  # TLS activado por defecto
    assert config.ca_file == "/ruta/ca.pem"
    assert "desde-el-entorno" not in repr(settings)


def test_source_code_has_no_hardcoded_broker_credentials():
    root = Path(__file__).resolve().parents[1] / "app" / "ingestion"
    for path in root.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert 'password="' not in text.replace('password=""', ""), path.name
        assert "password='" not in text, path.name
