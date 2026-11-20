"""Calibración de sensores (Épica 4, V-30). Solo administradores. Nada se guarda: los resultados viven
en memoria un rato (``PCAL-13``) y el administrador descarga el modelo que elija (``PCAL-01``)."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Response, status
from pydantic import BaseModel, Field

from app.api.deps import AdminDep, CalibrationJobsDep
from app.calibration import export as exporter
from app.calibration.alignment import SeriesSpec
from app.calibration.jobs import ACTIVE, COMPLETED, Job
from app.calibration.models import MODELS
from app.calibration.split import DEFAULT_MIN_PAIRS, DEFAULT_TRAIN_FRACTION
from app.calibration.trainer import DEFAULT_SEED, CalibrationRequest, validate
from app.core.exceptions import InvalidValidationError, ResourceNotFoundError

router = APIRouter(prefix="/admin/calibration", tags=["calibration"])


class SeriesIn(BaseModel):
    station: str = Field(min_length=1, max_length=32, description="Código de la estación")
    sensor: str = Field(min_length=1, max_length=32)
    variable: str = Field(min_length=1, max_length=32)


class CalibrationIn(BaseModel):
    calibrate: SeriesIn
    reference: SeriesIn
    auxiliaries: list[SeriesIn] = Field(default_factory=list, max_length=8)
    models: list[str] = Field(min_length=1, max_length=len(MODELS))
    start: datetime
    end: datetime
    train_fraction: float = Field(default=DEFAULT_TRAIN_FRACTION, gt=0.1, lt=0.95)
    min_pairs: int = Field(default=DEFAULT_MIN_PAIRS, ge=30, le=100_000)
    include_corrected: bool = False


class ModelInfoOut(BaseModel):
    key: str
    label: str
    description: str
    export_format: str


class MetricsOut(BaseModel):
    n: int
    r2: float | None
    rmse: float
    mae: float
    bias: float
    slope: float | None


class ModelResultOut(BaseModel):
    key: str
    label: str
    error: str | None
    raw: MetricsOut | None
    calibrated: MetricsOut | None
    improved_r2: bool | None
    train_seconds: float | None
    predict_ms_per_1000: float | None
    model_bytes: int | None
    out_of_range_fraction: float | None
    points: list[tuple[float, float, float]] = Field(
        description="(referencia, crudo, calibrado) de una muestra del bloque de prueba"
    )
    export_format: str
    can_download: bool


class ResultOut(BaseModel):
    aligned_minutes: int
    train_minutes: int
    test_minutes: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    features: list[str]
    seed: int
    warnings: list[str]
    excluded_corrected: dict[str, int]
    models: list[ModelResultOut]


class RunOut(BaseModel):
    id: uuid.UUID
    state: str = Field(description="Queued, Training, Completed, Error o Canceled")
    progress: int
    message: str
    can_cancel: bool
    error: str | None
    created_at: datetime
    result: ResultOut | None


def _metrics(m) -> MetricsOut:
    return MetricsOut(n=m.n, r2=m.r2, rmse=m.rmse, mae=m.mae, bias=m.bias, slope=m.slope)


def _run_out(job: Job) -> RunOut:
    result = None
    if job.result is not None:
        r = job.result
        result = ResultOut(
            aligned_minutes=r.aligned_minutes,
            train_minutes=r.train_minutes,
            test_minutes=r.test_minutes,
            train_start=r.train_start,
            train_end=r.train_end,
            test_start=r.test_start,
            test_end=r.test_end,
            features=r.features,
            seed=r.seed,
            warnings=r.warnings,
            excluded_corrected=r.excluded_corrected,
            models=[
                ModelResultOut(
                    key=m.key,
                    label=m.label,
                    error=m.error,
                    raw=_metrics(m.metrics.raw) if m.metrics else None,
                    calibrated=_metrics(m.metrics.calibrated) if m.metrics else None,
                    improved_r2=m.metrics.improved_r2 if m.metrics else None,
                    train_seconds=m.train_seconds,
                    predict_ms_per_1000=m.predict_ms_per_1000,
                    model_bytes=m.model_bytes,
                    out_of_range_fraction=m.out_of_range,
                    points=m.points,
                    export_format=MODELS[m.key].export,
                    can_download=m.pipeline is not None,
                )
                for m in r.results
            ],
        )
    return RunOut(
        id=job.id,
        state=job.state,
        progress=job.progress,
        message=job.message,
        can_cancel=job.state in ACTIVE,
        error=job.error,
        created_at=job.created_at,
        result=result,
    )


def _spec(label: str, s: SeriesIn) -> SeriesSpec:
    return SeriesSpec(label, s.station, s.sensor, s.variable)


@router.get("/models", response_model=list[ModelInfoOut])
def list_models(admin: AdminDep) -> list[ModelInfoOut]:
    """Modelos disponibles (todos de regresión)."""
    return [
        ModelInfoOut(key=m.key, label=m.label, description=m.description, export_format=m.export)
        for m in MODELS.values()
    ]


@router.post("/runs", response_model=RunOut, status_code=status.HTTP_202_ACCEPTED)
def start_run(body: CalibrationIn, admin: AdminDep, jobs: CalibrationJobsDep) -> RunOut:
    """Inicia una calibración; se consulta con ``GET /runs/{id}``. Una sola activa por administrador."""
    request = CalibrationRequest(
        calibrate=_spec("x", body.calibrate),
        reference=_spec("ref", body.reference),
        auxiliaries=[_spec(f"aux{i + 1}", a) for i, a in enumerate(body.auxiliaries)],
        models=body.models,
        start=body.start,
        end=body.end,
        train_fraction=body.train_fraction,
        min_pairs=body.min_pairs,
        include_corrected=body.include_corrected,
        seed=DEFAULT_SEED,
    )
    if body.start >= body.end:
        raise InvalidValidationError("El inicio del periodo debe ser anterior al final")
    validate(request)  # rechaza ya una selección inválida, sin esperar a la tarea
    return _run_out(jobs.start(admin.id, request))


@router.get("/runs/{run_id}", response_model=RunOut)
def get_run(run_id: uuid.UUID, admin: AdminDep, jobs: CalibrationJobsDep) -> RunOut:
    return _run_out(jobs.get(admin.id, run_id))


@router.post("/runs/{run_id}/cancel", response_model=RunOut)
def cancel_run(run_id: uuid.UUID, admin: AdminDep, jobs: CalibrationJobsDep) -> RunOut:
    return _run_out(jobs.cancel(admin.id, run_id))


@router.get("/runs/{run_id}/models/{key}/download")
def download_model(
    run_id: uuid.UUID, key: str, admin: AdminDep, jobs: CalibrationJobsDep
) -> Response:
    """Descarga el modelo elegido con sus metadatos (``PCAL-01``)."""
    job = jobs.get(admin.id, run_id)
    found = next((m for m in (job.result.results if job.result else []) if m.key == key), None)
    if job.state != COMPLETED or found is None or found.pipeline is None:
        raise ResourceNotFoundError("Ese modelo no está disponible para descargar")
    req = job.request
    exported = exporter.export_model(
        key,
        MODELS[key].export,
        found.pipeline,
        job.result.features,
        {
            "calibrate": req.calibrate.__dict__,
            "reference": req.reference.__dict__,
            "auxiliaries": [a.__dict__ for a in req.auxiliaries],
            "period": [req.start.isoformat(), req.end.isoformat()],
            "train_fraction": req.train_fraction,
            "seed": req.seed,
            "r2_calibrated": found.metrics.calibrated.r2 if found.metrics else None,
            "r2_raw": found.metrics.raw.r2 if found.metrics else None,
        },
    )
    return Response(
        exported.content,
        media_type=exported.media_type,
        headers={"Content-Disposition": f'attachment; filename="{exported.filename}"'},
    )
