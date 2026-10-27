from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel


class StationStatus(StrEnum):
    ONLINE = "online"
    OFFLINE = "offline"
    WARNING = "warning"


class Location(BaseModel):
    latitude: float
    longitude: float
    description: str


class Station(BaseModel):
    id: str
    name: str
    location: Location
    status: StationStatus
    last_update: datetime


class StationState(BaseModel):
    station_id: str
    status: StationStatus
    last_update: datetime
