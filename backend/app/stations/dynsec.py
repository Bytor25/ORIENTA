"""Administración de estaciones en Mosquitto con el plugin *dynamic security* (ADR-0007).

Cada estación tiene en el bróker:

* un **rol** ``station-{codigo}`` que solo permite publicar en sus dos tópicos
  (``…/{codigo}/readings`` y ``…/{codigo}/status``) y nada más (``RNF-09``);
* un **cliente** (usuario) con su contraseña, con ese rol.

Los comandos se envían como mensajes JSON al tópico de control
``$CONTROL/dynamic-security/v1`` y la respuesta llega a ``…/response``.

**Estado de la verificación.** Los comandos se construyeron a partir de la
documentación del plugin y se prueban con un transporte falso: **no se han
ejecutado contra un Mosquitto real** (``SPK-02``). Puntos que hay que confirmar con
la versión instalada: el nombre del tipo de ACL de publicación (``publishClientSend``
en 2.0; algunas versiones nuevas aceptan ``publishClientToBroker``; configurable)
y si ``setClientPassword`` cierra la conexión abierta (por eso la regeneración
deshabilita y vuelve a habilitar el cliente).
"""

from __future__ import annotations

import json
import logging
import secrets
import ssl
import threading
import uuid
from collections.abc import Callable
from typing import Any, Protocol

from app.core.exceptions import ExternalServiceError
from app.ingestion.topics import ROOT, readings_topic
from app.stations.broker import StationCredentials

LOGGER = logging.getLogger(__name__)

COMMAND_TOPIC = "$CONTROL/dynamic-security/v1"
RESPONSE_TOPIC = "$CONTROL/dynamic-security/v1/response"
DEFAULT_PUBLISH_ACL = "publishClientSend"
ROLE_PRIORITY = 1


def role_name(code: str) -> str:
    return f"station-{code}"


def status_topic(code: str) -> str:
    return f"{ROOT}/{code}/status"


class DynsecTransport(Protocol):
    def send(self, commands: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Envía los comandos y devuelve una respuesta por comando (con ``error`` si falló)."""


class DynsecBrokerAdmin:
    def __init__(self, transport: DynsecTransport, publish_acl: str = DEFAULT_PUBLISH_ACL) -> None:
        self._transport = transport
        self._acl = publish_acl

    # -- ayuda --------------------------------------------------------------------------------

    def _run(self, commands: list[dict[str, Any]], tolerate: tuple[str, ...] = ()) -> None:
        responses = self._transport.send(commands)
        if len(responses) != len(commands):
            raise ExternalServiceError("El bróker respondió de forma incompleta")
        for command, response in zip(commands, responses, strict=True):
            error = response.get("error")
            if error and not any(fragment in str(error).lower() for fragment in tolerate):
                raise ExternalServiceError(
                    f"El bróker rechazó {command['command']}: {error}",
                    {"command": command["command"]},
                )

    def _role_commands(self, code: str) -> list[dict[str, Any]]:
        role = role_name(code)
        return [
            {"command": "createRole", "rolename": role, "textname": f"Estación {code}"},
            *(
                {
                    "command": "addRoleACL",
                    "rolename": role,
                    "acltype": self._acl,
                    "topic": topic,
                    "priority": 0,
                    "allow": True,
                }
                for topic in (readings_topic(code), status_topic(code))
            ),
        ]

    # -- BrokerAdmin -------------------------------------------------------------------------------

    def create_credentials(self, code: str) -> StationCredentials:
        password = secrets.token_urlsafe(24)
        try:
            self._run(
                [
                    *self._role_commands(code),
                    {
                        "command": "createClient",
                        "username": code,
                        "password": password,
                        "textname": f"Estación {code}",
                    },
                    {
                        "command": "addClientRole",
                        "username": code,
                        "rolename": role_name(code),
                        "priority": ROLE_PRIORITY,
                    },
                ]
            )
        except ExternalServiceError:
            self._cleanup(code)
            raise
        return StationCredentials(code, password, readings_topic(code), broker_synced=True)

    def regenerate_credentials(self, code: str) -> StationCredentials:
        password = secrets.token_urlsafe(24)
        # Cambiar la contraseña y luego deshabilitar y habilitar al cliente cierra la
        # conexión abierta: las credenciales anteriores dejan de servir de inmediato (RF-271).
        self._run(
            [
                {"command": "setClientPassword", "username": code, "password": password},
                {"command": "disableClient", "username": code},
                {"command": "enableClient", "username": code},
            ]
        )
        return StationCredentials(code, password, readings_topic(code), broker_synced=True)

    def suspend(self, code: str) -> None:
        self._run(
            [{"command": "disableClient", "username": code}]
        )  # RN-38: también cierra su conexión

    def resume(self, code: str) -> None:
        self._run([{"command": "enableClient", "username": code}])

    def revoke(self, code: str) -> None:
        self._cleanup(code)

    def _cleanup(self, code: str) -> None:
        """Quita cliente y rol; tolera que ya no existan (la operación es idempotente)."""
        for command in (
            {"command": "deleteClient", "username": code},
            {"command": "deleteRole", "rolename": role_name(code)},
        ):
            try:
                self._run([command], tolerate=("not found", "does not exist"))
            except ExternalServiceError:
                LOGGER.exception("No se pudo ejecutar %s para %s", command["command"], code)


class MqttDynsecTransport:
    """Envía comandos por MQTT con un usuario administrador del plugin y espera la respuesta.

    Mantiene su propia conexión (se abre al primer uso). Cada solicitud lleva un
    ``correlationData`` para emparejar la respuesta.
    """

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        use_tls: bool = True,
        ca_file: str | None = None,
        timeout: float = 5.0,
        client_factory: Callable[[str], Any] | None = None,
    ) -> None:
        self._host, self._port, self._timeout = host, port, timeout
        self._lock = threading.Lock()
        self._pending: dict[str, tuple[threading.Event, list[dict[str, Any]]]] = {}
        self._connected = threading.Event()
        if client_factory is None:
            import paho.mqtt.client as mqtt

            def client_factory(client_id: str):  # noqa: F811
                return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)

        self._client = client_factory(f"idi-fr-05-dynsec-{uuid.uuid4().hex[:8]}")
        if username:
            self._client.username_pw_set(username, password)
        if use_tls:
            self._client.tls_set(ca_certs=ca_file, tls_version=ssl.PROTOCOL_TLS_CLIENT)
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message
        self._started = False

    def _on_connect(self, client, userdata, flags, reason_code, properties=None) -> None:
        if getattr(reason_code, "is_failure", False):
            LOGGER.error("Conexión de administración rechazada por el bróker: %s", reason_code)
            return
        client.subscribe(RESPONSE_TOPIC, qos=1)
        self._connected.set()

    def _on_message(self, client, userdata, message) -> None:
        try:
            body = json.loads(bytes(message.payload).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return
        responses = body.get("responses", []) if isinstance(body, dict) else []
        correlation = next(
            (r.get("correlationData") for r in responses if r.get("correlationData")), None
        )
        with self._lock:
            waiter = self._pending.get(correlation)
        if waiter:
            waiter[1].extend(responses)
            waiter[0].set()

    def _ensure_started(self) -> None:
        with self._lock:
            if self._started:
                return
            self._started = True
        self._client.connect_async(self._host, self._port, 60)
        self._client.loop_start()

    def send(self, commands: list[dict[str, Any]]) -> list[dict[str, Any]]:
        self._ensure_started()
        if not self._connected.wait(self._timeout):
            raise ExternalServiceError("No hay conexión con el bróker para administrarlo")
        correlation = uuid.uuid4().hex
        stamped = [{**c, "correlationData": correlation} for c in commands]
        event: threading.Event = threading.Event()
        collected: list[dict[str, Any]] = []
        with self._lock:
            self._pending[correlation] = (event, collected)
        try:
            self._client.publish(COMMAND_TOPIC, json.dumps({"commands": stamped}), qos=1)
            if not event.wait(self._timeout):
                raise ExternalServiceError("El bróker no respondió al comando de administración")
        finally:
            with self._lock:
                self._pending.pop(correlation, None)
        return collected

    def close(self) -> None:
        self._client.loop_stop()
        self._client.disconnect()
