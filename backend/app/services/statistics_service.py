from statistics import fmean

from app.providers.base_provider import SensorDataProvider
from app.schemas.dashboard import DashboardSummary
from app.schemas.station import StationStatus


class StatisticsService:
    def __init__(self, provider: SensorDataProvider) -> None:
        self.provider = provider

    async def dashboard_summary(self) -> DashboardSummary:
        stations = await self.provider.get_stations()
        measurements = []
        for station in stations:
            latest = await self.provider.get_latest_measurement(station.id)
            if latest:
                measurements.append(latest)

        def average(field: str) -> float | None:
            values = [getattr(item, field) for item in measurements]
            present = [value for value in values if value is not None]
            return round(fmean(present), 1) if present else None

        return DashboardSummary(
            total_stations=len(stations),
            active_stations=sum(s.status == StationStatus.ONLINE for s in stations),
            warning_stations=sum(s.status == StationStatus.WARNING for s in stations),
            offline_stations=sum(s.status == StationStatus.OFFLINE for s in stations),
            last_update=max((s.last_update for s in stations), default=None),
            average_temperature=average("temperature"),
            average_humidity=average("humidity"),
            average_co2=average("co2"),
            average_pm25=average("pm25"),
            average_pm10=average("pm10"),
        )
