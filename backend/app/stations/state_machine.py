"""Transiciones de estado de una estación por acción del administrador (V-07, V-08).

Está en un solo lugar para que se pueda probar completa (``RQ-40``). Los estados
automáticos (*NoData*, *Active*, *Warning*, *Error*) los calcula la ingesta
(``RN-15``); aquí solo se decide qué acciones permite cada estado.

* *Deshabilitar* (sin o con ocultar): desde *NoData*, *Active*, *Warning* o
  *Error* → *Inactive* o *Hidden*.
* *Habilitar*: *Inactive* → *NoData* (hasta el primer mensaje).
* *Mostrar*: *Hidden* → *Inactive*. Una *Hidden* no se habilita directamente.
* *Eliminar*: desde cualquier estado menos *Deleted* → *Deleted* (final).

Ocultar una estación que ya está *Inactive* **no** está permitido: V-07 solo
ofrece *Habilitar* en ese estado. Está abierto en ``PA-37``; para permitirlo,
agregar ``Inactive`` a ``HIDEABLE``.
"""

from __future__ import annotations

from app.core.exceptions import ResourceConflictError
from app.ingestion.models import LISTENING_STATES, StationState

DISABLEABLE = LISTENING_STATES  # NoData, Active, Warning, Error
HIDEABLE = DISABLEABLE  # PA-37: hoy no incluye Inactive


def after_disable(state: StationState, hide: bool) -> StationState:
    if state not in DISABLEABLE:
        raise ResourceConflictError(
            f"No se puede deshabilitar una estación en estado {state.value}", {"state": state.value}
        )
    if hide and state not in HIDEABLE:  # pragma: no cover - mientras HIDEABLE == DISABLEABLE
        raise ResourceConflictError(f"No se puede ocultar una estación en estado {state.value}")
    return StationState.HIDDEN if hide else StationState.INACTIVE


def after_enable(state: StationState) -> StationState:
    if state is StationState.HIDDEN:
        raise ResourceConflictError(
            "Una estación oculta debe mostrarse antes de habilitarse", {"state": state.value}
        )
    if state is not StationState.INACTIVE:
        raise ResourceConflictError(
            f"Solo se puede habilitar una estación inactiva (estado actual: {state.value})",
            {"state": state.value},
        )
    return StationState.NO_DATA


def after_show(state: StationState) -> StationState:
    if state is not StationState.HIDDEN:
        raise ResourceConflictError(
            f"Solo se puede mostrar una estación oculta (estado actual: {state.value})",
            {"state": state.value},
        )
    return StationState.INACTIVE


def after_delete(state: StationState) -> StationState:
    if state is StationState.DELETED:
        raise ResourceConflictError("La estación ya está eliminada", {"state": state.value})
    return StationState.DELETED


def button_label(state: StationState) -> str | None:
    """Etiqueta del botón de estado (RF-64); None si no hay acción."""
    if state in DISABLEABLE:
        return "Deshabilitar"
    if state is StationState.INACTIVE:
        return "Habilitar"
    if state is StationState.HIDDEN:
        return "Mostrar"
    return None


# Visibilidad (especificación §2.2): el mapa y el listado público no incluyen
# estaciones ocultas ni eliminadas; el administrador ve las ocultas en el listado.
def visible_on_public_map(state: StationState) -> bool:
    return state not in (StationState.HIDDEN, StationState.DELETED)


def visible_to_admin_list(state: StationState) -> bool:
    return state is not StationState.DELETED
