"""Configuración del sistema (V-15): umbrales de alerta y parámetros. Solo administradores."""

from fastapi import APIRouter, status

from app.api.deps import AdminDep, ConfigServiceDep
from app.schemas.admin import (
    SettingOut,
    SettingsIn,
    ThresholdIn,
    ThresholdOut,
    ThresholdOverrideOut,
)
from app.system_config.repository import ThresholdRecord

router = APIRouter(prefix="/admin", tags=["admin"])
public_router = APIRouter(prefix="/config", tags=["config"])


def to_out(r: ThresholdRecord) -> ThresholdOut:
    return ThresholdOut(
        variable=r.variable,
        name=r.name,
        unit=r.unit,
        warning=r.warning,
        critical=r.critical,
        overrides=[
            ThresholdOverrideOut(
                station_id=o.station_id,
                station_code=o.station_code,
                warning=o.warning,
                critical=o.critical,
            )
            for o in r.overrides
        ],
    )


@router.get("/thresholds", response_model=list[ThresholdOut])
def list_thresholds(admin: AdminDep, service: ConfigServiceDep) -> list[ThresholdOut]:
    """Una fila por variable del catálogo; sin umbrales la variable no genera alertas."""
    return [to_out(r) for r in service.list_thresholds()]


@router.put("/thresholds/{variable}", response_model=ThresholdOut)
def set_threshold(
    variable: str, body: ThresholdIn, admin: AdminDep, service: ConfigServiceDep
) -> ThresholdOut:
    """Umbral global de la variable. La advertencia debe ser menor que el crítico (RF-144)."""
    return to_out(service.set_threshold(admin, variable, body.warning, body.critical))


@router.delete("/thresholds/{variable}", status_code=status.HTTP_204_NO_CONTENT)
def clear_threshold(variable: str, admin: AdminDep, service: ConfigServiceDep) -> None:
    service.clear_threshold(variable)


@router.put("/stations/{station_id}/thresholds/{variable}", response_model=ThresholdOut)
def set_station_threshold(
    station_id: int, variable: str, body: ThresholdIn, admin: AdminDep, service: ConfigServiceDep
) -> ThresholdOut:
    """Sobrescribe el umbral de la variable solo en esa estación (propuesta de PA-24)."""
    return to_out(
        service.set_threshold(admin, variable, body.warning, body.critical, station_id=station_id)
    )


@router.delete(
    "/stations/{station_id}/thresholds/{variable}", status_code=status.HTTP_204_NO_CONTENT
)
def clear_station_threshold(
    station_id: int, variable: str, admin: AdminDep, service: ConfigServiceDep
) -> None:
    service.clear_threshold(variable, station_id=station_id)


@router.get("/settings", response_model=list[SettingOut])
def get_settings(admin: AdminDep, service: ConfigServiceDep) -> list[SettingOut]:
    return [SettingOut(**item) for item in service.get_settings()]


@router.put("/settings", response_model=list[SettingOut])
def update_settings(
    body: SettingsIn, admin: AdminDep, service: ConfigServiceDep
) -> list[SettingOut]:
    return [SettingOut(**item) for item in service.update_settings(admin, body.values)]


@public_router.get("/refresh")
def refresh_interval(service: ConfigServiceDep) -> dict[str, int]:
    """Cada cuántos segundos deben refrescarse el mapa, el listado y el detalle (RF-15, RF-141). Público."""
    values = {item["key"]: item["value"] for item in service.get_settings()}
    return {"update_interval_seconds": values["update_interval_seconds"]}
