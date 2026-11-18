"""Suscriptor MQTT de la plataforma (HU-2.1.2).

* Conexión autenticada y cifrada (TLS con verificación del certificado).
* Se suscribe a los tópicos de lecturas de todas las estaciones.
* Si la conexión se cae, el cliente reconecta solo (con espera creciente) y
  **se vuelve a suscribir** en cada conexión, sin intervención manual.
* Las credenciales vienen de la configuración (variables de entorno), nunca del
  código, y no se incluyen en ``repr`` ni en los registros.

El cliente usa ``paho-mqtt`` con su propio hilo de red; los mensajes llegan al
``on_message`` del suscriptor en ese hilo. El procesamiento (F2.2) debe ser
rápido o pasar el trabajo a una cola.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from app.ingestion.topics import READINGS_FILTER, station_from_readings_topic

if TYPE_CHECKING:  # pragma: no cover
    from app.config.settings import Settings

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class MqttConfig:
    host: str
    port: int = 8883
    username: str = ""
    password: str = field(default="", repr=False)  # nunca se imprime
    use_tls: bool = True
    ca_file: str | None = None
    client_id: str = "idi-fr-05-ingestor"
    topic_filter: str = READINGS_FILTER
    qos: int = 1
    keepalive: int = 60

    @classmethod
    def from_settings(cls, settings: Settings) -> MqttConfig:
        return cls(
            host=settings.mqtt_host,
            port=settings.mqtt_port,
            username=settings.mqtt_username,
            password=settings.mqtt_password.get_secret_value(),
            use_tls=settings.mqtt_use_tls,
            ca_file=settings.mqtt_ca_file or None,
            client_id=settings.mqtt_client_id,
        )


@dataclass(frozen=True)
class IncomingMessage:
    topic: str
    station: str | None  # código de estación según el tópico; None si no es válido
    payload: bytes
    received_at: datetime  # hora de llegada al servidor (UTC), base de RN-34


MessageHandler = Callable[[IncomingMessage], None]


class MqttSubscriber:
    def __init__(
        self,
        config: MqttConfig,
        on_message: MessageHandler,
        client_factory: Callable[[str], Any] | None = None,
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        if not config.host:
            raise ValueError("MQTT_HOST no está configurado")
        self._config = config
        self._handler = on_message
        self._now = now_fn
        self._lock = threading.Lock()
        self._client = (client_factory or self._default_factory)(config.client_id)
        self._connected = False
        self._stopping = False
        self.disconnect_count = 0
        self.last_connected_at: datetime | None = None
        self.last_disconnected_at: datetime | None = None
        self.last_message_at: datetime | None = None
        self._configure()

    # -- creación y configuración del cliente --------------------------------

    @staticmethod
    def _default_factory(client_id: str) -> Any:
        import paho.mqtt.client as mqtt

        # Sesión persistente: el bróker conserva la suscripción y los mensajes
        # QoS 1 durante cortes breves. Igual nos suscribimos en cada conexión.
        return mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2, client_id=client_id, clean_session=False
        )

    def _configure(self) -> None:
        cfg = self._config
        client = self._client
        if cfg.username:
            client.username_pw_set(cfg.username, cfg.password)
        if cfg.use_tls:
            # Verifica el certificado del bróker; no se desactiva la verificación.
            client.tls_set(ca_certs=cfg.ca_file)
        client.reconnect_delay_set(min_delay=1, max_delay=60)
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message

    # -- ciclo de vida -------------------------------------------------------

    def start(self) -> None:
        """Conecta en segundo plano; reintenta solo si el bróker no responde."""
        self._client.connect_async(self._config.host, self._config.port, self._config.keepalive)
        self._client.loop_start()

    def stop(self) -> None:
        self._stopping = True  # el cierre es intencional: no es una caída del bróker
        self._client.loop_stop()
        self._client.disconnect()

    # -- estado (insumo de la alerta "Desconexión con el bróker", PA-49) -----

    @property
    def connected(self) -> bool:
        with self._lock:
            return self._connected

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "connected": self._connected,
                "disconnect_count": self.disconnect_count,
                "last_connected_at": self.last_connected_at,
                "last_disconnected_at": self.last_disconnected_at,
                "last_message_at": self.last_message_at,
            }

    # -- callbacks de paho (v2) ----------------------------------------------

    def _on_connect(
        self, client: Any, userdata: Any, flags: Any, reason_code: Any, properties: Any = None
    ) -> None:
        if getattr(reason_code, "is_failure", False):
            LOGGER.error("Conexión al bróker rechazada: %s", reason_code)
            return
        with self._lock:
            self._connected = True
            self.last_connected_at = self._now()
        # En cada conexión (también en las reconexiones): así no se pierde la
        # suscripción aunque el bróker haya descartado la sesión.
        client.subscribe(self._config.topic_filter, qos=self._config.qos)
        LOGGER.info("Conectado al bróker; suscrito a %s", self._config.topic_filter)

    def _on_disconnect(
        self,
        client: Any,
        userdata: Any,
        disconnect_flags: Any,
        reason_code: Any = None,
        properties: Any = None,
    ) -> None:
        if self._stopping:
            with self._lock:
                self._connected = False
            LOGGER.info("Desconectado del bróker por cierre solicitado")
            return
        with self._lock:
            self._connected = False
            self.disconnect_count += 1
            self.last_disconnected_at = self._now()
        LOGGER.warning("Desconectado del bróker (%s); se reconectará solo", reason_code)

    def _on_message(self, client: Any, userdata: Any, message: Any) -> None:
        received_at = self._now()
        with self._lock:
            self.last_message_at = received_at
        incoming = IncomingMessage(
            topic=message.topic,
            station=station_from_readings_topic(message.topic),
            payload=bytes(message.payload),
            received_at=received_at,
        )
        try:
            self._handler(incoming)
        except Exception:  # un mensaje defectuoso no debe detener la ingesta
            LOGGER.exception("Error al procesar un mensaje del tópico %s", message.topic)
