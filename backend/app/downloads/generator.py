"""Escribe el archivo CSV o JSON de una descarga, por lotes y con cancelación (HU-3.3.1, HU-3.3.2).

Está separado del lanzador a propósito: hoy lo ejecuta un hilo del servidor, pero la misma función
puede correr en un *worker* aparte (ADR-0010, ``SPK-05``) sin cambios.
"""

from __future__ import annotations

import csv
import json
import logging
import os
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.downloads.repository import (
    CANCELED,
    COLOMBIA,
    ERROR,
    GENERATED,
    GENERATING,
    VALIDATING,
    DownloadRecord,
    ExportRow,
    SqlDownloadRepository,
)

log = logging.getLogger("downloads.generator")

CSV_HEADER = [
    "fecha_hora_utc",
    "fecha_hora_colombia",
    "estacion_id",
    "estacion_nombre",
    "sensor",
    "variable",
    "unidad",
    "valor",
    "corregida",
]


def _iso_utc(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _iso_colombia(moment: datetime) -> str:
    return moment.astimezone(COLOMBIA).strftime("%Y-%m-%dT%H:%M:%S-05:00")


def _row_dict(r: ExportRow) -> dict:
    return {
        "fecha_hora_utc": _iso_utc(r.time),
        "fecha_hora_colombia": _iso_colombia(r.time),
        "estacion_id": r.station_code,
        "estacion_nombre": r.station_name,
        "sensor": r.sensor,
        "variable": r.variable,
        "unidad": r.unit,
        "valor": r.value,
        "corregida": r.corrected,
    }


class FileGenerator:
    def __init__(
        self,
        repo: SqlDownloadRepository,
        files_dir: Path,
        citation: str,
        retention: timedelta,
        now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
        batch_size: int = 5000,
    ) -> None:
        self._repo, self._dir, self._citation = repo, files_dir, citation
        self._retention, self._now, self._batch = retention, now_fn, batch_size

    def run(self, job_id: uuid.UUID) -> None:
        job = self._repo.get(job_id)
        if job is None or job.state != VALIDATING:
            return
        self._repo.update(job_id, self._now(), state=GENERATING)
        part = self._dir / f"{job_id}.part"
        try:
            self._dir.mkdir(parents=True, exist_ok=True)
            final = self._dir / f"{job_id}.{job.format}"
            written, cancelled = self._write(job, part)
            if cancelled:
                part.unlink(missing_ok=True)
                self._repo.update(job_id, self._now(), state=CANCELED)
                return
            os.replace(part, final)
            now = self._now()
            self._repo.update(
                job_id,
                now,
                state=GENERATED,
                progress=100,
                rows_written=written,
                size_bytes=final.stat().st_size,
                path=str(final),
                expires_at=now + self._retention,
            )
        except Exception:  # noqa: BLE001 - cualquier fallo deja la tarea en Error sin archivo a medias
            log.exception("Falló la generación de la descarga %s", job_id)
            part.unlink(missing_ok=True)
            self._repo.update(
                job_id,
                self._now(),
                state=ERROR,
                error="No se pudo generar el archivo. Intente de nuevo.",
            )

    def _write(self, job: DownloadRecord, part: Path) -> tuple[int, bool]:
        total = max(job.rows_total or 0, 1)
        written = 0
        with part.open("w", encoding="utf-8", newline="") as handle:
            sink = (
                _CsvSink(handle, self._citation)
                if job.format == "csv"
                else _JsonSink(handle, self._citation, job, self._now())
            )
            sink.start()
            for batch in self._repo.batches(job.filters, self._batch):
                sink.rows(batch)
                written += len(batch)
                current = self._repo.get(job.id)
                if current is None or current.cancel_requested:
                    return written, True
                self._repo.update(
                    job.id,
                    self._now(),
                    rows_written=written,
                    progress=min(99, written * 100 // total),
                )
            sink.finish()
        return written, False


class _CsvSink:
    """CSV con la cita en líneas que empiezan con ``#`` antes del encabezado (UTF-8 sin BOM)."""

    def __init__(self, handle, citation: str) -> None:
        self._h, self._citation = handle, citation
        self._w = csv.writer(handle, lineterminator="\r\n")

    def start(self) -> None:
        for line in self._citation.splitlines() or [""]:
            self._h.write(f"# {line}\r\n")
        self._w.writerow(CSV_HEADER)

    def rows(self, batch: list[ExportRow]) -> None:
        for r in batch:
            d = _row_dict(r)
            self._w.writerow([d[c] for c in CSV_HEADER])

    def finish(self) -> None:
        pass


class _JsonSink:
    """JSON con la cita y los filtros al inicio; los registros se escriben en streaming."""

    def __init__(self, handle, citation: str, job: DownloadRecord, generated_at: datetime) -> None:
        self._h, self._citation, self._job, self._at = handle, citation, job, generated_at
        self._first = True

    def start(self) -> None:
        head = {
            "cita": self._citation,
            "generado_en": _iso_utc(self._at),
            "filtros": self._job.filters.to_json(),
        }
        self._h.write(json.dumps(head, ensure_ascii=False)[:-1] + ', "registros": [')

    def rows(self, batch: list[ExportRow]) -> None:
        for r in batch:
            self._h.write(
                ("" if self._first else ",") + json.dumps(_row_dict(r), ensure_ascii=False)
            )
            self._first = False

    def finish(self) -> None:
        self._h.write("]}")
