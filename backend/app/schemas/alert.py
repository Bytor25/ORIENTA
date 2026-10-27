from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel


class AlertSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Alert(BaseModel):
    id: str
    station_id: str
    variable: str
    severity: AlertSeverity
    message: str
    value: float
    timestamp: datetime
