"""Umbrales de alerta (RN-10, HU-2.6.2).

Un valor supera un umbral si es **mayor** que él: *Critical* si supera el crítico;
*Warning* si supera el de advertencia sin superar el crítico. Una variable sin
umbrales no genera alertas. Un valor igual al umbral no lo supera.
"""

from __future__ import annotations

from collections.abc import Iterable

from app.ingestion.models import AlertKind, AlertLevel, Threshold

NO_LEVEL = "Ninguno"  # nivel de alerta de una estación sin variables sobre umbral

KIND_BY_LEVEL = {
    AlertLevel.WARNING: AlertKind.THRESHOLD_WARNING,
    AlertLevel.CRITICAL: AlertKind.THRESHOLD_CRITICAL,
}


def level_for(value: float, threshold: Threshold | None) -> AlertLevel | None:
    if threshold is None:
        return None
    if value > threshold.critical:
        return AlertLevel.CRITICAL
    if value > threshold.warning:
        return AlertLevel.WARNING
    return None


def station_alert_level(levels: Iterable[AlertLevel | None]) -> str:
    """Nivel de la estación: el más alto entre sus variables (color del mapa, RN-37, PA-56 b)."""
    found = {lvl for lvl in levels if lvl is not None}
    if AlertLevel.CRITICAL in found:
        return AlertLevel.CRITICAL.value
    if AlertLevel.WARNING in found:
        return AlertLevel.WARNING.value
    return NO_LEVEL
