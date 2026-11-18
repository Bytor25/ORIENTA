"""Detección de estaciones desconectadas (RN-34, HU-2.2.5).

Una estación que estaba enviando y deja de hacerlo durante el **tiempo máximo
sin mensajes** pasa a *NoData* y genera la alerta *Tiempo sin conexión*, una sola
mientras dure la desconexión. Se mide con la hora de llegada al servidor.

* Valor por defecto: 10 minutos (``RN-34``, configurable en V-15). La historia
  HU-2.2.5 menciona 5 minutos como propuesta; la especificación v6 fija 10.
* Una estación que nunca envió un mensaje (recién creada o habilitada) ya está
  en *NoData* y no genera esta alerta; esa falta se trata aparte (``RQ-126``).
* Cuando vuelve a llegar un mensaje válido, el pipeline cierra la alerta y
  recalcula el estado.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from app.ingestion.models import AlertKind, StationState
from app.ingestion.ports import AlertEpisodes, IngestionStore, StationDirectory

LOGGER = logging.getLogger(__name__)

DEFAULT_MAX_SILENCE = timedelta(minutes=10)
_CONNECTED_STATES = frozenset({StationState.ACTIVE, StationState.WARNING, StationState.ERROR})


class ConnectionMonitor:
    def __init__(
        self,
        directory: StationDirectory,
        store: IngestionStore,
        alerts: AlertEpisodes,
        max_silence: timedelta | Callable[[], timedelta] = DEFAULT_MAX_SILENCE,
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._directory = directory
        self._store = store
        self._alerts = alerts
        # Fijo o leído en cada revisión (por ejemplo, de la configuración de V-15).
        self._max_silence = max_silence if callable(max_silence) else (lambda: max_silence)
        self._now = now_fn

    def check(self) -> list[str]:
        """Revisa todas las estaciones. Devuelve los códigos de las que pasaron a *NoData*."""
        now = self._now()
        max_silence = self._max_silence()
        disconnected: list[str] = []
        for station in self._directory.list_stations():
            if station.state not in _CONNECTED_STATES or station.last_message_at is None:
                continue
            silence = now - station.last_message_at
            if silence <= max_silence:
                continue
            self._store.update_station(station.id, state=StationState.NO_DATA)
            self._alerts.open_episode(
                AlertKind.OFFLINE,
                station.id,
                f"{station.code} no envía mensajes hace {int(silence.total_seconds() // 60)} minutos "
                f"(máximo {int(max_silence.total_seconds() // 60)})",
                {"last_message_at": station.last_message_at.isoformat()},
            )
            disconnected.append(station.code)
            LOGGER.warning("Estación %s desconectada", station.code)
        return disconnected

    def run_forever(
        self, every: timedelta = timedelta(seconds=30), stop: threading.Event | None = None
    ) -> None:
        """Revisa cada ``every`` hasta que ``stop`` se active (para el proceso de ingesta)."""
        stop = stop or threading.Event()
        while not stop.wait(every.total_seconds()):
            try:
                self.check()
            except Exception:  # un error puntual no debe detener el monitor
                LOGGER.exception("Error al revisar las desconexiones")


class BrokerLinkMonitor:
    """Alerta *Desconexión con el bróker* (``RF-152``, ``PA-49``).

    Si el suscriptor de la plataforma pierde la conexión con el bróker y no la recupera en
    ``grace``, abre **una** alerta *Informative* sin estación; la cierra al reconectar. Solo
    detecta la **desconexión**: la desincronización entre la API y el bróker (por ejemplo, un
    permiso que no se retiró) no tiene una señal clara todavía (``RQ-128``).
    """

    def __init__(
        self,
        alerts: AlertEpisodes,
        status_fn: Callable[[], dict],
        grace: timedelta = timedelta(seconds=60),
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self._alerts = alerts
        self._status = status_fn
        self._grace = grace
        self._now = now_fn
        self._since: datetime | None = None  # desde cuándo se ve desconectado

    def check(self) -> bool:
        """Devuelve True si hay una desconexión que supera el plazo de gracia."""
        status = self._status()
        now = self._now()
        if status.get("connected"):
            self._since = None
            self._alerts.close_episode(AlertKind.BROKER_DISCONNECTED, None)
            return False
        if self._since is None:
            self._since = status.get("last_disconnected_at") or now
        if now - self._since < self._grace:
            return False
        self._alerts.open_episode(
            AlertKind.BROKER_DISCONNECTED,
            None,
            f"La plataforma perdió la conexión con el bróker MQTT hace {int((now - self._since).total_seconds())} segundos "
            "y no recibe mensajes de las estaciones; se reconectará sola.",
            {
                "since": self._since.isoformat(),
                "disconnect_count": status.get("disconnect_count", 0),
            },
        )
        return True
