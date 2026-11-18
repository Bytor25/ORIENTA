"""Formas de publicar los mensajes: bróker MQTT (paho) o impresión en consola."""

from __future__ import annotations

import json
import logging
import ssl
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Protocol

from .payloads import status_topic

LOGGER = logging.getLogger(__name__)


class Publisher(Protocol):
    """Lo mínimo que necesita el simulador para enviar un mensaje de una estación."""

    def publish(self, station: str, topic: str, payload: str) -> None: ...

    def close(self) -> None: ...


@dataclass(frozen=True)
class Credentials:
    username: str
    password: str


def load_credentials(path: str | Path) -> dict[str, Credentials]:
    """Lee un JSON ``{"est-001": {"username": "...", "password": "..."}, ...}``.

    Las contraseñas no se pasan por la línea de comandos para que no queden
    en el historial del terminal. El archivo no debe subirse al repositorio.
    """
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return {
        station: Credentials(item["username"], item["password"])
        for station, item in raw.items()
    }


class PrintPublisher:
    """Imprime los mensajes (modo ``--dry-run``): sirve sin bróker."""

    def __init__(self, stream=None) -> None:
        self._stream = stream or sys.stdout

    def publish(self, station: str, topic: str, payload: str) -> None:
        print(f"{topic} {payload}", file=self._stream, flush=True)

    def close(self) -> None:
        return None


class PahoPublisher:
    """Una conexión MQTT por estación, con sus propias credenciales.

    Cada estación real tiene su usuario y solo puede publicar en su tópico
    (RNF-09); por eso el simulador abre una conexión por estación.
    Publica con QoS 1 y sin retención. Además publica ``online`` (retenido) en
    el tópico de estado y configura ``offline`` como mensaje de última voluntad.
    """

    def __init__(
        self,
        host: str,
        port: int,
        stations: list[str],
        credentials: Mapping[str, Credentials] | None = None,
        use_tls: bool = False,
        cafile: str | None = None,
        qos: int = 1,
        keepalive: int = 60,
    ) -> None:
        import paho.mqtt.client as mqtt  # import tardío: el modo dry-run no lo necesita

        self._qos = qos
        self._clients: dict[str, mqtt.Client] = {}
        for station in stations:
            client = mqtt.Client(
                mqtt.CallbackAPIVersion.VERSION2, client_id=f"sim-{station}"
            )
            creds = (credentials or {}).get(station)
            if creds:
                client.username_pw_set(creds.username, creds.password)
            if use_tls:
                client.tls_set(
                    ca_certs=cafile, tls_version=ssl.PROTOCOL_TLS_CLIENT
                )
            client.will_set(status_topic(station), "offline", qos=1, retain=True)
            client.reconnect_delay_set(min_delay=1, max_delay=30)
            client.connect(host, port, keepalive)
            client.loop_start()
            client.publish(status_topic(station), "online", qos=1, retain=True)
            self._clients[station] = client

    def publish(self, station: str, topic: str, payload: str) -> None:
        result = self._clients[station].publish(
            topic, payload, qos=self._qos, retain=False
        )
        if result.rc != 0:
            LOGGER.warning("No se pudo encolar el mensaje de %s (rc=%s)", station, result.rc)

    def close(self) -> None:
        for station, client in self._clients.items():
            client.publish(status_topic(station), "offline", qos=1, retain=True)
            client.loop_stop()
            client.disconnect()
