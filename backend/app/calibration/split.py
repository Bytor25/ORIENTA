"""División de los datos alineados en entrenamiento y prueba **por bloques de tiempo** (borrador §2.4).

Las mediciones ambientales consecutivas son casi iguales: con una división al azar, cada punto de
prueba tiene vecinos casi idénticos en el entrenamiento y el R² sale inflado. Por eso el bloque
inicial entrena y el bloque final prueba, y todos los modelos de una ejecución usan la misma división.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.calibration.alignment import AlignedRow
from app.core.exceptions import InvalidValidationError

# Valores propuestos (a confirmar con el director y con datos reales; ver el borrador §2.3 y §2.4).
DEFAULT_TRAIN_FRACTION = 0.7
DEFAULT_MIN_PAIRS = 500


@dataclass(frozen=True)
class Split:
    train: list[AlignedRow]
    test: list[AlignedRow]


def split_by_time(
    rows: Sequence[AlignedRow],
    train_fraction: float = DEFAULT_TRAIN_FRACTION,
    min_pairs: int = DEFAULT_MIN_PAIRS,
) -> Split:
    """Primero (en el tiempo) el ``train_fraction`` de las filas para entrenar y el resto para probar.

    La fracción se aplica al **número de minutos comparables**, no a la duración: con huecos largos
    ambos bloques quedan con datos suficientes. Lanza ``InvalidValidationError`` si hay menos de
    ``min_pairs`` filas, en lugar de entrenar un modelo poco confiable."""
    if not 0 < train_fraction < 1:
        raise InvalidValidationError("La fracción de entrenamiento debe estar entre 0 y 1")
    if len(rows) < max(min_pairs, 2):
        raise InvalidValidationError(
            f"Datos insuficientes: hay {len(rows)} minutos comparables y se necesitan al menos {min_pairs}"
        )
    ordered = sorted(rows, key=lambda r: r.minute)
    cut = min(max(int(len(ordered) * train_fraction), 1), len(ordered) - 1)
    return Split(ordered[:cut], ordered[cut:])


def out_of_range_fraction(train: Sequence[float], test: Sequence[float]) -> float:
    """Fracción de valores de prueba fuera del rango visto en el entrenamiento.

    Random Forest, AdaBoost y similares no extrapolan: si esta fracción es alta, la gráfica de prueba
    engaña, y la pantalla debe avisarlo (borrador §2.4)."""
    if not train or not test:
        raise InvalidValidationError("Hacen falta datos de entrenamiento y de prueba")
    low, high = min(train), max(train)
    return sum(1 for v in test if v < low or v > high) / len(test)
