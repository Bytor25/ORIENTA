"""Administración de credenciales y permisos de las estaciones en el bróker (RN-28, RN-38).

``BrokerAdmin`` es la interfaz. ``LocalBrokerAdmin`` **no se comunica con
ningún bróker**: genera credenciales aleatorias y las entrega una sola vez, pero
no las instala. Existe para poder crear estaciones antes de resolver ``SPK-02``
(Mosquitto con *dynamic security*, F2.5). Mientras se use, las estaciones
creadas **no pueden publicar** hasta que alguien cree su usuario en el bróker; la
respuesta de la API lo indica con ``broker_synced = false``.
"""

from __future__ import annotations

import logging
import secrets
from dataclasses import dataclass
from typing import Protocol

from app.ingestion.topics import readings_topic

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class StationCredentials:
    username: str
    password: str
    topic: str
    broker_synced: bool


class BrokerAdmin(Protocol):
    def create_credentials(self, code: str) -> StationCredentials:
        """Crea el usuario de la estación y su permiso de publicar solo en su tópico."""

    def regenerate_credentials(self, code: str) -> StationCredentials:
        """Cambia la contraseña de la estación e **invalida de inmediato** la anterior,
        cerrando su conexión si está abierta (RF-271)."""

    def suspend(self, code: str) -> None:
        """Quita el permiso de publicar (estación deshabilitada, oculta o eliminada, RQ-41)."""

    def resume(self, code: str) -> None:
        """Devuelve el permiso de publicar (estación habilitada)."""

    def revoke(self, code: str) -> None:
        """Elimina el usuario de la estación."""


class LocalBrokerAdmin:
    def create_credentials(self, code: str) -> StationCredentials:
        LOGGER.warning(
            "Credenciales de %s generadas SIN instalarlas en el bróker (F2.5/SPK-02 pendiente)",
            code,
        )
        return StationCredentials(
            username=code,
            password=secrets.token_urlsafe(24),
            topic=readings_topic(code),
            broker_synced=False,
        )

    def regenerate_credentials(self, code: str) -> StationCredentials:
        LOGGER.warning(
            "Credenciales de %s regeneradas SIN instalarlas en el bróker (sin integración)", code
        )
        return StationCredentials(
            username=code,
            password=secrets.token_urlsafe(24),
            topic=readings_topic(code),
            broker_synced=False,
        )

    def suspend(self, code: str) -> None:
        LOGGER.warning("Permiso de %s NO retirado en el bróker (sin integración)", code)

    def resume(self, code: str) -> None:
        LOGGER.warning("Permiso de %s NO restablecido en el bróker (sin integración)", code)

    def revoke(self, code: str) -> None:
        LOGGER.warning("Usuario de %s NO eliminado en el bróker (sin integración)", code)
