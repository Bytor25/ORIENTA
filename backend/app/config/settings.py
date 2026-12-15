from functools import lru_cache

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict
from sqlalchemy import URL

from app.config.infisical import fetch_secrets


class InfisicalSource(PydanticBaseSettingsSource):
    """Secretos de Infisical como fuente de configuración. Sin ``INFISICAL_CLIENT_ID`` no hace
    nada. Si está configurado y falla, la aplicación no arranca: seguir con los valores locales
    podría escribir en una base de datos equivocada."""

    def __init__(
        self, settings_cls: type[BaseSettings], *local: PydanticBaseSettingsSource
    ) -> None:
        super().__init__(settings_cls)
        self._local = local  # en orden de menor a mayor prioridad

    def get_field_value(self, field, field_name):  # exigido por la clase base; no se usa
        return None, field_name, False

    def __call__(self) -> dict[str, str]:
        boot: dict = {}
        for source in self._local:
            boot.update(source())
        if not boot.get("infisical_client_id"):
            return {}
        required = ("infisical_client_secret", "infisical_project_id", "infisical_environment")
        missing = [name.upper() for name in required if not boot.get(name)]
        if missing:
            raise ValueError(f"Falta configurar para Infisical: {', '.join(missing)}")
        secrets = fetch_secrets(
            host=boot.get("infisical_host", ""),
            client_id=boot["infisical_client_id"],
            client_secret=boot["infisical_client_secret"],
            project_id=boot["infisical_project_id"],
            environment=boot["infisical_environment"],
            secret_path=boot.get("infisical_secret_path", "/"),
        )
        # Solo los nombres que corresponden a un ajuste; los vacíos no pisan el valor local.
        return {
            name.lower(): value
            for name, value in secrets.items()
            if value
            and name.lower() in self.settings_cls.model_fields
            and not name.lower().startswith("infisical_")
        }


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", hide_input_in_errors=True
    )

    app_name: str = "API de ORIENTA"
    api_v1_prefix: str = "/api/v1"
    data_provider: str = "mock"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000,http://192.168.56.1:3000"
    thingspeak_channel_id: str = ""
    thingspeak_read_api_key: str = ""
    ubidots_token: str = ""
    ubidots_device_label: str = ""

    # Bróker MQTT (HU-2.1.2). Las credenciales van en el entorno, nunca en el código.
    mqtt_host: str = ""
    mqtt_port: int = 8883
    mqtt_username: str = ""
    mqtt_password: SecretStr = SecretStr("")
    mqtt_use_tls: bool = True
    mqtt_ca_file: str = ""
    mqtt_client_id: str = "idi-fr-05-ingestor"

    # Base de datos (PostgreSQL con TimescaleDB). Se define por partes (DB_HOST y compañía) o con
    # DATABASE_URL; si hay DB_HOST, las partes mandan. Todo vacío = ingesta en memoria (desarrollo).
    database_url: SecretStr = SecretStr("")
    db_host: str = ""
    db_port: int = 5432
    db_name: str = ""
    db_user: str = ""
    db_password: SecretStr = SecretStr("")
    db_sslmode: str = "require"  # disable para un PostgreSQL local sin TLS

    # Infisical (opcional). Estos valores van en el entorno o en .env, nunca en Infisical.
    infisical_client_id: str = ""
    infisical_client_secret: SecretStr = SecretStr("")
    infisical_project_id: str = ""
    infisical_environment: str = ""  # slug del ambiente: dev, staging o prod
    infisical_host: str = "https://app.infisical.com"  # región EU: https://eu.infisical.com
    infisical_secret_path: str = "/"  # noqa: S105 - es una carpeta, no una clave

    # Validación de lecturas (F2.2). Valores propuestos; ver contrato_mqtt.md.
    ingest_timestamp_tolerance_seconds: int = 300  # marca desajustada si difiere más de 5 min
    ingest_max_message_bytes: int = 4096
    ingest_max_silence_seconds: int = 600  # desconexión: 10 min sin mensajes (RN-34, V-15)
    ingest_monitor_interval_seconds: int = 30

    # Administración del bróker (credenciales de estaciones). "local" no se comunica con ningún
    # bróker (desarrollo); "dynsec" usa el plugin dynamic security de Mosquitto (ADR-0007, SPK-02).
    broker_admin: str = "local"
    broker_admin_host: str = ""
    broker_admin_port: int = 8883
    broker_admin_username: str = ""
    broker_admin_password: SecretStr = SecretStr("")
    broker_admin_use_tls: bool = True
    broker_admin_ca_file: str = ""
    broker_dynsec_publish_acl: str = "publishClientSend"  # verificar con la versión de Mosquitto

    # Sesión de administradores (valores propuestos; ver docs/arquitectura/f2_3_administracion_estaciones.md)
    session_cookie_name: str = "idi_session"
    session_cookie_secure: bool = (
        True  # solo HTTPS; ponga false únicamente en desarrollo local con http
    )
    session_ttl_hours: int = 12
    session_idle_minutes: int = 30
    # Límite de intentos de inicio de sesión (RQ-05). Valores propuestos, a validar.
    login_max_failures_account: int = 5
    login_max_failures_ip: int = 20
    login_window_minutes: int = 15
    login_max_lock_minutes: int = 30

    # Correo (ADR-0017). "log" = modo desarrollo: escribe el mensaje en el registro y no envía nada.
    email_backend: str = "log"  # log o smtp
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_from: str = ""
    public_base_url: str = "http://localhost:3000"  # para armar los enlaces de los correos
    # Recuperación de contraseña (PA-29): valores propuestos
    recovery_link_minutes: int = 30
    recovery_resend_wait_seconds: int = 60
    recovery_max_per_hour: int = 5
    activation_link_hours: int = 24  # enlace de activación de cuenta (V-36, PA-48)

    # Descarga de archivos (V-05). Límites propuestos: PA-46 sigue abierto.
    downloads_dir: str = "var/downloads"
    downloads_retention_hours: int = 12  # RN-40
    downloads_max_range_days: int = 730
    downloads_max_rows: int = 1_000_000
    downloads_max_requests_per_hour: int = 5
    downloads_max_downloads_per_hour: int = 20
    # PC-14: el texto definitivo de la cita y la licencia está pendiente del área legal.
    downloads_citation: str = (
        "Datos del macroproyecto IDI-FR-05, Universidad Católica de Oriente. "
        "[Texto de cita y licencia por definir: PC-14]. Datos indicativos de sensores de bajo costo."
    )
    # Captcha (PA-46): none = desactivado (desarrollo); turnstile = Cloudflare Turnstile.
    captcha_backend: str = "none"
    turnstile_secret: SecretStr = SecretStr("")
    turnstile_site_key: str = ""  # pública: la usa la pantalla para mostrar el captcha

    # Dirección <-> coordenadas (PA-45 sigue abierto: por defecto Nominatim de OpenStreetMap)
    geocoder_base_url: str = "https://nominatim.openstreetmap.org"
    geocoder_user_agent: str = "idi-fr-05-platform/0.1"

    # Monitoreo de errores con Sentry. Vacío = desactivado (pruebas y entornos sin DSN).
    sentry_dsn: str = ""
    sentry_environment: str = "development"
    # Muestreo de trazas: 1.0 en desarrollo; en producción conviene empezar bajo (0.1).
    sentry_traces_sample_rate: str = ""  # vacío = valor por entorno
    sentry_release: str = ""

    # Zona en la que se espera ubicar las estaciones (RQ-39); propuesta, ajustable
    area_lat_min: float = 5.9
    area_lat_max: float = 6.4
    area_lon_min: float = -75.7
    area_lon_max: float = -75.1

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls,
        init_settings,
        env_settings,
        dotenv_settings,
        file_secret_settings,
    ):
        # La primera fuente gana: Infisical está por encima del entorno y de .env.
        infisical = InfisicalSource(settings_cls, dotenv_settings, env_settings)
        return init_settings, infisical, env_settings, dotenv_settings, file_secret_settings

    @model_validator(mode="after")
    def _database_url_from_parts(self) -> "Settings":
        if not self.db_host:
            return self
        password = self.db_password.get_secret_value()
        parts = {"DB_NAME": self.db_name, "DB_USER": self.db_user, "DB_PASSWORD": password}
        missing = [name for name, value in parts.items() if not value]
        if missing:
            raise ValueError(f"Hay DB_HOST pero falta: {', '.join(missing)}")
        url = URL.create(
            "postgresql+psycopg",
            username=self.db_user,
            password=password,  # URL.create escapa los caracteres especiales
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
            query={"sslmode": self.db_sslmode} if self.db_sslmode else {},
        )
        self.database_url = SecretStr(url.render_as_string(hide_password=False))
        return self

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
