from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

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

    # Base de datos (PostgreSQL con TimescaleDB). Vacía = ingesta en memoria, solo para desarrollo.
    database_url: SecretStr = SecretStr("")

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

    # Correo (PC-07 abierto). "log" = modo desarrollo: escribe el mensaje en el registro y no envía nada.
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

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
