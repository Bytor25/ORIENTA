"""Proceso de ingesta: ``python -m app.ingestion`` (desde la carpeta backend).

Conecta con el bróker, valida cada mensaje, lo almacena y vigila las
desconexiones.

* Con ``DATABASE_URL`` usa la base de datos (hay que correr antes
  ``alembic upgrade head`` y registrar las estaciones).
* Sin ``DATABASE_URL`` usa un almacén **en memoria con las estaciones
  est-001 a est-005** y no guarda nada: sirve para probar con el simulador.
"""

from __future__ import annotations

import logging
import sys
import threading
from datetime import timedelta

from app.config.settings import get_settings
from app.core.observability import init_sentry
from app.ingestion.memory import MemoryStore
from app.ingestion.monitor import BrokerLinkMonitor, ConnectionMonitor
from app.ingestion.mqtt_client import IncomingMessage, MqttConfig, MqttSubscriber
from app.ingestion.pipeline import IngestionPipeline

LOGGER = logging.getLogger("ingestion")


def build_store():
    settings = get_settings()
    url = settings.database_url.get_secret_value()
    if url:
        from app.db.store import SqlStore, create_engine_from_url

        LOGGER.info("Usando la base de datos configurada")
        return SqlStore(create_engine_from_url(url))
    LOGGER.warning(
        "DATABASE_URL vacío: ingesta EN MEMORIA con est-001 a est-005; no se guarda nada"
    )
    return MemoryStore.demo(5)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = get_settings()
    init_sentry(settings)
    if not settings.mqtt_host:
        LOGGER.error("Configure MQTT_HOST (y las demás variables MQTT_*) en el entorno o en .env")
        return 2

    store = build_store()
    pipeline = IngestionPipeline(
        store,
        store,
        store,
        tolerance=timedelta(seconds=settings.ingest_timestamp_tolerance_seconds),
        max_bytes=settings.ingest_max_message_bytes,
    )

    def handle(message: IncomingMessage) -> None:
        result = pipeline.handle(message)
        LOGGER.info(
            "estación=%s resultado=%s%s guardadas=%d%s",
            message.station or "<tópico no válido>",
            result.outcome.value,
            f" ({result.reason})" if result.reason else "",
            result.stored,
            " corregida" if result.corrected else "",
        )

    # El tiempo máximo sin mensajes sale de la configuración (V-15) si hay base de datos.
    max_silence = timedelta(seconds=settings.ingest_max_silence_seconds)
    if settings.database_url.get_secret_value():
        from app.stations.repository import SqlStationRepository
        from app.system_config.repository import SqlConfigRepository
        from app.system_config.service import ConfigService

        config = ConfigService(
            SqlConfigRepository(store._engine), SqlStationRepository(store._engine)
        )
        max_silence = config.max_silence  # se vuelve a leer en cada revisión
    monitor = ConnectionMonitor(store, store, store, max_silence=max_silence)
    stop = threading.Event()
    holder: dict = {}
    link = BrokerLinkMonitor(
        store, lambda: holder["subscriber"].status() if holder else {"connected": True}
    )

    def watch() -> None:
        interval = settings.ingest_monitor_interval_seconds
        while not stop.wait(interval):
            for check in (monitor.check, link.check):
                try:
                    check()
                except Exception:  # un error puntual no debe detener la vigilancia
                    LOGGER.exception("Error en la vigilancia de desconexiones")

    threading.Thread(target=watch, daemon=True).start()

    subscriber = MqttSubscriber(MqttConfig.from_settings(settings), handle)
    holder["subscriber"] = subscriber
    subscriber.start()
    try:
        stop.wait()
    except KeyboardInterrupt:
        LOGGER.info("Deteniendo la ingesta")
    finally:
        stop.set()
        subscriber.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
