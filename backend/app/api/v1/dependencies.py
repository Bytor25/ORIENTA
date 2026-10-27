from typing import Annotated

from fastapi import Depends

from app.providers.base_provider import SensorDataProvider
from app.providers.factory import get_provider

ProviderDependency = Annotated[SensorDataProvider, Depends(get_provider)]
