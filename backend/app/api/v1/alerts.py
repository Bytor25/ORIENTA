from fastapi import APIRouter

from app.api.v1.dependencies import ProviderDependency
from app.schemas.alert import Alert

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[Alert])
async def list_alerts(provider: ProviderDependency) -> list[Alert]:
    return await provider.get_alerts()
