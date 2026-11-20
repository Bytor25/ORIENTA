"""Exportación del modelo elegido (``PCAL-01``, ``PCAL-14``, ``PA-54``).

**Decisión provisional:** el documento de la reunión dice ``.keras`` para las redes neuronales, pero eso
obliga a usar TensorFlow/Keras (una dependencia muy pesada, sin probar en la máquina del proyecto). Aquí:

- regresión lineal, polinomial y red neuronal: **JSON** con los coeficientes o los pesos y el escalado,
  portable (incluso a un microcontrolador) y legible;
- Random Forest, SVM y AdaBoost: un archivo **joblib** de scikit-learn, que solo sirve en Python con la
  misma versión de la biblioteca.

Cada archivo lleva sus metadatos (variables, unidades, periodo, semilla y métricas). Si el director
confirma ``.keras``, solo cambia este módulo.
"""

from __future__ import annotations

import io
import json
from dataclasses import dataclass
from typing import Any

import joblib
import sklearn
from sklearn.pipeline import Pipeline


@dataclass(frozen=True)
class ExportedModel:
    filename: str
    media_type: str
    content: bytes


def _scaler(step) -> dict[str, list[float]]:
    return {"mean": step.mean_.tolist(), "scale": step.scale_.tolist()}


def _json_payload(key: str, pipeline: Pipeline, features: list[str]) -> dict[str, Any]:
    scaler = _scaler(pipeline.named_steps["scale"])
    if key == "linear":
        model = pipeline.named_steps["model"]
        return {
            "type": "linear",
            "formula": "y = intercept + Σ coef[i] · ((x[i] − mean[i]) / scale[i])",
            "input_scaling": scaler,
            "coefficients": model.coef_.tolist(),
            "intercept": float(model.intercept_),
        }
    if key == "polynomial":
        poly = pipeline.named_steps["poly"]
        model = pipeline.named_steps["model"]
        return {
            "type": "polynomial",
            "degree": int(poly.degree),
            "formula": "z = (x − mean) / scale; término j = Π z[i] ** powers[j][i]; y = intercept + Σ coef[j] · término j",
            "input_scaling": scaler,
            "powers": poly.powers_.tolist(),
            "coefficients": model.coef_.tolist(),
            "intercept": float(model.intercept_),
        }
    if key == "ann":
        wrapper = pipeline.named_steps["net"]
        net = wrapper.regressor_
        target = wrapper.transformer_
        return {
            "type": "mlp",
            "formula": "z = (x − mean) / scale; capas ocultas con ReLU; salida lineal; y = salida · target_scale + target_mean",
            "input_scaling": scaler,
            "activation": net.activation,
            "layers": [
                {"weights": w.tolist(), "bias": b.tolist()}
                for w, b in zip(net.coefs_, net.intercepts_, strict=True)
            ],
            "target_scaling": {"mean": float(target.mean_[0]), "scale": float(target.scale_[0])},
        }
    raise ValueError(f"El modelo {key} no se exporta como JSON")


def export_model(
    key: str, export_format: str, pipeline: Pipeline, features: list[str], metadata: dict[str, Any]
) -> ExportedModel:
    meta = {**metadata, "model": key, "features": features, "scikit_learn": sklearn.__version__}
    if export_format == "json":
        body = {"metadata": meta, **_json_payload(key, pipeline, features)}
        return ExportedModel(
            f"modelo_{key}.json",
            "application/json",
            json.dumps(body, ensure_ascii=False, indent=2).encode("utf-8"),
        )
    buffer = io.BytesIO()
    joblib.dump({"metadata": meta, "model": pipeline}, buffer)
    return ExportedModel(f"modelo_{key}.joblib", "application/octet-stream", buffer.getvalue())
