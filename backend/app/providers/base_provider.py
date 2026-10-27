from abc import ABC, abstractmethod

from app.schemas.alert import Alert
from app.schemas.measurement import Measurement
from app.schemas.station import Station, StationState


class SensorDataProvider(ABC):
    """Contract implemented by every external IoT platform adapter."""

    @abstractmethod
    async def get_stations(self) -> list[Station]: ...

    @abstractmethod
    async def get_station(self, station_id: str) -> Station | None: ...

    @abstractmethod
    async def get_latest_measurement(self, station_id: str) -> Measurement | None: ...

    @abstractmethod
    async def get_measurements(
        self, station_id: str, time_range: str
    ) -> list[Measurement]: ...

    @abstractmethod
    async def get_station_state(self, station_id: str) -> StationState | None: ...

    @abstractmethod
    async def get_alerts(self) -> list[Alert]: ...
