"""Bróker MQTT de desarrollo, en Python puro (no necesita Docker ni Mosquitto).

SOLO PARA DESARROLLO LOCAL: escucha en 127.0.0.1:1883, sin autenticación, sin TLS y sin
permisos por tópico. No reproduce la seguridad del bróker real (ADR-0007, RNF-09).

    pip install amqtt
    python infra/dev/dev_broker.py
"""

import asyncio
import contextlib
import logging

try:
    from amqtt.broker import Broker
except ImportError:  # pragma: no cover
    raise SystemExit("Falta amqtt: ejecute  pip install amqtt") from None

HOST, PORT = "127.0.0.1", 1883


async def main() -> None:
    logging.basicConfig(level=logging.WARNING)
    broker = Broker(
        {
            "listeners": {"default": {"type": "tcp", "bind": f"{HOST}:{PORT}"}},
            "sys_interval": 0,
            "auth": {"allow-anonymous": True, "plugins": ["auth_anonymous"]},
            "topic-check": {"enabled": False},
        }
    )
    await broker.start()
    print(
        f"Bróker de desarrollo en {HOST}:{PORT} (sin autenticación). Ctrl+C para detenerlo.",
        flush=True,
    )
    try:
        await asyncio.Event().wait()
    finally:
        await broker.shutdown()


if __name__ == "__main__":
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(main())
