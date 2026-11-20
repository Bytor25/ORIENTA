"""Ejecuta una calibración: alinea, divide por bloques de tiempo, entrena cada modelo y mide (Épica 4).

Cada modelo se entrena **solo con el bloque de entrenamiento** y se evalúa con el de **prueba**, con la
misma división para todos. Si un modelo falla, se informa y los demás siguen (borrador §7). Nada se
guarda en la base: el resultado vive en memoria mientras dura la tarea (``PCAL-13``).
"""

from __future__ import annotations

import pickle
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

import numpy as np
from sklearn.pipeline import Pipeline

from app.calibration.alignment import AlignedData, SeriesSpec
from app.calibration.metrics import CalibrationMetrics, compare
from app.calibration.models import MODELS
from app.calibration.service import CalibrationAlignmentService
from app.calibration.split import (
    DEFAULT_MIN_PAIRS,
    DEFAULT_TRAIN_FRACTION,
    out_of_range_fraction,
    split_by_time,
)
from app.core.exceptions import InvalidValidationError

DEFAULT_SEED = 42
MAX_AUXILIARIES = 8
MAX_POINTS_IN_CHART = 800  # puntos de prueba que se envían al navegador (muestra regular)
OUT_OF_RANGE_WARNING = 0.10  # propuesto: más del 10 % de la prueba fuera del rango de entrenamiento
MAX_ROWS = 200_000  # tope de filas alineadas: protege la memoria (RNF-11)


@dataclass(frozen=True)
class CalibrationRequest:
    calibrate: SeriesSpec
    reference: SeriesSpec
    auxiliaries: list[SeriesSpec]
    models: list[str]
    start: datetime
    end: datetime
    train_fraction: float = DEFAULT_TRAIN_FRACTION
    min_pairs: int = DEFAULT_MIN_PAIRS
    include_corrected: bool = False
    seed: int = DEFAULT_SEED


@dataclass
class ModelResult:
    key: str
    label: str
    metrics: CalibrationMetrics | None = None
    train_seconds: float | None = None
    model_bytes: int | None = None
    predict_ms_per_1000: float | None = None
    out_of_range: float | None = None
    points: list[tuple[float, float, float]] = field(
        default_factory=list
    )  # (referencia, crudo, calibrado)
    error: str | None = None
    pipeline: Pipeline | None = None  # en memoria, para la descarga


@dataclass
class CalibrationResult:
    aligned_minutes: int
    train_minutes: int
    test_minutes: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    features: list[str]
    unit_note: str
    warnings: list[str]
    results: list[ModelResult]
    seed: int
    excluded_corrected: dict[str, int]


def validate(request: CalibrationRequest) -> list[str]:
    """Reglas de selección (RF-01 a RF-04). Devuelve avisos; lanza ``InvalidValidationError`` si no es válida."""
    cal, ref = request.calibrate, request.reference
    key = lambda s: (s.station_code, s.sensor_key, s.variable_key)  # noqa: E731
    if key(cal) == key(ref):
        raise InvalidValidationError(
            "La variable de referencia no puede ser la misma que se calibra"
        )
    if cal.variable_key != ref.variable_key:
        raise InvalidValidationError(
            "La referencia debe medir la misma variable que la que se calibra (misma magnitud y unidad)"
        )
    if len(request.auxiliaries) > MAX_AUXILIARIES:
        raise InvalidValidationError(f"Demasiadas variables auxiliares (máximo {MAX_AUXILIARIES})")
    seen = {key(cal), key(ref)}
    for aux in request.auxiliaries:
        if key(aux) in seen:
            raise InvalidValidationError(
                "Una variable auxiliar no puede repetir la que se calibra, la de referencia ni otra auxiliar"
            )
        seen.add(key(aux))
    if not request.models:
        raise InvalidValidationError("Elija al menos un modelo")
    unknown = [m for m in request.models if m not in MODELS]
    if unknown or len(set(request.models)) != len(request.models):
        raise InvalidValidationError("Modelos no válidos o repetidos")
    warnings = []
    leaking = [a for a in request.auxiliaries if a.station_code == ref.station_code]
    if leaking:
        warnings.append(
            "Hay variables auxiliares de la estación de referencia: el modelo recibiría información que "
            "el sensor a calibrar no tendría fuera de la comparación, y el resultado puede ser engañoso."
        )
    if cal.station_code != ref.station_code:
        warnings.append(
            "Las estaciones son distintas: parte de la diferencia puede deberse a la ubicación y no al "
            "error del sensor. Si la referencia es de bajo costo, el resultado es una intercalibración."
        )
    return warnings


def _matrix(rows, labels: list[str]) -> np.ndarray:
    return np.array([[r.values[label] for label in labels] for r in rows], dtype=float)


def _sample(points: list[tuple[float, float, float]]) -> list[tuple[float, float, float]]:
    if len(points) <= MAX_POINTS_IN_CHART:
        return points
    step = len(points) / MAX_POINTS_IN_CHART
    return [points[int(i * step)] for i in range(MAX_POINTS_IN_CHART)]


def run(
    request: CalibrationRequest,
    aligner: CalibrationAlignmentService,
    on_progress: Callable[[int, str], None] = lambda pct, msg: None,
    cancelled: Callable[[], bool] = lambda: False,
) -> CalibrationResult | None:
    """Devuelve el resultado, o ``None`` si se canceló."""
    warnings = validate(request)
    on_progress(2, "Alineando las lecturas por minuto")
    labels_aux = [f"aux{i + 1}" for i in range(len(request.auxiliaries))]
    specs = [
        SeriesSpec("x", *_parts(request.calibrate)),
        SeriesSpec("ref", *_parts(request.reference)),
        *[
            SeriesSpec(lab, *_parts(a))
            for lab, a in zip(labels_aux, request.auxiliaries, strict=True)
        ],
    ]
    aligned: AlignedData = aligner.align(
        specs, request.start, request.end, request.include_corrected
    )
    if aligned.count > MAX_ROWS:
        raise InvalidValidationError(
            f"El periodo tiene {aligned.count} minutos comparables; el máximo es {MAX_ROWS}. Acórtelo."
        )
    if aligned.count < request.min_pairs:
        names = {"x": "sensor a calibrar", "ref": "referencia"}
        detail = "; ".join(
            f"{names.get(r.label, 'auxiliar ' + r.label.removeprefix('aux'))}: "
            f"{r.minutes_with_data} minutos con datos"
            for r in aligned.reports
        )
        raise InvalidValidationError(
            f"Datos insuficientes: solo hay {aligned.count} minutos en que todas las variables tienen "
            f"datos y se necesitan al menos {request.min_pairs}. Por serie: {detail}. Revise el "
            "periodo y que las variables elegidas tengan lecturas."
        )
    split = split_by_time(aligned.rows, request.train_fraction, request.min_pairs)
    features = ["x", *labels_aux]
    x_train, x_test = _matrix(split.train, features), _matrix(split.test, features)
    y_train = np.array([r.values["ref"] for r in split.train], dtype=float)
    y_test = np.array([r.values["ref"] for r in split.test], dtype=float)
    raw_test = x_test[:, 0]

    results: list[ModelResult] = []
    total = len(request.models)
    for index, key in enumerate(request.models):
        if cancelled():
            return None
        spec = MODELS[key]
        on_progress(10 + int(85 * index / total), f"Entrenando: {spec.label}")
        result = ModelResult(key, spec.label)
        results.append(result)
        try:
            xt, yt = x_train, y_train
            if spec.max_train_rows and len(xt) > spec.max_train_rows:
                idx = np.linspace(0, len(xt) - 1, spec.max_train_rows).astype(int)
                xt, yt = xt[idx], yt[idx]
            pipeline = spec.build(request.seed)
            started = time.perf_counter()
            pipeline.fit(xt, yt)
            result.train_seconds = time.perf_counter() - started
            started = time.perf_counter()
            calibrated = pipeline.predict(x_test)
            result.predict_ms_per_1000 = (
                (time.perf_counter() - started) * 1000 * 1000 / max(len(x_test), 1)
            )
            result.model_bytes = len(pickle.dumps(pipeline))
            result.metrics = compare(y_test.tolist(), raw_test.tolist(), calibrated.tolist())
            result.out_of_range = out_of_range_fraction(y_train.tolist(), y_test.tolist())
            result.points = _sample(
                list(zip(y_test.tolist(), raw_test.tolist(), calibrated.tolist(), strict=True))
            )
            result.pipeline = pipeline
        except Exception as exc:  # un modelo que falla no impide ver los demás
            result.error = f"No se pudo entrenar este modelo: {exc}"
    on_progress(97, "Calculando métricas")

    if any(
        r.metrics and r.out_of_range is not None and r.out_of_range > OUT_OF_RANGE_WARNING
        for r in results
    ):
        warnings.append(
            "Parte de los valores de prueba sale del rango de los de entrenamiento: Random Forest, SVM y "
            "AdaBoost no extrapolan, y los demás pueden fallar fuera de lo que vieron. Conviene un "
            "periodo más largo que incluya valores bajos y altos."
        )
    return CalibrationResult(
        aligned_minutes=aligned.count,
        train_minutes=len(split.train),
        test_minutes=len(split.test),
        train_start=split.train[0].minute,
        train_end=split.train[-1].minute,
        test_start=split.test[0].minute,
        test_end=split.test[-1].minute,
        features=features,
        unit_note="Todas las gráficas usan la referencia en el eje x y la misma escala en ambos ejes.",
        warnings=warnings,
        results=results,
        seed=request.seed,
        excluded_corrected={r.label: r.excluded_corrected_readings for r in aligned.reports},
    )


def _parts(spec: SeriesSpec) -> tuple[str, str, str]:
    return spec.station_code, spec.sensor_key, spec.variable_key
