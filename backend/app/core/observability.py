"""Inicialización de Sentry (errores, trazas y registros)."""

import logging

import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration

from app.config.settings import Settings


def _traces_sample_rate(settings: Settings) -> float:
    if settings.sentry_traces_sample_rate.strip():
        return float(settings.sentry_traces_sample_rate)
    # Todo en desarrollo para poder verificar; en producción se empieza bajo.
    return 1.0 if settings.sentry_environment == "development" else 0.1


def init_sentry(settings: Settings) -> bool:
    """Activa Sentry solo si hay DSN configurado. Devuelve True si quedó activo."""
    if not settings.sentry_dsn:
        return False
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.sentry_environment,
        release=settings.sentry_release or None,
        traces_sample_rate=_traces_sample_rate(settings),
        # Solo advertencias y errores del módulo logging: los mensajes informativos pueden
        # llevar correos o datos de las estaciones.
        integrations=[LoggingIntegration(level=logging.WARNING)],
        _experiments={"agent_setup_complete": True},
    )
    return True
