"""Formatos del mensaje MQTT por estación (V-27). Solo administradores.

La plantilla del tópico **no es configurable** todavía: todas las estaciones
publican en el tópico del contrato (ver ``docs/arquitectura/contrato_mqtt.md`` §2).
"""

from fastapi import APIRouter, status

from app.api.deps import AdminDep, FormatServiceDep
from app.formats.repository import FormatRecord, VersionRecord
from app.schemas.admin import (
    AssignFormatIn,
    FormatCreateIn,
    FormatOut,
    FormatTestIn,
    FormatVersionIn,
    FormatVersionOut,
)

router = APIRouter(prefix="/admin", tags=["admin"])


def to_out(record: FormatRecord) -> FormatOut:
    return FormatOut(
        id=record.id,
        name=record.name,
        description=record.description,
        version=record.version,
        definition=record.definition,
        stations=list(record.stations),
        created_at=record.created_at,
    )


def version_out(v: VersionRecord) -> FormatVersionOut:
    return FormatVersionOut(
        number=v.number,
        valid_from=v.valid_from,
        created_by=v.created_by,
        active=v.active,
        definition=v.definition,
    )


@router.get("/formats/template")
def template(admin: AdminDep, service: FormatServiceDep) -> dict:
    """Formato equivalente al base, armado con el catálogo: punto de partida para uno propio."""
    return service.base_template()


@router.post("/formats/test")
def test_format(body: FormatTestIn, admin: AdminDep, service: FormatServiceDep) -> dict:
    """Prueba un formato con un mensaje de ejemplo. **No guarda ninguna lectura** (RF-262)."""
    return service.test(
        body.sample,
        definition=body.definition,
        format_id=body.format_id,
        station_code=body.station_code,
    )


@router.get("/formats", response_model=list[FormatOut])
def list_formats(admin: AdminDep, service: FormatServiceDep) -> list[FormatOut]:
    return [to_out(f) for f in service.list_formats()]


@router.post("/formats", response_model=FormatOut, status_code=status.HTTP_201_CREATED)
def create_format(body: FormatCreateIn, admin: AdminDep, service: FormatServiceDep) -> FormatOut:
    return to_out(service.create(admin, body.name, body.description, body.definition))


@router.get("/formats/{format_id}", response_model=FormatOut)
def get_format(format_id: int, admin: AdminDep, service: FormatServiceDep) -> FormatOut:
    return to_out(service.get(format_id))


@router.get("/formats/{format_id}/versions", response_model=list[FormatVersionOut])
def history(format_id: int, admin: AdminDep, service: FormatServiceDep) -> list[FormatVersionOut]:
    """Historial: cada versión con su fecha y el administrador que la guardó (RF-264)."""
    return [version_out(v) for v in service.history(format_id)]


@router.post(
    "/formats/{format_id}/versions", response_model=FormatOut, status_code=status.HTTP_201_CREATED
)
def new_version(
    format_id: int, body: FormatVersionIn, admin: AdminDep, service: FormatServiceDep
) -> FormatOut:
    """Guarda un cambio como versión nueva; las estaciones que lo usan la aplican desde el siguiente mensaje."""
    return to_out(service.new_version(admin, format_id, body.definition))


@router.post(
    "/formats/{format_id}/versions/{number}/restore",
    response_model=FormatOut,
    status_code=status.HTTP_201_CREATED,
)
def restore_version(
    format_id: int, number: int, admin: AdminDep, service: FormatServiceDep
) -> FormatOut:
    return to_out(service.restore(admin, format_id, number))


@router.put("/stations/{station_id}/format", status_code=status.HTTP_204_NO_CONTENT)
def assign_format(
    station_id: int, body: AssignFormatIn, admin: AdminDep, service: FormatServiceDep
) -> None:
    """Asigna un formato a la estación (``null`` = el base)."""
    service.assign_to_station(station_id, body.format_id)
