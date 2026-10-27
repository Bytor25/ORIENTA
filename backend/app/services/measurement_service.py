from app.providers.base_provider import SensorDataProvider
from app.schemas.measurement import Measurement


class MeasurementService:
    VALID_RANGES = {"24h", "7d", "30d"}

    def __init__(self, provider: SensorDataProvider) -> None:
        self.provider = provider

    async def latest(self, station_id: str) -> Measurement | None:
        return await self.provider.get_latest_measurement(station_id)

    async def history(self, station_id: str, time_range: str) -> list[Measurement]:
        if time_range not in self.VALID_RANGES:
            raise ValueError("Range must be one of: 24h, 7d, 30d")
        return await self.provider.get_measurements(station_id, time_range)
