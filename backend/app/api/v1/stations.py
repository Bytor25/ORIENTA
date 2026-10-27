from fastapi import APIRouter, HTTPException, Query, status

from app.api.v1.dependencies import ProviderDependency
from app.schemas.measurement import Measurement
from app.schemas.station import Station
from app.services.measurement_service import MeasurementService
from app.services.station_service import StationService

router = APIRouter(prefix="/stations", tags=["stations"])


@router.get("", response_model=list[Station])
async def list_stations(provider: ProviderDependency) -> list[Station]:
    return await StationService(provider).list_stations()


@router.get("/{station_id}", response_model=Station)
async def get_station(station_id: str, provider: ProviderDependency) -> Station:
    station = await StationService(provider).get_station(station_id)
    if not station:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Station not found")
    return station


@router.get("/{station_id}/latest", response_model=Measurement)
async def latest_measurement(
    station_id: str, provider: ProviderDependency
) -> Measurement:
    measurement = await MeasurementService(provider).latest(station_id)
    if not measurement:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Station or measurement not found")
    return measurement


@router.get("/{station_id}/measurements", response_model=list[Measurement])
async def historical_measurements(
    station_id: str,
    provider: ProviderDependency,
    time_range: str = Query("24h", alias="range", pattern=r"^(24h|7d|30d)$"),
) -> list[Measurement]:
    station = await StationService(provider).get_station(station_id)
    if not station:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Station not found")
    return await MeasurementService(provider).history(station_id, time_range)
