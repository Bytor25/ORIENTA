from fastapi import APIRouter

from app.api.v1 import (
    admin_account,
    admin_alerts,
    admin_calibration,
    admin_catalog,
    admin_config,
    admin_formats,
    admin_stations,
    alerts,
    auth,
    dashboard,
    downloads,
    public,
    stations,
)

api_router = APIRouter()
api_router.include_router(stations.router)
api_router.include_router(alerts.router)
api_router.include_router(dashboard.router)
api_router.include_router(public.router)
api_router.include_router(downloads.router)
api_router.include_router(auth.router)
api_router.include_router(admin_account.router)
api_router.include_router(admin_stations.router)
api_router.include_router(admin_catalog.admin_router)
api_router.include_router(admin_catalog.public_router)
api_router.include_router(admin_formats.router)
api_router.include_router(admin_alerts.router)
api_router.include_router(admin_calibration.router)
api_router.include_router(admin_config.router)
api_router.include_router(admin_config.public_router)
