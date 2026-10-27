from functools import lru_cache

from app.config.settings import get_settings
from app.providers.base_provider import SensorDataProvider
from app.providers.mock_provider import MockProvider
from app.providers.thingspeak_provider import ThingSpeakProvider
from app.providers.ubidots_provider import UbidotsProvider


@lru_cache
def get_provider() -> SensorDataProvider:
    providers = {
        "mock": MockProvider,
        "thingspeak": ThingSpeakProvider,
        "ubidots": UbidotsProvider,
    }
    provider_name = get_settings().data_provider.lower()
    if provider_name not in providers:
        raise ValueError(f"Unsupported DATA_PROVIDER: {provider_name}")
    return providers[provider_name]()
