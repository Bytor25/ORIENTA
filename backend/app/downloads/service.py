"""Reglas de las descargas: validación, límites por IP, ciclo de vida y retención (F3.3).

Valores de los límites propuestos (``PA-46``): ver ``DownloadLimits``.
"""

from __future__ import annotations

import hashlib
import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from app.core.exceptions import (
    InvalidValidationError,
    RateLimitedError,
    ResourceConflictError,
    ResourceNotFoundError,
)
from app.downloads.captcha import Captcha
from app.downloads.generator import FileGenerator
from app.downloads.repository import (
    ACTIVE_STATES,
    ERROR,
    GENERATED,
    DownloadFilters,
    DownloadRecord,
    SqlDownloadRepository,
)

FORMATS = ("csv", "json")
MEDIA_TYPES = {"csv": "text/csv; charset=utf-8", "json": "application/json"}
MAX_CODES = 100


class GoneError(Exception):
    """El archivo ya no existe (venció o se generó otro): responde 410."""


@dataclass(frozen=True)
class DownloadLimits:
    max_range_days: int = 730
    max_rows: int = 1_000_000
    max_requests_per_hour: int = 5
    max_downloads_per_hour: int = 20
    retention: timedelta = timedelta(hours=12)  # RN-40


def ip_key(ip: str | None) -> str:
    """Identifica a la persona por su IP (``PA-46``: es lo único que hay sin cuentas). Solo el hash."""
    return hashlib.sha256((ip or "desconocida").encode("utf-8")).hexdigest()


def _fields(**problems: str) -> dict:
    return {"fields": problems}


def _start_thread(task: Callable[[], None]) -> None:
    threading.Thread(target=task, daemon=True, name="descarga").start()


class DownloadService:
    def __init__(
        self,
        repo: SqlDownloadRepository,
        generator: FileGenerator,
        files_dir: Path,
        captcha: Captcha,
        limits: DownloadLimits = DownloadLimits(),
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
        launcher: Callable[[Callable[[], None]], None] = _start_thread,
    ) -> None:
        self._repo, self._generator, self._dir = repo, generator, files_dir
        self._captcha, self._limits, self._now, self._launch = captcha, limits, now_fn, launcher

    # -- crear ---------------------------------------------------------------------------------

    def create(
        self,
        ip: str | None,
        format: str,
        date_from: date | None,
        date_to: date | None,
        stations: list[str],
        sensors: list[str],
        variables: list[str],
        captcha_token: str | None,
    ) -> DownloadRecord:
        filters = self._validate(format, date_from, date_to, stations, sensors, variables)
        if not self._captcha.verify(captcha_token, ip):
            raise InvalidValidationError(
                "No se pudo verificar que usted no es un robot",
                _fields(captcha_token="Resuelva la verificación"),
            )
        key = ip_key(ip)
        self._enforce_rate(
            "generar",
            key,
            self._limits.max_requests_per_hour,
            "Superó el límite de archivos por hora",
        )
        if self._repo.active_for(key):
            raise ResourceConflictError(
                "Ya tiene un archivo en generación: espere a que termine o cancélelo"
            )
        self._repo.record_access("generar", key, self._now())

        total = self._repo.count(filters)
        if total == 0:
            raise InvalidValidationError(
                "No hay datos para esos filtros", _fields(filters="No hay datos para esos filtros")
            )
        if total > self._limits.max_rows:
            raise InvalidValidationError(
                f"El archivo tendría {total:,} registros y el máximo es {self._limits.max_rows:,}. "
                "Reduzca el rango de fechas o elija menos estaciones o variables.".replace(
                    ",", "."
                ),
                _fields(filters="Demasiados registros"),
            )
        self._delete_previous_files(
            key
        )  # solo se conserva el último archivo de cada persona (RN-40)
        job = self._repo.create(key, filters, total, self._now())
        self._launch(lambda: self._generator.run(job.id))
        return self._repo.get(job.id) or job  # estado más reciente (puede haber avanzado)

    def _validate(self, fmt, date_from, date_to, stations, sensors, variables) -> DownloadFilters:
        problems: dict[str, str] = {}
        if fmt not in FORMATS:
            problems["format"] = "Elija CSV o JSON"
        if date_from is None:
            problems["date_from"] = "Indique la fecha inicial"
        if date_to is None:
            problems["date_to"] = "Indique la fecha final"
        if date_from and date_to:
            if date_from > date_to:
                problems["date_from"] = "La fecha inicial no puede ser posterior a la final"
            elif (date_to - date_from).days + 1 > self._limits.max_range_days:
                problems["date_to"] = f"El rango máximo es de {self._limits.max_range_days} días"
        clean = lambda values: tuple(dict.fromkeys(v.strip() for v in values if v and v.strip()))  # noqa: E731
        stations, sensors, variables = clean(stations), clean(sensors), clean(variables)
        for name, values in (
            ("stations", stations),
            ("sensors", sensors),
            ("variables", variables),
        ):
            if len(values) > MAX_CODES:
                problems[name] = "Demasiados elementos"
        if problems:
            raise InvalidValidationError("Revise los filtros", _fields(**problems))
        filters = DownloadFilters(fmt, date_from, date_to, stations, sensors, variables)  # type: ignore[arg-type]
        unknown = self._repo.unknown_codes(filters)
        for name, found in (
            ("stations", unknown.stations),
            ("sensors", unknown.sensors),
            ("variables", unknown.variables),
        ):
            if found:
                problems[name] = "No disponibles: " + ", ".join(found)
        if problems:
            raise InvalidValidationError("Revise los filtros", _fields(**problems))
        return filters

    def _enforce_rate(self, kind: str, key: str, maximum: int, message: str) -> None:
        now = self._now()
        recent = self._repo.accesses_since(kind, key, now - timedelta(hours=1))
        if len(recent) >= maximum:
            wait = max(1, int((recent[0] + timedelta(hours=1) - now).total_seconds()) + 1)
            raise RateLimitedError(
                f"{message}. Intente de nuevo en {max(1, -(-wait // 60))} minuto(s).", wait
            )

    # -- consultar, cancelar y descargar --------------------------------------------------------

    def get(self, job_id: uuid.UUID) -> DownloadRecord:
        self.purge_expired()
        job = self._repo.get(job_id)
        if job is None:
            raise ResourceNotFoundError("No existe esa generación")
        return job

    def cancel(self, job_id: uuid.UUID) -> DownloadRecord:
        job = self.get(job_id)
        if job.state not in ACTIVE_STATES:  # RF-43: solo en Validando o Generando
            raise ResourceConflictError("Solo se puede cancelar mientras se valida o se genera")
        self._repo.request_cancel(job_id, self._now())
        return self._repo.get(job_id)  # type: ignore[return-value]

    def file_for_download(self, job_id: uuid.UUID, ip: str | None) -> tuple[Path, str, str]:
        job = self.get(job_id)
        if job.state != GENERATED:  # RF-44: solo en estado Generado
            raise ResourceConflictError("El archivo todavía no está listo")
        if not job.path or not Path(job.path).exists():
            raise GoneError("El archivo ya no está disponible: genere uno nuevo")
        path = Path(job.path).resolve()
        if self._dir.resolve() not in path.parents:  # nunca servir fuera de la carpeta de descargas
            raise GoneError("El archivo ya no está disponible: genere uno nuevo")
        key = ip_key(ip)
        self._enforce_rate(
            "descargar",
            key,
            self._limits.max_downloads_per_hour,
            "Superó el límite de descargas por hora",
        )
        self._repo.record_access("descargar", key, self._now())
        name = f"datos_idi-fr-05_{job.filters.date_from}_{job.filters.date_to}.{job.format}"
        return path, name, MEDIA_TYPES[job.format]

    # -- retención ------------------------------------------------------------------------------------

    def _delete_file(self, job: DownloadRecord) -> None:
        if job.path:
            Path(job.path).unlink(missing_ok=True)
        self._repo.update(job.id, self._now(), path=None)

    def _delete_previous_files(self, key: str) -> None:
        for old in self._repo.files_of(key):
            self._delete_file(old)

    def purge_expired(self) -> int:
        """Elimina los archivos de más de 12 horas (RF-48) y los registros de uso viejos."""
        now = self._now()
        expired = self._repo.expired_files(now)
        for job in expired:
            self._delete_file(job)
        self._repo.purge_accesses(now - timedelta(hours=2))
        # Archivos huérfanos (sin tarea que los reclame, por ejemplo de un fallo a medias) con más de 12 horas.
        if self._dir.exists():
            known = self._repo.known_file_names()
            for f in self._dir.iterdir():
                age = now - datetime.fromtimestamp(f.stat().st_mtime, UTC)
                if f.is_file() and f.name not in known and age > self._limits.retention:
                    f.unlink(missing_ok=True)
        return len(expired)

    def fail_interrupted(self) -> int:
        """Al arrancar: lo que quedó generándose cuando se cayó el servidor no puede continuar."""
        jobs = self._repo.interrupted()
        for job in jobs:
            Path(self._dir / f"{job.id}.part").unlink(missing_ok=True)
            self._repo.update(
                job.id,
                self._now(),
                state=ERROR,
                error="Se interrumpió porque el servidor se reinició. Genere el archivo de nuevo.",
            )
        return len(jobs)
