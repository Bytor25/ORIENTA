"""Tareas de calibración en memoria (``PCAL-13``: no se guarda historial ni modelos).

Cada calibración corre en un hilo del servidor, con estados ``Queued → Training → Completed / Error /
Canceled`` (sección 2.8 de la descripción de la plataforma). Es el mismo desvío temporal que las
descargas (``ADR-0022``): cuando exista el *worker* con límite de memoria (``ADR-0010``, ``RNF-11``)
solo cambia quién ejecuta ``run``. Como el estado vive en el proceso:

- si el servidor se reinicia, las tareas y sus resultados se pierden;
- no sirve con varias réplicas de la API (cada una vería solo sus tareas).

Las tareas vencen a la hora de terminar y solo las ve quien las creó.
"""

from __future__ import annotations

import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import sqlalchemy as sa

from app.calibration.repository import SqlCalibrationRepository
from app.calibration.service import CalibrationAlignmentService
from app.calibration.trainer import CalibrationRequest, CalibrationResult, run
from app.core.exceptions import (
    AppBaseException,
    RateLimitedError,
    ResourceNotFoundError,
)

QUEUED, TRAINING, COMPLETED, ERROR, CANCELED = (
    "Queued",
    "Training",
    "Completed",
    "Error",
    "Canceled",
)
ACTIVE = (QUEUED, TRAINING)
RETENTION = timedelta(hours=1)
MAX_CONCURRENT = 2  # tareas activas en todo el servidor (memoria)


@dataclass
class Job:
    id: uuid.UUID
    owner: uuid.UUID
    request: CalibrationRequest
    created_at: datetime
    state: str = QUEUED
    progress: int = 0
    message: str = "En cola"
    error: str | None = None
    result: CalibrationResult | None = None
    finished_at: datetime | None = None
    cancel: threading.Event = field(default_factory=threading.Event)


class CalibrationJobs:
    def __init__(
        self,
        engine: sa.Engine,
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
        synchronous: bool = False,
    ) -> None:
        self._engine = engine
        self._now = now_fn
        self._sync = synchronous  # las pruebas esperan el resultado sin hilos
        self._jobs: dict[uuid.UUID, Job] = {}
        self._lock = threading.Lock()

    def _purge(self) -> None:
        cutoff = self._now() - RETENTION
        for job_id in [
            j.id for j in self._jobs.values() if j.finished_at and j.finished_at <= cutoff
        ]:
            del self._jobs[job_id]

    def start(self, owner: uuid.UUID, request: CalibrationRequest) -> Job:
        with self._lock:
            self._purge()
            active = [j for j in self._jobs.values() if j.state in ACTIVE]
            if any(j.owner == owner for j in active):
                raise RateLimitedError("Ya tiene una calibración en curso: espere o cancélela", 5)
            if len(active) >= MAX_CONCURRENT:
                raise RateLimitedError(
                    "Hay demasiadas calibraciones en curso; intente en unos minutos", 30
                )
            job = Job(uuid.uuid4(), owner, request, self._now())
            self._jobs[job.id] = job
        if self._sync:
            self._execute(job)
        else:
            threading.Thread(target=self._execute, args=(job,), daemon=True).start()
        return job

    def get(self, owner: uuid.UUID, job_id: uuid.UUID) -> Job:
        with self._lock:
            self._purge()
            job = self._jobs.get(job_id)
        if job is None or job.owner != owner:
            raise ResourceNotFoundError("La calibración no existe o ya venció")
        return job

    def cancel(self, owner: uuid.UUID, job_id: uuid.UUID) -> Job:
        job = self.get(owner, job_id)
        if job.state in ACTIVE:
            job.cancel.set()
        return job

    def _execute(self, job: Job) -> None:
        def progress(pct: int, message: str) -> None:
            job.state, job.progress, job.message = TRAINING, pct, message

        try:
            aligner = CalibrationAlignmentService(SqlCalibrationRepository(self._engine))
            result = run(job.request, aligner, progress, job.cancel.is_set)
            if result is None:
                job.state, job.message = CANCELED, "Cancelada"
            else:
                job.result = result
                job.state, job.progress, job.message = COMPLETED, 100, "Listo"
        except AppBaseException as exc:
            job.state, job.error, job.message = ERROR, exc.message, "Error"
        except Exception as exc:  # noqa: BLE001 - la tarea no debe matar el hilo sin dejar rastro
            job.state, job.error, job.message = ERROR, f"Falló la calibración: {exc}", "Error"
        finally:
            job.finished_at = self._now()
