from fastapi import APIRouter

from app.api.v1.dependencies import ProviderDependency
from app.schemas.dashboard import DashboardSummary
from app.services.statistics_service import StatisticsService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
async def dashboard_summary(provider: ProviderDependency) -> DashboardSummary:
    return await StatisticsService(provider).dashboard_summary()
