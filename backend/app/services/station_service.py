from app.providers.base_provider import SensorDataProvider
from app.schemas.station import Station


class StationService:
    def __init__(self, provider: SensorDataProvider) -> None:
        self.provider = provider

    async def list_stations(self) -> list[Station]:
        return await self.provider.get_stations()

    async def get_station(self, station_id: str) -> Station | None:
        return await self.provider.get_station(station_id)
