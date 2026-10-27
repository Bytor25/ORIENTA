from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class Measurement(BaseModel):
    """Normalized sensor reading.

    Known variables are first-class fields. Provider-specific or future sensor
    values can be added to ``extra_variables`` without changing the API shape.
    """

    model_config = ConfigDict(extra="forbid")

    station_id: str
    timestamp: datetime
    temperature: float | None = None
    humidity: float | None = None
    co2: float | None = None
    pm25: float | None = None
    pm10: float | None = None
    extra_variables: dict[str, float | str | bool | None] = Field(default_factory=dict)


class HistoricalRange(BaseModel):
    range: Annotated[str, Field(pattern=r"^(24h|7d|30d)$")]
