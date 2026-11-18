"""Catálogo de sensores (V-25) y sensores de cada estación (V-26). Solo administradores,
salvo ``GET /catalog/variables``, que es público: los filtros de las vistas públicas
lo necesitan (``RF-242``)."""

from fastapi import APIRouter, status

from app.api.deps import AdminDep, AssignmentServiceDep, CatalogServiceDep
from app.catalog.models import NewSensor, NewVariable, SensorChanges, SensorRecord
from app.schemas.admin import (
    AssignSensorsIn,
    SensorCreateIn,
    SensorOut,
    SensorUpdateIn,
    VariableIn,
    VariableInfoOut,
    VariableSummaryOut,
)

admin_router = APIRouter(prefix="/admin", tags=["admin"])
public_router = APIRouter(prefix="/catalog", tags=["catalog"])


def _variable(v: VariableIn) -> NewVariable:
    return NewVariable(v.key, v.unit, v.name, v.symbol, v.minimum, v.maximum)


def to_out(sensor: SensorRecord) -> SensorOut:
    return SensorOut(
        key=sensor.key,
        short_name=sensor.short_name,
        manufacturer=sensor.manufacturer,
        model=sensor.model,
        datasheet_url=sensor.datasheet_url,
        active=sensor.active,
        station_count=sensor.station_count,
        variables=[
            VariableInfoOut(
                key=v.key,
                name=v.name,
                symbol=v.symbol,
                unit=v.unit,
                minimum=v.minimum,
                maximum=v.maximum,
            )
            for v in sensor.variables
        ],
    )


@public_router.get("/variables", response_model=list[VariableSummaryOut])
def list_variables(service: CatalogServiceDep) -> list[VariableSummaryOut]:
    """Variables del catálogo (clave, nombre, símbolo y unidad), para filtros y umbrales."""
    return [
        VariableSummaryOut(key=v.key, name=v.name, symbol=v.symbol, unit=v.unit)
        for v in service.list_variables()
    ]


@admin_router.get("/sensors", response_model=list[SensorOut])
def list_sensors(admin: AdminDep, service: CatalogServiceDep) -> list[SensorOut]:
    return [to_out(s) for s in service.list_sensors()]


@admin_router.post("/sensors", response_model=SensorOut, status_code=status.HTTP_201_CREATED)
def create_sensor(body: SensorCreateIn, admin: AdminDep, service: CatalogServiceDep) -> SensorOut:
    return to_out(
        service.create_sensor(
            NewSensor(
                short_name=body.short_name,
                model=body.model,
                manufacturer=body.manufacturer,
                datasheet_url=body.datasheet_url,
                key=body.key,
                variables=[_variable(v) for v in body.variables],
            )
        )
    )


@admin_router.get("/sensors/{key}", response_model=SensorOut)
def get_sensor(key: str, admin: AdminDep, service: CatalogServiceDep) -> SensorOut:
    return to_out(service.get_sensor(key))


@admin_router.patch("/sensors/{key}", response_model=SensorOut)
def update_sensor(
    key: str, body: SensorUpdateIn, admin: AdminDep, service: CatalogServiceDep
) -> SensorOut:
    return to_out(
        service.update_sensor(
            key,
            SensorChanges(
                short_name=body.short_name,
                model=body.model,
                manufacturer=body.manufacturer,
                datasheet_url=body.datasheet_url,
                active=body.active,
                variables=[_variable(v) for v in body.variables],
                remove_variables=body.remove_variables,
            ),
        )
    )


@admin_router.delete("/sensors/{key}", status_code=status.HTTP_204_NO_CONTENT)
def delete_sensor(key: str, admin: AdminDep, service: CatalogServiceDep) -> None:
    """Elimina un sensor sin estaciones ni historial; un sensor asignado se rechaza (RF-243)."""
    service.delete_sensor(key)


@admin_router.get("/stations/{station_id}/sensors", response_model=list[SensorOut])
def station_sensors(
    station_id: int, admin: AdminDep, service: AssignmentServiceDep
) -> list[SensorOut]:
    return [to_out(s) for s in service.list_for_station(station_id)]


@admin_router.post("/stations/{station_id}/sensors", response_model=list[SensorOut])
def assign_sensors(
    station_id: int, body: AssignSensorsIn, admin: AdminDep, service: AssignmentServiceDep
) -> list[SensorOut]:
    return [to_out(s) for s in service.assign(admin, station_id, body.sensors)]


@admin_router.delete("/stations/{station_id}/sensors/{key}", response_model=list[SensorOut])
def retire_sensor(
    station_id: int, key: str, admin: AdminDep, service: AssignmentServiceDep
) -> list[SensorOut]:
    """Retira el sensor de la estación; sus lecturas se conservan (RF-251)."""
    return [to_out(s) for s in service.retire(admin, station_id, key)]
