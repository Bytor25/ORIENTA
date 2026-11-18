"""Modelos del catálogo de sensores."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class VariableInfo:
    """Una variable que mide un sensor, con su unidad y rango físico."""

    key: str
    name: str
    symbol: str
    unit: str
    minimum: (
        float | None
    )  # rango físico en ese sensor (o el de la variable si el sensor no lo define)
    maximum: float | None


@dataclass(frozen=True)
class SensorRecord:
    key: str
    short_name: str
    manufacturer: str | None
    model: str
    datasheet_url: str | None
    active: bool
    variables: tuple[VariableInfo, ...]
    station_count: int  # estaciones (no eliminadas) que lo tienen asignado


@dataclass(frozen=True)
class NewVariable:
    key: str
    unit: str
    name: str | None = None  # si la variable es nueva; por defecto, la clave
    symbol: str | None = None
    minimum: float | None = None
    maximum: float | None = None


@dataclass(frozen=True)
class NewSensor:
    short_name: str
    model: str
    variables: list[NewVariable]
    manufacturer: str | None = None
    datasheet_url: str | None = None
    key: str | None = None  # opcional; si no, se deduce del nombre corto


@dataclass(frozen=True)
class SensorChanges:
    short_name: str | None = None
    manufacturer: str | None = None
    model: str | None = None
    datasheet_url: str | None = None
    active: bool | None = None
    variables: list[NewVariable] = field(default_factory=list)  # agrega o actualiza el rango
    remove_variables: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class VariableSummary:
    key: str
    name: str
    symbol: str
    unit: str
