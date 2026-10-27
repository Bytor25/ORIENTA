from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "API de Monitoreo Ambiental UCO"
    api_v1_prefix: str = "/api/v1"
    data_provider: str = "mock"
    cors_origins: str = (
        "http://localhost:3000,"
        "http://127.0.0.1:3000,"
        "http://192.168.56.1:3000"
    )
    thingspeak_channel_id: str = ""
    thingspeak_read_api_key: str = ""
    ubidots_token: str = ""
    ubidots_device_label: str = ""

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
