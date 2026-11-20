"""Catálogo de modelos de calibración (scikit-learn). Todos son de **regresión**: Naive Bayes y la
regresión logística quedan fuera porque clasifican (``PCAL-08``).

Configuración **fija y documentada** (sin ajuste automático de hiperparámetros en esta versión) y
semilla aleatoria única por ejecución, para poder repetir los resultados. Los valores son propuestos
y se pueden cambiar sin tocar el resto del módulo: ver ``docs/arquitectura/calibracion_borrador_diseno.md`` §2.5.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import AdaBoostRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor

# SVR es cuadrático en el número de filas: con más, se entrena con una muestra regular.
SVM_MAX_TRAIN_ROWS = 5000


@dataclass(frozen=True)
class ModelSpec:
    key: str
    label: str
    description: str
    export: str  # formato en que se descarga (propuesto, PA-54)
    build: Callable[[int], Pipeline]
    max_train_rows: int | None = None


def _linear(seed: int) -> Pipeline:
    return Pipeline([("scale", StandardScaler()), ("model", LinearRegression())])


def _polynomial(seed: int) -> Pipeline:
    return Pipeline(
        [
            ("scale", StandardScaler()),
            ("poly", PolynomialFeatures(degree=2, include_bias=False)),
            ("model", LinearRegression()),
        ]
    )


def _ann(seed: int) -> Pipeline:
    net = MLPRegressor(
        hidden_layer_sizes=(16, 8),
        activation="relu",
        max_iter=500,
        early_stopping=True,
        random_state=seed,
    )
    return Pipeline(
        [
            ("scale", StandardScaler()),
            ("net", TransformedTargetRegressor(regressor=net, transformer=StandardScaler())),
        ]
    )


def _forest(seed: int) -> Pipeline:
    return Pipeline(
        [
            (
                "model",
                RandomForestRegressor(
                    n_estimators=200, max_depth=12, min_samples_leaf=3, random_state=seed, n_jobs=1
                ),
            )
        ]
    )


def _svm(seed: int) -> Pipeline:
    return Pipeline(
        [
            ("scale", StandardScaler()),
            (
                "net",
                TransformedTargetRegressor(
                    regressor=SVR(kernel="rbf", C=10.0, epsilon=0.1),
                    transformer=StandardScaler(),
                ),
            ),
        ]
    )


def _adaboost(seed: int) -> Pipeline:
    return Pipeline(
        [
            (
                "model",
                AdaBoostRegressor(
                    estimator=DecisionTreeRegressor(max_depth=4),
                    n_estimators=100,
                    random_state=seed,
                ),
            )
        ]
    )


MODELS: dict[str, ModelSpec] = {
    m.key: m
    for m in (
        ModelSpec(
            "linear",
            "Regresión lineal múltiple",
            "Combinación lineal de las variables.",
            "json",
            _linear,
        ),
        ModelSpec(
            "polynomial",
            "Regresión polinomial (grado 2)",
            "Regresión lineal con términos cuadráticos y cruzados.",
            "json",
            _polynomial,
        ),
        ModelSpec(
            "ann",
            "Red neuronal (perceptrón multicapa)",
            "Dos capas ocultas (16 y 8 neuronas); puede extrapolar.",
            "json",
            _ann,
        ),
        ModelSpec(
            "random_forest",
            "Random Forest",
            "200 árboles de profundidad limitada; no extrapola fuera del rango visto.",
            "joblib",
            _forest,
        ),
        ModelSpec(
            "svm",
            "SVM (regresión, núcleo RBF)",
            "Máquina de vectores de soporte; lenta con muchos datos, por eso se muestrea.",
            "joblib",
            _svm,
            SVM_MAX_TRAIN_ROWS,
        ),
        ModelSpec(
            "adaboost",
            "AdaBoost",
            "100 árboles poco profundos combinados; no extrapola fuera del rango visto.",
            "joblib",
            _adaboost,
        ),
    )
}
