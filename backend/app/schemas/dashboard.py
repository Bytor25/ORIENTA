from datetime import datetime

from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_stations: int
    active_stations: int
    warning_stations: int
    offline_stations: int
    last_update: datetime | None
    average_temperature: float | None
    average_humidity: float | None
    average_co2: float | None
    average_pm25: float | None
    average_pm10: float | None
