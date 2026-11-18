"""Alertas del administrador (V-16 y V-17). La marca de vista es individual (``RN-09``)."""

from datetime import datetime

from fastapi import APIRouter, Query

from app.alerts.repository import AlertFilters, AlertRecord
from app.api.deps import AdminDep, AlertServiceDep
from app.schemas.admin import (
    AdminRef,
    AlertDetailOut,
    AlertListOut,
    AlertOut,
    SeenIn,
    StationRef,
    UnseenCountOut,
)

router = APIRouter(prefix="/admin/alerts", tags=["admin"])


def to_out(a: AlertRecord) -> AlertOut:
    return AlertOut(
        id=a.id,
        type=a.type,
        state=a.state,
        station=StationRef(
            id=a.station_id, code=a.station_code, name=a.station_name, deleted=a.station_deleted
        )
        if a.station_id is not None and a.station_code is not None
        else None,
        sensor=a.sensor,
        variable=a.variable,
        administrator=AdminRef(id=a.administrator_id, name=a.administrator_name)
        if a.administrator_id
        else None,
        opened_at=a.opened_at,
        closed_at=a.closed_at,
        description=a.description,
        seen=a.seen,
    )


@router.get("", response_model=AlertListOut)
def list_alerts(
    admin: AdminDep,
    service: AlertServiceDep,
    station_id: int | None = None,
    state: list[str] = Query(default=[], description="Warning, Critical o Informative (repetible)"),
    seen: bool | None = Query(default=None, description="true = vistas por mí; false = sin ver"),
    date_from: datetime | None = Query(default=None, alias="from"),
    date_to: datetime | None = Query(default=None, alias="to"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> AlertListOut:
    """De la más reciente a la más antigua (V-16)."""
    page = service.list_alerts(
        admin, AlertFilters(station_id, tuple(state), seen, date_from, date_to), limit, offset
    )
    return AlertListOut(
        items=[to_out(a) for a in page.items],
        total=page.total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/unseen-count", response_model=UnseenCountOut)
def unseen_count(admin: AdminDep, service: AlertServiceDep) -> UnseenCountOut:
    """Alertas que **yo** no he visto: el contador de la barra lateral (RF-157)."""
    return UnseenCountOut(count=service.unseen_count(admin))


@router.get("/{alert_id}", response_model=AlertDetailOut)
def alert_detail(alert_id: int, admin: AdminDep, service: AlertServiceDep) -> AlertDetailOut:
    """Detalle (V-17). Abrirlo la marca como vista para mí (RF-161)."""
    detail = service.detail(admin, alert_id)
    return AlertDetailOut(
        **to_out(detail.alert).model_dump(),
        evidence_table=detail.evidence_table,
        extra=detail.extra,
    )


@router.put("/{alert_id}/seen", response_model=SeenIn)
def set_seen(alert_id: int, body: SeenIn, admin: AdminDep, service: AlertServiceDep) -> SeenIn:
    """Marca como vista o como no vista, solo para mí (RF-155)."""
    return SeenIn(seen=service.set_seen(admin, alert_id, body.seen))
