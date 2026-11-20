"""Respuestas de la consulta pública (sin sesión). No incluyen datos de administración."""

from datetime import datetime

from pydantic import BaseModel, Field


class PublicValueOut(BaseModel):
    variable: str
    name: str
    symbol: str
    unit: str
    value: float
    time: datetime


class PublicSensorOut(BaseModel):
    key: str
    name: str
    state: str = Field(description="Ok, Warning u Offline")
    last_data_at: datetime | None
    values: list[PublicValueOut] = []


class PublicAlertOut(BaseModel):
    sensor: str
    variable: str
    level: str = Field(description="Warning o Critical")


class PublicStationOut(BaseModel):
    code: str
    name: str
    description: str | None
    address: str | None
    latitude: float | None
    longitude: float | None
    state: str = Field(description="NoData, Active, Warning, Error o Inactive")
    alert_level: str = Field(description="Ninguno, Warning o Critical")
    last_message_at: datetime | None
    sensors: list[PublicSensorOut]
    alerts: list[PublicAlertOut]


class HiddenStationOut(PublicStationOut):
    """Estación oculta para el listado del administrador: lleva el ``id`` para sus botones."""

    id: int


class SeriesPointOut(BaseModel):
    time: datetime
    average: float
    minimum: float
    maximum: float
    count: int


class StationSeriesOut(BaseModel):
    station_code: str
    station_name: str
    points: list[SeriesPointOut]


class SeriesOut(BaseModel):
    sensor: str
    variable: str
    variable_name: str | None
    unit: str | None
    range: str
    interval_seconds: int
    series: list[StationSeriesOut]


class ReadingOut(BaseModel):
    time: datetime
    station_code: str
    station_name: str
    sensor: str
    variable: str
    variable_name: str
    unit: str
    value: float
    corrected: bool


class PublicVariableOut(BaseModel):
    key: str
    name: str
    symbol: str
    unit: str


class PublicSensorCatalogOut(BaseModel):
    key: str
    name: str
    variables: list[PublicVariableOut]
