"""Esquemas de la API de administración."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.ingestion.models import StationState


class LoginRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=256)


class AdminOut(BaseModel):
    name: str
    email: str
    role: str = "admin"


class ChangePasswordIn(BaseModel):
    current_password: str = Field(default="", max_length=256)
    new_password: str = Field(default="", max_length=256)


class ForgotPasswordIn(BaseModel):
    email: str = Field(default="", max_length=254)


class ResetPasswordIn(BaseModel):
    token: str = Field(default="", max_length=200)
    new_password: str = Field(default="", max_length=256)


class ProfileIn(BaseModel):
    name: str = Field(default="", max_length=300)


class DeleteAccountIn(BaseModel):
    password: str = Field(default="", max_length=256)


class AdminListItemOut(BaseModel):
    id: UUID
    name: str
    email: str
    state: str
    created_at: datetime | None
    is_me: bool
    email_sent: bool | None = None  # solo al editar el correo de una cuenta pendiente


class UpdateAdminIn(BaseModel):
    name: str = Field(default="", max_length=300)
    email: str = Field(default="", max_length=254)


class RegisterAdminIn(BaseModel):
    """Solo nombre y correo (RF-120): la contraseña la define el nuevo administrador (V-36)."""

    name: str = Field(default="", max_length=300)
    email: str = Field(default="", max_length=254)


class RegisteredAdminOut(BaseModel):
    name: str
    email: str
    email_sent: bool


class ActivationCheckOut(BaseModel):
    valid: bool
    name: str | None = None
    email: str | None = None


class ActivateIn(BaseModel):
    token: str = Field(default="", max_length=200)
    new_password: str = Field(default="", max_length=256)


class ResendActivationOut(BaseModel):
    email_sent: bool


class StationOut(BaseModel):
    id: int
    code: str
    name: str
    description: str | None
    address: str | None
    latitude: float | None
    longitude: float | None
    state: StationState
    alert_level: str = Field(
        default="Ninguno",
        description="Nivel de alerta de sus variables: Ninguno, Warning o Critical (color del mapa)",
    )
    action_label: str | None = Field(
        description="Etiqueta del botón de estado: Deshabilitar, Habilitar o Mostrar (RF-64)"
    )
    version: int
    sensors: list[str]
    created_at: datetime | None
    last_message_at: datetime | None


class AdminRefOut(BaseModel):
    id: UUID
    name: str | None = Field(description="None: la vista muestra 'Usuario no disponible' (PA-40)")


class DeletedStationOut(BaseModel):
    id: int
    code: str
    name: str
    address: str | None
    deleted_at: datetime | None
    deleted_by: AdminRefOut | None = Field(
        description="Quien la eliminó; el nombre es nulo si la cuenta se anonimizó"
    )
    reason: str | None


class CredentialsOut(BaseModel):
    username: str
    password: str = Field(description="Se muestra una sola vez (RN-28)")
    topic: str
    broker_synced: bool = Field(
        description="False mientras no exista la integración con el bróker: la estación aún no puede publicar"
    )


class CreatedStationOut(BaseModel):
    station: StationOut
    credentials: CredentialsOut


class CreateStationIn(BaseModel):
    # Todo opcional a nivel de esquema: el servicio valida y devuelve un error por campo.
    name: str = ""
    description: str | None = None
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    sensors: list[str] = Field(default_factory=list)
    code: str | None = None
    network: str = "wifi"


class UpdateStationIn(BaseModel):
    version: int = Field(
        description="Versión que el administrador estaba viendo (control de edición simultánea)"
    )
    name: str | None = None
    description: str | None = None
    address: str | None = None
    latitude: float | None = None
    longitude: float | None = None


class DisableIn(BaseModel):
    hide: bool = Field(default=False, description="Ocultar la estación del mapa al deshabilitarla")


class DeleteIn(BaseModel):
    reason: str = ""
    password: str = ""


class RegenerateIn(BaseModel):
    password: str = ""


class PlaceOut(BaseModel):
    latitude: float
    longitude: float
    address: str


# -- catálogo de sensores (V-25) y asignación (V-26) ---------------------------------------


class VariableIn(BaseModel):
    key: str = Field(description="Clave de la variable en el mensaje MQTT, por ejemplo pm25")
    unit: str = ""
    name: str | None = Field(default=None, description="Solo si la variable es nueva")
    symbol: str | None = None
    minimum: float | None = Field(default=None, description="Rango físico mínimo en este sensor")
    maximum: float | None = Field(default=None, description="Rango físico máximo en este sensor")


class VariableInfoOut(BaseModel):
    key: str
    name: str
    symbol: str
    unit: str
    minimum: float | None
    maximum: float | None


class SensorOut(BaseModel):
    key: str
    short_name: str
    manufacturer: str | None
    model: str
    datasheet_url: str | None
    active: bool
    variables: list[VariableInfoOut]
    station_count: int


class SensorCreateIn(BaseModel):
    short_name: str = ""
    model: str = ""
    manufacturer: str | None = None
    datasheet_url: str | None = None
    key: str | None = Field(default=None, description="Opcional; si no, se deduce del nombre corto")
    variables: list[VariableIn] = Field(default_factory=list)


class SensorUpdateIn(BaseModel):
    short_name: str | None = None
    model: str | None = None
    manufacturer: str | None = None
    datasheet_url: str | None = None
    active: bool | None = None
    variables: list[VariableIn] = Field(
        default_factory=list, description="Agrega variables o actualiza su rango"
    )
    remove_variables: list[str] = Field(default_factory=list)


class VariableSummaryOut(BaseModel):
    key: str
    name: str
    symbol: str
    unit: str


class AssignSensorsIn(BaseModel):
    sensors: list[str] = Field(default_factory=list)


# -- formatos del mensaje MQTT (V-27) ------------------------------------------------------------


class FormatCreateIn(BaseModel):
    name: str = ""
    description: str | None = None
    definition: dict[str, Any] = Field(
        default_factory=dict, description="Ver app.formats.definition"
    )


class FormatVersionIn(BaseModel):
    definition: dict[str, Any] = Field(default_factory=dict)


class FormatOut(BaseModel):
    id: int
    name: str
    description: str | None
    version: int = Field(description="Número de la versión vigente")
    definition: dict[str, Any]
    stations: list[str] = Field(description="Códigos de las estaciones que lo usan")
    created_at: datetime


class FormatVersionOut(BaseModel):
    number: int
    valid_from: datetime
    created_by: UUID | None
    active: bool
    definition: dict[str, Any]


class FormatTestIn(BaseModel):
    sample: str | dict[str, Any] = Field(description="Mensaje de ejemplo: texto JSON u objeto")
    definition: dict[str, Any] | None = Field(
        default=None, description="Formato a probar sin guardarlo"
    )
    format_id: int | None = Field(default=None, description="O el de un formato ya guardado")
    station_code: str | None = None


class AssignFormatIn(BaseModel):
    format_id: int | None = Field(
        default=None, description="null = volver al formato base del contrato"
    )


# -- alertas (V-16, V-17) -------------------------------------------------------------------------


class StationRef(BaseModel):
    id: int
    code: str
    name: str
    deleted: bool = Field(description="True si la estación fue eliminada: el enlace lleva a V-18")


class AdminRef(BaseModel):
    id: UUID
    name: str | None = Field(
        description="None si la cuenta se anonimizó: la vista muestra 'Usuario no disponible'"
    )


class AlertOut(BaseModel):
    id: int
    type: str
    state: str = Field(description="Warning, Critical o Informative")
    station: StationRef | None
    sensor: str | None
    variable: str | None
    administrator: AdminRef | None = Field(description="Usuario involucrado, si aplica")
    opened_at: datetime
    closed_at: datetime | None = Field(description="None mientras el episodio sigue abierto")
    description: str
    seen: bool = Field(description="Vista por el administrador actual (la marca es individual)")


class AlertListOut(BaseModel):
    items: list[AlertOut]
    total: int
    limit: int
    offset: int


class AlertDetailOut(AlertOut):
    evidence_table: list[dict[str, Any]] | None = Field(
        description="Últimos 10 registros al generar la alerta; solo en Warning y Critical"
    )
    extra: dict[str, Any] | None = Field(description="Información adicional de las Informative")


class UnseenCountOut(BaseModel):
    count: int


class SeenIn(BaseModel):
    seen: bool = True


# -- configuración (V-15) ---------------------------------------------------------------------------


class ThresholdIn(BaseModel):
    warning: float | None = None
    critical: float | None = None


class ThresholdOverrideOut(BaseModel):
    station_id: int
    station_code: str
    warning: float
    critical: float


class ThresholdOut(BaseModel):
    variable: str
    name: str
    unit: str
    warning: float | None
    critical: float | None
    overrides: list[ThresholdOverrideOut]


class SettingOut(BaseModel):
    key: str
    label: str
    value: int
    default: int
    minimum: int
    maximum: int


class SettingsIn(BaseModel):
    values: dict[str, int] = Field(default_factory=dict)
