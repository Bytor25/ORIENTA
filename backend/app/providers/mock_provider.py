import math
import random
from datetime import UTC, datetime, timedelta

from app.providers.base_provider import SensorDataProvider
from app.schemas.alert import Alert, AlertSeverity
from app.schemas.measurement import Measurement
from app.schemas.station import Location, Station, StationState, StationStatus


class MockProvider(SensorDataProvider):
    """Deterministic, realistic environmental data for local development."""

    def __init__(self, now: datetime | None = None) -> None:
        self.now = (now or datetime.now(UTC)).replace(second=0, microsecond=0)
        self._stations = [
            Station(
                id="station-north",
                name="Estación Norte",
                location=Location(latitude=4.711, longitude=-74.0721, description="Campus Norte"),
                status=StationStatus.ONLINE,
                last_update=self.now - timedelta(minutes=2),
            ),
            Station(
                id="station-center",
                name="Estación Centro",
                location=Location(latitude=4.6097, longitude=-74.0817, description="Centro urbano"),
                status=StationStatus.WARNING,
                last_update=self.now - timedelta(minutes=8),
            ),
            Station(
                id="station-river",
                name="Estación Río",
                location=Location(
                    latitude=4.6533, longitude=-74.1078, description="Corredor hídrico"
                ),
                status=StationStatus.ONLINE,
                last_update=self.now - timedelta(minutes=4),
            ),
            Station(
                id="station-hills",
                name="Estación Cerros",
                location=Location(latitude=4.638, longitude=-74.058, description="Zona de ladera"),
                status=StationStatus.OFFLINE,
                last_update=self.now - timedelta(hours=5),
            ),
        ]

    async def get_stations(self) -> list[Station]:
        return self._stations

    async def get_station(self, station_id: str) -> Station | None:
        return next((station for station in self._stations if station.id == station_id), None)

    async def get_latest_measurement(self, station_id: str) -> Measurement | None:
        station = await self.get_station(station_id)
        if not station:
            return None
        return self._reading(station, station.last_update, 0)

    async def get_measurements(self, station_id: str, time_range: str) -> list[Measurement]:
        station = await self.get_station(station_id)
        if not station:
            return []
        config = {"24h": (24, 1), "7d": (7 * 24, 3), "30d": (30 * 24, 12)}
        hours, step = config.get(time_range, config["24h"])
        count = hours // step + 1
        start = self.now - timedelta(hours=hours)
        return [
            self._reading(station, start + timedelta(hours=index * step), index)
            for index in range(count)
        ]

    async def get_station_state(self, station_id: str) -> StationState | None:
        station = await self.get_station(station_id)
        if not station:
            return None
        return StationState(
            station_id=station.id,
            status=station.status,
            last_update=station.last_update,
        )

    async def get_alerts(self) -> list[Alert]:
        return [
            Alert(
                id="alert-1",
                station_id="station-center",
                variable="pm25",
                severity=AlertSeverity.WARNING,
                message="PM2.5 por encima del nivel recomendado",
                value=38.4,
                timestamp=self.now - timedelta(minutes=12),
            ),
            Alert(
                id="alert-2",
                station_id="station-hills",
                variable="connection",
                severity=AlertSeverity.CRITICAL,
                message="Estación sin comunicación",
                value=0,
                timestamp=self.now - timedelta(hours=5),
            ),
            Alert(
                id="alert-3",
                station_id="station-north",
                variable="co2",
                severity=AlertSeverity.INFO,
                message="Incremento moderado de CO₂",
                value=721,
                timestamp=self.now - timedelta(hours=2),
            ),
        ]

    def _reading(self, station: Station, timestamp: datetime, index: int) -> Measurement:
        station_index = self._stations.index(station)
        rng = random.Random(f"{station.id}:{timestamp.isoformat()}")
        hour = timestamp.hour + timestamp.minute / 60
        daily = math.sin((hour - 7) * math.pi / 12)
        temperature = 18.5 + station_index * 0.7 + 4.5 * daily + rng.uniform(-0.5, 0.5)
        humidity = 68 - 12 * daily - station_index * 1.5 + rng.uniform(-2.5, 2.5)
        co2 = 475 + station_index * 42 + max(0, daily) * 110 + rng.uniform(-18, 18)
        pm25 = 11 + station_index * 3.5 + max(0, daily) * 9 + rng.uniform(-2, 2)
        return Measurement(
            station_id=station.id,
            timestamp=timestamp,
            temperature=round(temperature, 1),
            humidity=round(max(25, min(95, humidity)), 1),
            co2=round(co2, 1),
            pm25=round(max(1, pm25), 1),
            pm10=round(max(2, pm25 * 1.55 + rng.uniform(-2, 3)), 1),
            extra_variables={"battery": round(92 - station_index * 7 - index * 0.01, 1)},
        )
