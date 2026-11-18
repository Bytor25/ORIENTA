"""Estado automático de una estación (RN-15).

Prioridad: ``NoData`` > ``Error`` (algún sensor *Offline*) > ``Warning``
(algún sensor en *Warning*) > ``Active`` (todos *Ok*).

En F2.2 los sensores solo pasan a *Offline* (falla, valor centinela o sin
datos) o *Ok*; *Warning* por umbrales y anomalías llega con F2.6.
"""

from __future__ import annotations

from collections.abc import Iterable

from app.ingestion.models import SensorState, StationState


def compute_station_state(sensor_states: Iterable[SensorState], *, has_data: bool) -> StationState:
    states = list(sensor_states)
    if not has_data or not states:
        return StationState.NO_DATA
    if any(s is SensorState.OFFLINE for s in states):
        return StationState.ERROR
    if any(s is SensorState.WARNING for s in states):
        return StationState.WARNING
    return StationState.ACTIVE
