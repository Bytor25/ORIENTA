"""Administración de estaciones (F2.3). Todos los endpoints exigen una sesión de
administrador **en el servidor** (``require_admin``): ocultar botones en la
interfaz no basta (``RNF-03``, ``RQ-01``)."""

from fastapi import APIRouter, Query, status

from app.api.deps import AdminDep, GeocoderDep, PublicServiceDep, StationServiceDep
from app.api.v1.public import to_public_station
from app.schemas.admin import (
    AdminRefOut,
    CreatedStationOut,
    CreateStationIn,
    CredentialsOut,
    DeletedStationOut,
    DeleteIn,
    DisableIn,
    PlaceOut,
    RegenerateIn,
    StationOut,
    UpdateStationIn,
)
from app.schemas.public import HiddenStationOut
from app.stations import state_machine as sm
from app.stations.models import NewStation, StationChanges, StationRecord

router = APIRouter(prefix="/admin", tags=["admin"])


def to_out(record: StationRecord) -> StationOut:
    return StationOut(
        id=record.id,
        code=record.code,
        name=record.name,
        description=record.description,
        address=record.address,
        latitude=record.latitude,
        longitude=record.longitude,
        state=record.state,
        alert_level=record.alert_level,
        action_label=sm.button_label(record.state),
        version=record.version,
        sensors=list(record.sensors),
        created_at=record.created_at,
        last_message_at=record.last_message_at,
    )


@router.post("/stations", response_model=CreatedStationOut, status_code=status.HTTP_201_CREATED)
def create_station(
    body: CreateStationIn, admin: AdminDep, service: StationServiceDep
) -> CreatedStationOut:
    """Crea una estación (V-14). Las credenciales se devuelven **una sola vez**."""
    created = service.create(
        admin,
        NewStation(
            name=body.name,
            latitude=body.latitude,
            longitude=body.longitude,  # type: ignore[arg-type]
            sensors=body.sensors,
            description=body.description,
            address=body.address,
            code=body.code,
            network=body.network,
        ),
    )
    c = created.credentials
    return CreatedStationOut(
        station=to_out(created.station),
        credentials=CredentialsOut(
            username=c.username, password=c.password, topic=c.topic, broker_synced=c.broker_synced
        ),
    )


@router.get("/stations", response_model=list[StationOut])
def list_stations(admin: AdminDep, service: StationServiceDep) -> list[StationOut]:
    """Listado del administrador: incluye las estaciones ocultas, no las eliminadas."""
    return [to_out(r) for r in service.list_for_admin()]


@router.get("/stations/deleted", response_model=list[DeletedStationOut])
def list_deleted_stations(admin: AdminDep, service: StationServiceDep) -> list[DeletedStationOut]:
    """V-18: estaciones eliminadas, con fecha, administrador y motivo. Una lista vacía significa
    que no hay estaciones eliminadas (la vista muestra su mensaje). Va antes de ``/stations/{id}``."""
    return [
        DeletedStationOut(
            id=item.station.id,
            code=item.station.code,
            name=item.station.name,
            address=item.station.address,
            deleted_at=item.station.deleted_at,
            reason=item.station.delete_reason,
            deleted_by=AdminRefOut(id=item.station.deleted_by, name=item.deleted_by_name)
            if item.station.deleted_by
            else None,
        )
        for item in service.list_deleted()
    ]


@router.get("/stations/{station_id}", response_model=StationOut)
def get_station(station_id: int, admin: AdminDep, service: StationServiceDep) -> StationOut:
    return to_out(service.get(station_id))


@router.patch("/stations/{station_id}", response_model=StationOut)
def update_station(
    station_id: int, body: UpdateStationIn, admin: AdminDep, service: StationServiceDep
) -> StationOut:
    return to_out(
        service.update(
            admin,
            station_id,
            StationChanges(
                version=body.version,
                name=body.name,
                description=body.description,
                address=body.address,
                latitude=body.latitude,
                longitude=body.longitude,
            ),
        )
    )


@router.post("/stations/{station_id}/disable", response_model=StationOut)
def disable_station(
    station_id: int, admin: AdminDep, service: StationServiceDep, body: DisableIn | None = None
) -> StationOut:
    return to_out(service.disable(admin, station_id, hide=body.hide if body else False))


@router.post("/stations/{station_id}/enable", response_model=StationOut)
def enable_station(station_id: int, admin: AdminDep, service: StationServiceDep) -> StationOut:
    return to_out(service.enable(admin, station_id))


@router.post("/stations/{station_id}/show", response_model=StationOut)
def show_station(station_id: int, admin: AdminDep, service: StationServiceDep) -> StationOut:
    return to_out(service.show(admin, station_id))


@router.post("/stations/{station_id}/delete", response_model=StationOut)
def delete_station(
    station_id: int, body: DeleteIn, admin: AdminDep, service: StationServiceDep
) -> StationOut:
    """Eliminación lógica (V-08): exige motivo y la contraseña del administrador."""
    return to_out(service.delete(admin, station_id, body.reason, body.password))


@router.post("/stations/{station_id}/credentials/regenerate", response_model=CredentialsOut)
def regenerate_credentials(
    station_id: int, body: RegenerateIn, admin: AdminDep, service: StationServiceDep
) -> CredentialsOut:
    """Regenera las credenciales de la estación (V-28). Las anteriores dejan de funcionar
    de inmediato; las nuevas se devuelven **una sola vez**. Exige la contraseña."""
    c = service.regenerate_credentials(admin, station_id, body.password)
    return CredentialsOut(
        username=c.username, password=c.password, topic=c.topic, broker_synced=c.broker_synced
    )


@router.get("/hidden-stations", response_model=list[HiddenStationOut])
def hidden_stations(admin: AdminDep, service: PublicServiceDep) -> list[HiddenStationOut]:
    """Estaciones ocultas con el aspecto del listado público (HU-3.2.1): solo para administradores."""
    return [
        HiddenStationOut(id=v.id, **to_public_station(v).model_dump())
        for v in service.hidden_stations()
    ]


@router.get("/geocode", response_model=list[PlaceOut])
def geocode(
    admin: AdminDep, geocoder: GeocoderDep, q: str = Query(min_length=3, max_length=200)
) -> list[PlaceOut]:
    """Dirección → coordenadas (HU-2.3.2)."""
    return [
        PlaceOut(latitude=p.latitude, longitude=p.longitude, address=p.address)
        for p in geocoder.search(q)
    ]


@router.get("/geocode/reverse", response_model=PlaceOut | None)
def reverse_geocode(
    admin: AdminDep,
    geocoder: GeocoderDep,
    lat: float = Query(ge=-90, le=90),
    lon: float = Query(ge=-180, le=180),
) -> PlaceOut | None:
    """Coordenadas → dirección (HU-2.3.2). ``null`` si no hay resultado."""
    place = geocoder.reverse(lat, lon)
    return (
        PlaceOut(latitude=place.latitude, longitude=place.longitude, address=place.address)
        if place
        else None
    )
