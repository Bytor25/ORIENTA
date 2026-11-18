"""Generación de archivos CSV y JSON (F3.3, V-05). Pública: sin sesión, con límite por IP y captcha."""

import uuid
from datetime import date, datetime

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.api.deps import DownloadServiceDep, SettingsDep
from app.downloads.repository import ACTIVE_STATES, GENERATED, DownloadRecord
from app.downloads.service import GoneError

router = APIRouter(prefix="/public/downloads", tags=["downloads"])


class DownloadIn(BaseModel):
    format: str = Field(default="", description="csv o json")
    stations: list[str] = Field(default_factory=list, description="Vacío = todas las visibles")
    sensors: list[str] = Field(default_factory=list, description="Vacío = todos")
    variables: list[str] = Field(default_factory=list, description="Vacío = todas")
    date_from: date | None = None
    date_to: date | None = None
    captcha_token: str | None = Field(default=None, max_length=4096)


class DownloadOut(BaseModel):
    id: uuid.UUID
    state: str = Field(description="Validating, Generating, Generated, Error o Canceled")
    progress: int = Field(description="0 a 100")
    format: str
    can_cancel: bool
    size_bytes: int | None = Field(description="Solo en Generated")
    filename: str | None = Field(description="Solo en Generated")
    expires_at: datetime | None
    expired: bool = Field(description="El archivo ya se eliminó: hay que generarlo de nuevo")
    error: str | None


class DownloadConfigOut(BaseModel):
    captcha_provider: str | None = Field(description="None si no hay captcha; turnstile si lo hay")
    captcha_site_key: str | None
    max_range_days: int
    max_rows: int
    retention_hours: int


def to_out(job: DownloadRecord) -> DownloadOut:
    generated = job.state == GENERATED
    return DownloadOut(
        id=job.id,
        state=job.state,
        progress=job.progress,
        format=job.format,
        can_cancel=job.state in ACTIVE_STATES,
        size_bytes=job.size_bytes if generated and job.path else None,
        filename=f"datos_idi-fr-05_{job.filters.date_from}_{job.filters.date_to}.{job.format}"
        if generated and job.path
        else None,
        expires_at=job.expires_at,
        expired=generated and not job.path,
        error=job.error,
    )


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("/config", response_model=DownloadConfigOut)
def config(settings: SettingsDep) -> DownloadConfigOut:
    """Lo que la pantalla necesita saber: si hay captcha y los límites vigentes."""
    turnstile = settings.captcha_backend == "turnstile"
    return DownloadConfigOut(
        captcha_provider="turnstile" if turnstile else None,
        captcha_site_key=settings.turnstile_site_key if turnstile else None,
        max_range_days=settings.downloads_max_range_days,
        max_rows=settings.downloads_max_rows,
        retention_hours=settings.downloads_retention_hours,
    )


@router.post("", response_model=DownloadOut, status_code=status.HTTP_202_ACCEPTED)
def create(body: DownloadIn, request: Request, service: DownloadServiceDep) -> DownloadOut:
    """Valida los filtros, el captcha y los límites; si todo está bien, inicia la generación."""
    job = service.create(
        client_ip(request),
        body.format,
        body.date_from,
        body.date_to,
        body.stations,
        body.sensors,
        body.variables,
        body.captcha_token,
    )
    return to_out(job)


@router.get("/{job_id}", response_model=DownloadOut)
def get_status(job_id: uuid.UUID, service: DownloadServiceDep) -> DownloadOut:
    """Estado y avance de la generación (se consulta cada pocos segundos)."""
    return to_out(service.get(job_id))


@router.post("/{job_id}/cancel", response_model=DownloadOut)
def cancel(job_id: uuid.UUID, service: DownloadServiceDep) -> DownloadOut:
    """Cancela una generación en estado Validating o Generating."""
    return to_out(service.cancel(job_id))


@router.get("/{job_id}/file")
def download(job_id: uuid.UUID, request: Request, service: DownloadServiceDep) -> FileResponse:
    """Descarga el archivo; solo cuando está en estado Generated."""
    try:
        path, name, media_type = service.file_for_download(job_id, client_ip(request))
    except GoneError as exc:
        raise HTTPException(status.HTTP_410_GONE, str(exc)) from exc
    return FileResponse(path, media_type=media_type, filename=name)
