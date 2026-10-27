from fastapi import APIRouter

from app.api.v1 import alerts, dashboard, stations

api_router = APIRouter()
api_router.include_router(stations.router)
api_router.include_router(alerts.router)
api_router.include_router(dashboard.router)
