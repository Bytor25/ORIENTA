"""Alinea las series que el administrador eligió para una calibración (HU-4.2.2)."""

from __future__ import annotations

from datetime import datetime

from app.calibration.alignment import AlignedData, SeriesSpec, align
from app.calibration.repository import SqlCalibrationRepository
from app.core.exceptions import InvalidValidationError

MAX_SERIES = (
    20  # límite razonable de variables en una calibración (referencia + a calibrar + auxiliares)
)


class CalibrationAlignmentService:
    def __init__(self, repo: SqlCalibrationRepository) -> None:
        self._repo = repo

    def align(
        self,
        specs: list[SeriesSpec],
        start: datetime,
        end: datetime,
        include_corrected: bool = False,
    ) -> AlignedData:
        """Alinea por minuto las series indicadas. Por defecto se **excluyen** las lecturas con marca de
        tiempo corregida (``RN-33``; propuesto, ``Q-17``) y se informa cuántas fueron."""
        if len(specs) < 2:
            raise InvalidValidationError("Se necesitan al menos dos series para alinear")
        if len(specs) > MAX_SERIES:
            raise InvalidValidationError(f"Demasiadas series (máximo {MAX_SERIES})")
        labels = [s.label for s in specs]
        if len(set(labels)) != len(labels):
            raise InvalidValidationError("Cada serie debe tener una etiqueta distinta")
        if start >= end:
            raise InvalidValidationError("El inicio del periodo debe ser anterior al final")

        series, excluded = {}, {}
        for spec in specs:
            series[spec.label], excluded[spec.label] = self._repo.minute_means(
                spec, start, end, include_corrected
            )
        return align(series, excluded, start, end)
