"""Arma el servicio de descargas a partir de los ajustes (lo usan la API y el mantenimiento al arrancar)."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

import sqlalchemy as sa

from app.config.settings import Settings
from app.downloads.captcha import Captcha, NoCaptcha, TurnstileCaptcha
from app.downloads.generator import FileGenerator
from app.downloads.repository import SqlDownloadRepository
from app.downloads.service import DownloadLimits, DownloadService

log = logging.getLogger("downloads.maintenance")


def build_captcha(settings: Settings) -> Captcha:
    if settings.captcha_backend == "turnstile":
        return TurnstileCaptcha(settings.turnstile_secret.get_secret_value())
    return NoCaptcha()


def build_download_service(
    engine: sa.Engine,
    settings: Settings,
    now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
    captcha: Captcha | None = None,
    launcher: Callable[[Callable[[], None]], None] | None = None,
) -> DownloadService:
    files_dir = Path(settings.downloads_dir)
    repo = SqlDownloadRepository(engine)
    limits = DownloadLimits(
        settings.downloads_max_range_days,
        settings.downloads_max_rows,
        settings.downloads_max_requests_per_hour,
        settings.downloads_max_downloads_per_hour,
        timedelta(hours=settings.downloads_retention_hours),
    )
    generator = FileGenerator(
        repo, files_dir, settings.downloads_citation, limits.retention, now_fn
    )
    kwargs = {"launcher": launcher} if launcher else {}
    return DownloadService(
        repo, generator, files_dir, captcha or build_captcha(settings), limits, now_fn, **kwargs
    )


def start_maintenance(service: DownloadService, every_seconds: float = 600.0) -> threading.Event:
    """Al arrancar marca como fallidas las generaciones interrumpidas y luego elimina los archivos
    vencidos cada 10 minutos (RF-48). Devuelve el evento que detiene el bucle."""
    stop = threading.Event()
    try:
        service.fail_interrupted()
    except Exception:  # noqa: BLE001 - el mantenimiento no debe impedir que la API arranque
        log.exception("No se pudo revisar las descargas interrumpidas")

    def loop() -> None:
        while not stop.wait(every_seconds):
            try:
                service.purge_expired()
            except Exception:  # noqa: BLE001
                log.exception("Falló la limpieza de archivos vencidos")

    threading.Thread(target=loop, daemon=True, name="limpieza-descargas").start()
    return stop
