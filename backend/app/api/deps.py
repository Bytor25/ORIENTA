"""Dependencias de la API de administración: base de datos, servicios y control de rol."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Annotated

import sqlalchemy as sa
from fastapi import Depends, Header, HTTPException, Request, status

from app.alerts.repository import SqlAlertRepository
from app.alerts.service import AlertService
from app.auth.accounts import AccountService, RecoveryPolicy
from app.auth.attempts import LoginAttempts, LoginLimits
from app.auth.mail import EmailSender, LogEmailSender, SmtpEmailSender
from app.auth.service import AdminPrincipal, AuthService
from app.auth.store import AdminStore
from app.calibration.jobs import CalibrationJobs
from app.catalog.repository import SqlCatalogRepository
from app.catalog.service import CatalogService, SensorAssignmentService
from app.config.settings import Settings, get_settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.db.store import SqlStore, create_engine_from_url
from app.downloads.captcha import Captcha
from app.downloads.factory import build_captcha, build_download_service
from app.downloads.service import DownloadService
from app.formats.repository import SqlFormatRepository
from app.formats.service import FormatService
from app.public.repository import SqlPublicRepository
from app.public.service import PublicService
from app.stations.broker import BrokerAdmin, LocalBrokerAdmin
from app.stations.dynsec import DynsecBrokerAdmin, MqttDynsecTransport
from app.stations.geocoding import Geocoder, NominatimGeocoder
from app.stations.models import AreaBounds
from app.stations.repository import SqlStationRepository
from app.stations.service import StationAdminService
from app.system_config.repository import SqlConfigRepository
from app.system_config.service import ConfigService

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


@lru_cache
def _engine_for(url: str) -> sa.Engine:
    return create_engine_from_url(url)


def get_engine(settings: Annotated[Settings, Depends(get_settings)]) -> sa.Engine:
    url = settings.database_url.get_secret_value()
    if not url:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "La base de datos no está configurada (DB_HOST o DATABASE_URL)",
        )
    return _engine_for(url)


EngineDep = Annotated[sa.Engine, Depends(get_engine)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_login_attempts(engine: EngineDep, settings: SettingsDep) -> LoginAttempts:
    return LoginAttempts(
        engine,
        LoginLimits(
            settings.login_max_failures_account,
            settings.login_max_failures_ip,
            timedelta(minutes=settings.login_window_minutes),
            timedelta(minutes=settings.login_max_lock_minutes),
        ),
    )


AttemptsDep = Annotated[LoginAttempts, Depends(get_login_attempts)]


def get_auth_service(
    engine: EngineDep, settings: SettingsDep, attempts: AttemptsDep
) -> AuthService:
    return AuthService(
        AdminStore(engine),
        session_ttl=timedelta(hours=settings.session_ttl_hours),
        idle_timeout=timedelta(minutes=settings.session_idle_minutes),
        attempts=attempts,
    )


AuthDep = Annotated[AuthService, Depends(get_auth_service)]

_log_mailer = LogEmailSender()


def get_mailer(settings: Annotated[Settings, Depends(get_settings)]) -> EmailSender:
    if settings.email_backend == "smtp":
        if not settings.smtp_host or not settings.smtp_from:
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE, "SMTP_HOST y SMTP_FROM no están configurados"
            )
        return SmtpEmailSender(
            settings.smtp_host,
            settings.smtp_port,
            settings.smtp_username,
            settings.smtp_password.get_secret_value(),
            settings.smtp_from,
        )
    return _log_mailer


def get_account_service(
    engine: EngineDep,
    auth: AuthDep,
    settings: SettingsDep,
    mailer: Annotated[EmailSender, Depends(get_mailer)],
    attempts: AttemptsDep,
) -> AccountService:
    return AccountService(
        AdminStore(engine),
        auth,
        mailer,
        settings.public_base_url,
        RecoveryPolicy(
            timedelta(minutes=settings.recovery_link_minutes),
            timedelta(seconds=settings.recovery_resend_wait_seconds),
            settings.recovery_max_per_hour,
            timedelta(hours=settings.activation_link_hours),
        ),
        attempts=attempts,
    )


AccountDep = Annotated[AccountService, Depends(get_account_service)]


@lru_cache
def _dynsec_for(
    host: str, port: int, username: str, password: str, use_tls: bool, ca_file: str, acl: str
) -> BrokerAdmin:
    transport = MqttDynsecTransport(
        host, port, username, password, use_tls=use_tls, ca_file=ca_file or None
    )
    return DynsecBrokerAdmin(transport, publish_acl=acl)


def get_broker_admin(settings: Annotated[Settings, Depends(get_settings)]) -> BrokerAdmin:
    """``local`` (desarrollo, sin bróker) o ``dynsec`` (Mosquitto con dynamic security)."""
    if settings.broker_admin == "dynsec":
        if not settings.broker_admin_host:
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE, "BROKER_ADMIN_HOST no está configurado"
            )
        return _dynsec_for(
            settings.broker_admin_host,
            settings.broker_admin_port,
            settings.broker_admin_username,
            settings.broker_admin_password.get_secret_value(),
            settings.broker_admin_use_tls,
            settings.broker_admin_ca_file,
            settings.broker_dynsec_publish_acl,
        )
    return LocalBrokerAdmin()


@lru_cache
def _geocoder_for(base_url: str, user_agent: str) -> Geocoder:
    return NominatimGeocoder(base_url=base_url, user_agent=user_agent)


def get_geocoder(settings: SettingsDep) -> Geocoder:
    return _geocoder_for(settings.geocoder_base_url, settings.geocoder_user_agent)


GeocoderDep = Annotated[Geocoder, Depends(get_geocoder)]


def get_station_service(
    engine: EngineDep,
    auth: AuthDep,
    settings: SettingsDep,
    broker: Annotated[BrokerAdmin, Depends(get_broker_admin)],
) -> StationAdminService:
    return StationAdminService(
        SqlStationRepository(engine),
        broker,
        SqlStore(engine),
        auth,
        area=AreaBounds(
            settings.area_lat_min,
            settings.area_lat_max,
            settings.area_lon_min,
            settings.area_lon_max,
        ),
    )


StationServiceDep = Annotated[StationAdminService, Depends(get_station_service)]


def get_catalog_service(engine: EngineDep) -> CatalogService:
    return CatalogService(SqlCatalogRepository(engine))


CatalogServiceDep = Annotated[CatalogService, Depends(get_catalog_service)]


def get_assignment_service(engine: EngineDep) -> SensorAssignmentService:
    return SensorAssignmentService(
        SqlCatalogRepository(engine), SqlStationRepository(engine), SqlStore(engine)
    )


AssignmentServiceDep = Annotated[SensorAssignmentService, Depends(get_assignment_service)]


def get_format_service(engine: EngineDep) -> FormatService:
    return FormatService(
        SqlFormatRepository(engine), SqlCatalogRepository(engine), SqlStationRepository(engine)
    )


FormatServiceDep = Annotated[FormatService, Depends(get_format_service)]


def get_alert_service(engine: EngineDep) -> AlertService:
    return AlertService(SqlAlertRepository(engine))


AlertServiceDep = Annotated[AlertService, Depends(get_alert_service)]


def get_config_service(engine: EngineDep) -> ConfigService:
    return ConfigService(SqlConfigRepository(engine), SqlStationRepository(engine))


ConfigServiceDep = Annotated[ConfigService, Depends(get_config_service)]


def require_admin(
    request: Request,
    auth: AuthDep,
    settings: SettingsDep,
    x_requested_with: Annotated[
        str | None,
        Header(
            description="Obligatorio en las acciones que cambian datos (protección contra solicitudes "
            "falsificadas, CSRF). Escriba cualquier valor, por ejemplo: docs"
        ),
    ] = None,
) -> AdminPrincipal:
    """Exige una sesión de administrador en el servidor (RNF-03, RN-06, RQ-01).

    En las acciones que cambian datos exige además el encabezado ``X-Requested-With``: un
    formulario de otro sitio no puede enviarlo, lo que complementa ``SameSite`` contra solicitudes
    falsificadas (CSRF). Está declarado como parámetro para que aparezca en ``/docs``.
    """
    principal = auth.authenticate(request.cookies.get(settings.session_cookie_name))
    if principal is None:
        raise UnauthorizedError("Inicie sesión como administrador")
    if request.method not in SAFE_METHODS and not x_requested_with:
        raise ForbiddenError("Falta el encabezado X-Requested-With")
    return principal


AdminDep = Annotated[AdminPrincipal, Depends(require_admin)]


@lru_cache
def _calibration_jobs_for(engine: sa.Engine) -> CalibrationJobs:
    return CalibrationJobs(engine)


def get_calibration_jobs(engine: EngineDep) -> CalibrationJobs:
    """Un gestor de tareas por motor de base de datos (viven en memoria, ``PCAL-13``). Las pruebas lo
    reemplazan por uno síncrono."""
    return _calibration_jobs_for(engine)


CalibrationJobsDep = Annotated[CalibrationJobs, Depends(get_calibration_jobs)]


def get_clock():
    """Reloj de la consulta pública; las pruebas lo reemplazan por uno fijo."""
    return lambda: datetime.now(UTC)


def get_public_service(
    engine: EngineDep, clock: Annotated[object, Depends(get_clock)]
) -> PublicService:
    return PublicService(SqlPublicRepository(engine), clock)


PublicServiceDep = Annotated[PublicService, Depends(get_public_service)]


def get_captcha(settings: Annotated[Settings, Depends(get_settings)]) -> Captcha:
    return build_captcha(settings)


def get_download_launcher():
    """Cómo se ejecuta la generación. ``None`` = un hilo del servidor; las pruebas lo reemplazan."""
    return None


def get_download_service(
    engine: EngineDep,
    settings: SettingsDep,
    clock: Annotated[object, Depends(get_clock)],
    captcha: Annotated[Captcha, Depends(get_captcha)],
    launcher: Annotated[object, Depends(get_download_launcher)],
) -> DownloadService:
    return build_download_service(engine, settings, clock, captcha, launcher)  # type: ignore[arg-type]


DownloadServiceDep = Annotated[DownloadService, Depends(get_download_service)]
