"""Tópicos MQTT del contrato v1 (ver contracts/mqtt y docs/arquitectura/contrato_mqtt.md)."""

from __future__ import annotations

import re

CONTRACT_VERSION = 1
ROOT = f"idi-fr-05/v{CONTRACT_VERSION}/stations"

# Todas las estaciones: la plataforma se suscribe con un comodín. El bróker
# restringe a cada estación a publicar solo en su propio tópico (RNF-09).
READINGS_FILTER = f"{ROOT}/+/readings"
STATUS_FILTER = f"{ROOT}/+/status"

_STATION_CODE = r"[a-z0-9][a-z0-9-]{2,31}"
_READINGS_RE = re.compile(rf"^{re.escape(ROOT)}/({_STATION_CODE})/readings$")
_STATUS_RE = re.compile(rf"^{re.escape(ROOT)}/({_STATION_CODE})/status$")


def readings_topic(station_code: str) -> str:
    return f"{ROOT}/{station_code}/readings"


def station_from_readings_topic(topic: str) -> str | None:
    """Código de estación de un tópico de lecturas, o None si el tópico no es válido."""
    match = _READINGS_RE.match(topic)
    return match.group(1) if match else None


def station_from_status_topic(topic: str) -> str | None:
    match = _STATUS_RE.match(topic)
    return match.group(1) if match else None
