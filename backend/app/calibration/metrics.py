"""Métricas de precisión de una calibración (HU-4.1.2, ``docs/arquitectura/calibracion_borrador_diseno.md`` §4).

Todas comparan los valores de un sensor (crudos o calibrados) con la **referencia**, que es la verdad:

- **R² contra la diagonal** g(x) = x: ``1 − SSres/SStot`` con los valores comparados directamente
  contra su referencia. **No** es el cuadrado de la correlación: un sensor que mide siempre la
  tercera parte del valor real tiene correlación 1 pero un R² muy negativo. Vale 1 solo si todos
  los puntos caen sobre la diagonal.
- **RMSE** y **MAE**: tamaño típico del error, en las unidades de la variable.
- **Sesgo medio**: ``media(estimado − referencia)``, con signo; positivo = sobrestima.
- **Pendiente**: de la recta de los valores del sensor (eje y) frente a la referencia (eje x). Un
  buen modelo suele quedar con pendiente menor que 1 (encogimiento hacia la media).

Sin dependencias externas: son sumas simples y las series son pequeñas.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from app.core.exceptions import InvalidValidationError


@dataclass(frozen=True)
class Metrics:
    n: int
    r2: float | None  # None si la referencia es constante (R² no está definido)
    rmse: float
    mae: float
    bias: float
    slope: float | None  # None si la referencia es constante


@dataclass(frozen=True)
class CalibrationMetrics:
    """Las métricas del sensor sin corregir y del corregido, sobre los mismos datos de prueba."""

    raw: Metrics
    calibrated: Metrics

    @property
    def improved_r2(self) -> bool | None:
        if self.raw.r2 is None or self.calibrated.r2 is None:
            return None
        return self.calibrated.r2 > self.raw.r2


def _check(reference: Sequence[float], estimated: Sequence[float]) -> None:
    if len(reference) != len(estimated):
        raise InvalidValidationError(
            "La referencia y los valores comparados deben tener el mismo tamaño"
        )
    if not reference:
        raise InvalidValidationError("No hay datos para calcular las métricas")
    if not all(math.isfinite(v) for v in (*reference, *estimated)):
        raise InvalidValidationError("Hay valores que no son números finitos")


def compute_metrics(reference: Sequence[float], estimated: Sequence[float]) -> Metrics:
    """Métricas de ``estimated`` frente a ``reference`` (misma unidad y mismos instantes)."""
    _check(reference, estimated)
    n = len(reference)
    errors = [e - r for e, r in zip(estimated, reference, strict=True)]
    ss_res = sum(x * x for x in errors)
    mean_ref = sum(reference) / n
    ss_tot = sum((r - mean_ref) ** 2 for r in reference)

    r2 = None if ss_tot == 0 else 1 - ss_res / ss_tot
    slope = None
    if ss_tot != 0:
        mean_est = sum(estimated) / n
        cov = sum(
            (r - mean_ref) * (e - mean_est) for r, e in zip(reference, estimated, strict=True)
        )
        slope = cov / ss_tot
    return Metrics(
        n=n,
        r2=r2,
        rmse=math.sqrt(ss_res / n),
        mae=sum(abs(x) for x in errors) / n,
        bias=sum(errors) / n,
        slope=slope,
    )


def compare(
    reference: Sequence[float], raw: Sequence[float], calibrated: Sequence[float]
) -> CalibrationMetrics:
    """Métricas del sensor crudo y del calibrado contra la misma referencia."""
    return CalibrationMetrics(
        raw=compute_metrics(reference, raw), calibrated=compute_metrics(reference, calibrated)
    )
