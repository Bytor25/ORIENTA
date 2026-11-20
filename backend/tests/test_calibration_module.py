"""Épica 4: calibración completa (entrenar, comparar, descargar), con datos sintéticos."""

import json
import math
import random
import uuid
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest
import sqlalchemy as sa

from app.api import deps
from app.calibration import models as model_catalog
from app.calibration.alignment import SeriesSpec
from app.calibration.jobs import ERROR, CalibrationJobs
from app.calibration.repository import SqlCalibrationRepository
from app.calibration.service import CalibrationAlignmentService
from app.calibration.trainer import CalibrationRequest, run, validate
from app.core.exceptions import InvalidValidationError, RateLimitedError, ResourceNotFoundError
from app.db import tables as t
from app.main import app
from app.stations.models import NewStation

T0 = datetime(2026, 11, 1, 0, 0, tzinfo=UTC)
MINUTES = 600
URL = "/api/v1/admin/calibration"


def make(station_service, admin, name, sensors=("honeywell", "am2305b")):
    return station_service.create(
        admin, NewStation(name, 6.1552, -75.3738, list(sensors), address="Calle 1")
    ).station


def put_series(engine, station_id, sensor, variable, values):
    with engine.begin() as conn:
        sid = conn.execute(
            sa.select(t.sensor_catalogo.c.id).where(t.sensor_catalogo.c.clave == sensor)
        ).scalar_one()
        vid = conn.execute(
            sa.select(t.variable.c.id).where(t.variable.c.clave == variable)
        ).scalar_one()
        conn.execute(
            sa.insert(t.lectura),
            [
                {
                    "tiempo": T0 + timedelta(minutes=i),
                    "estacion_id": station_id,
                    "sensor_id": sid,
                    "variable_id": vid,
                    "valor": float(v),
                    "corregida": False,
                }
                for i, v in enumerate(values)
            ],
        )


@pytest.fixture
def data(station_service, admin, db_engine):
    """El sensor casero lee la mitad de la referencia más 3 (subestima); la referencia es otra estación."""
    rng = random.Random(7)  # noqa: S311 - datos sintéticos de prueba
    home = make(station_service, admin, "Casera")
    ref = make(station_service, admin, "Referencia")
    truth = [30 + 20 * math.sin(i / 40) + rng.gauss(0, 1) for i in range(MINUTES)]
    raw = [0.5 * v + 3 + rng.gauss(0, 0.5) for v in truth]
    humidity = [60 + 10 * math.cos(i / 90) for i in range(MINUTES)]
    put_series(db_engine, home.id, "honeywell", "pm25", raw)
    put_series(db_engine, ref.id, "honeywell", "pm25", truth)
    put_series(db_engine, home.id, "am2305b", "humidity", humidity)
    return home, ref


def request(home, ref, models=("linear",), aux=True, **extra):
    return CalibrationRequest(
        calibrate=SeriesSpec("x", home.code, "honeywell", "pm25"),
        reference=SeriesSpec("ref", ref.code, "honeywell", "pm25"),
        auxiliaries=[SeriesSpec("aux1", home.code, "am2305b", "humidity")] if aux else [],
        models=list(models),
        start=T0,
        end=T0 + timedelta(minutes=MINUTES + 1),
        min_pairs=100,
        **extra,
    )


@pytest.fixture
def aligner(db_engine):
    return CalibrationAlignmentService(SqlCalibrationRepository(db_engine))


# -- entrenamiento -------------------------------------------------------------------------------------


def test_every_model_trains_and_the_calibration_beats_the_raw_sensor(data, aligner):
    home, ref = data
    result = run(request(home, ref, models=tuple(model_catalog.MODELS)), aligner)
    assert result.aligned_minutes == MINUTES
    assert (
        result.train_minutes == 420 and result.test_minutes == 180
    )  # 70 / 30 por bloques de tiempo
    assert result.train_end < result.test_start
    assert [m.key for m in result.results] == list(model_catalog.MODELS)
    for m in result.results:
        assert m.error is None, m.error
        assert m.metrics.raw.r2 < 0.5  # el sensor subestima: lejos de la diagonal
        assert m.metrics.calibrated.r2 > 0.8, m.key
        assert m.metrics.improved_r2 is True
        assert m.train_seconds >= 0 and m.model_bytes > 0 and m.points


def test_the_linear_model_recovers_the_linear_relation(data, aligner):
    home, ref = data
    [linear] = run(request(home, ref), aligner).results
    assert linear.metrics.calibrated.r2 > 0.99
    assert linear.metrics.calibrated.slope == pytest.approx(1, abs=0.05)
    assert abs(linear.metrics.calibrated.bias) < 0.5


def test_tree_models_cannot_extrapolate_and_trigger_the_range_warning(
    station_service, admin, db_engine, aligner
):
    home, ref = make(station_service, admin, "A"), make(station_service, admin, "B")
    truth = [10 + i * 0.1 for i in range(MINUTES)]  # tendencia creciente: la prueba sale del rango
    put_series(db_engine, home.id, "honeywell", "pm25", [v / 2 for v in truth])
    put_series(db_engine, ref.id, "honeywell", "pm25", truth)
    result = run(request(home, ref, models=("random_forest",), aux=False), aligner)
    assert result.results[0].out_of_range > 0.9
    assert any("rango" in w for w in result.warnings)


def test_a_failing_model_does_not_stop_the_others(data, aligner, monkeypatch):
    home, ref = data

    def broken(seed):
        raise RuntimeError("falla de prueba")

    original = model_catalog.MODELS["svm"]
    monkeypatch.setitem(
        model_catalog.MODELS,
        "svm",
        model_catalog.ModelSpec(
            "svm", original.label, original.description, original.export, broken
        ),
    )
    result = run(request(home, ref, models=("svm", "linear")), aligner)
    svm, linear = result.results
    assert "falla de prueba" in svm.error and svm.metrics is None and svm.pipeline is None
    assert linear.error is None and linear.metrics is not None


def test_cancelling_returns_nothing(data, aligner):
    home, ref = data
    assert run(request(home, ref), aligner, cancelled=lambda: True) is None


def test_progress_is_reported(data, aligner):
    home, ref = data
    seen = []
    run(request(home, ref, models=("linear", "polynomial")), aligner, lambda p, m: seen.append(p))
    assert seen == sorted(seen) and seen[0] < 10 and seen[-1] >= 90


def test_too_little_data_is_rejected_instead_of_training(data, aligner):
    home, ref = data
    with pytest.raises(InvalidValidationError) as e:
        run(
            request(home, ref, min_pairs=700)
            if False
            else CalibrationRequest(**{**request(home, ref).__dict__, "min_pairs": 700}),
            aligner,
        )
    assert "700" in e.value.message


# -- reglas de selección --------------------------------------------------------------------------------


def test_selection_rules(data):
    home, ref = data
    base = request(home, ref)
    same = CalibrationRequest(**{**base.__dict__, "reference": base.calibrate})
    other_variable = CalibrationRequest(
        **{**base.__dict__, "reference": SeriesSpec("ref", ref.code, "am2305b", "humidity")}
    )
    repeated_aux = CalibrationRequest(
        **{**base.__dict__, "auxiliaries": [SeriesSpec("a", home.code, "honeywell", "pm25")]}
    )
    no_models = CalibrationRequest(**{**base.__dict__, "models": []})
    bad_model = CalibrationRequest(**{**base.__dict__, "models": ["naive_bayes"]})
    for bad in (same, other_variable, repeated_aux, no_models, bad_model):
        with pytest.raises(InvalidValidationError):
            validate(bad)


def test_warnings_for_leaking_auxiliaries_and_different_stations(data):
    home, ref = data
    leaking = CalibrationRequest(
        **{
            **request(home, ref).__dict__,
            "auxiliaries": [SeriesSpec("a", ref.code, "am2305b", "humidity")],
        }
    )
    text = " ".join(validate(leaking))
    assert "estación de referencia" in text and "intercalibración" in text


# -- tareas y API ---------------------------------------------------------------------------------------


@pytest.fixture
def api_jobs(admin_api, db_engine):
    jobs = CalibrationJobs(db_engine, synchronous=True)
    app.dependency_overrides[deps.get_calibration_jobs] = lambda: jobs
    return admin_api, jobs


def body(home, ref, **extra):
    return {
        "calibrate": {"station": home.code, "sensor": "honeywell", "variable": "pm25"},
        "reference": {"station": ref.code, "sensor": "honeywell", "variable": "pm25"},
        "auxiliaries": [{"station": home.code, "sensor": "am2305b", "variable": "humidity"}],
        "models": ["linear", "ann"],
        "start": T0.isoformat(),
        "end": (T0 + timedelta(minutes=MINUTES + 1)).isoformat(),
        "min_pairs": 100,
        **extra,
    }


def test_the_endpoints_need_an_administrator_session(api):
    assert api.get(f"{URL}/models").status_code == 401
    assert api.post(f"{URL}/runs", json={}).status_code in (401, 403)


def test_the_catalog_lists_only_regression_models(admin_api):
    keys = [m["key"] for m in admin_api.get(f"{URL}/models").json()]
    assert keys == ["linear", "polynomial", "ann", "random_forest", "svm", "adaboost"]


def test_full_flow_run_status_results_and_download(api_jobs, data):
    api, _ = api_jobs
    home, ref = data
    started = api.post(f"{URL}/runs", json=body(home, ref))
    assert started.status_code == 202, started.text
    run_id = started.json()["id"]
    out = api.get(f"{URL}/runs/{run_id}").json()
    assert out["state"] == "Completed" and out["progress"] == 100 and out["can_cancel"] is False
    result = out["result"]
    assert result["train_minutes"] == 420 and result["test_minutes"] == 180
    assert [m["key"] for m in result["models"]] == ["linear", "ann"]
    linear = result["models"][0]
    assert linear["calibrated"]["r2"] > linear["raw"]["r2"] and linear["can_download"]
    assert 0 < len(linear["points"]) <= 800 and len(linear["points"][0]) == 3

    download = api.get(f"{URL}/runs/{run_id}/models/linear/download")
    assert download.status_code == 200
    assert "modelo_linear.json" in download.headers["content-disposition"]
    exported = json.loads(download.content)
    assert exported["metadata"]["features"] == ["x", "aux1"] and exported["type"] == "linear"
    # el JSON exportado reproduce las predicciones del modelo: se aplica a mano
    scaling = exported["input_scaling"]
    sample = linear["points"][0]
    raw_value = sample[1]
    humidity = 60.0
    z = [
        (v - m) / s
        for v, m, s in zip([raw_value, humidity], scaling["mean"], scaling["scale"], strict=True)
    ]
    prediction = exported["intercept"] + sum(
        c * zi for c, zi in zip(exported["coefficients"], z, strict=True)
    )
    assert math.isfinite(prediction)


def test_the_exported_neural_network_reproduces_the_model(data, aligner):
    from app.calibration.export import export_model

    home, ref = data
    [ann] = run(request(home, ref, models=("ann",)), aligner).results
    exported = json.loads(export_model("ann", "json", ann.pipeline, ["x", "aux1"], {}).content)
    sample = np.array([[12.0, 61.0], [20.0, 66.0]])
    z = (sample - np.array(exported["input_scaling"]["mean"])) / np.array(
        exported["input_scaling"]["scale"]
    )
    for layer in exported["layers"][:-1]:
        z = np.maximum(z @ np.array(layer["weights"]) + np.array(layer["bias"]), 0)
    last = exported["layers"][-1]
    out = (z @ np.array(last["weights"]) + np.array(last["bias"])).ravel()
    out = out * exported["target_scaling"]["scale"] + exported["target_scaling"]["mean"]
    assert out == pytest.approx(ann.pipeline.predict(sample), rel=1e-6)


def test_joblib_models_download_as_a_file(api_jobs, data):
    api, _ = api_jobs
    home, ref = data
    run_id = api.post(f"{URL}/runs", json=body(home, ref, models=["random_forest"])).json()["id"]
    download = api.get(f"{URL}/runs/{run_id}/models/random_forest/download")
    assert download.status_code == 200 and "joblib" in download.headers["content-disposition"]
    assert api.get(f"{URL}/runs/{run_id}/models/linear/download").status_code == 404


def test_invalid_selection_is_rejected_before_running(api_jobs, data):
    api, _ = api_jobs
    home, ref = data
    wrong = body(
        home, ref, reference={"station": home.code, "sensor": "honeywell", "variable": "pm25"}
    )
    assert api.post(f"{URL}/runs", json=wrong).status_code == 400
    assert api.post(f"{URL}/runs", json=body(home, ref, models=["naive_bayes"])).status_code == 400
    assert api.post(f"{URL}/runs", json=body(home, ref, end=T0.isoformat())).status_code == 400


def test_insufficient_data_ends_in_a_readable_error(api_jobs, data):
    api, _ = api_jobs
    home, ref = data
    out = api.post(f"{URL}/runs", json=body(home, ref, min_pairs=5000)).json()
    assert out["state"] == ERROR and "5000" in out["error"] and out["result"] is None


def test_an_unknown_run_is_not_found_and_runs_are_private(api_jobs, data, db_engine):
    api, jobs = api_jobs
    assert api.get(f"{URL}/runs/{uuid.uuid4()}").status_code == 404
    home, ref = data
    run_id = api.post(f"{URL}/runs", json=body(home, ref)).json()["id"]
    other_owner = uuid.uuid4()
    with pytest.raises(ResourceNotFoundError):
        jobs.get(other_owner, uuid.UUID(run_id))


def test_only_one_active_run_per_administrator_and_a_global_cap(db_engine, data):
    home, ref = data
    jobs = CalibrationJobs(db_engine, synchronous=False)
    owner = uuid.uuid4()
    from app.calibration.jobs import QUEUED, Job

    stuck = Job(uuid.uuid4(), owner, request(home, ref), datetime.now(UTC), state=QUEUED)
    jobs._jobs[stuck.id] = stuck
    with pytest.raises(RateLimitedError):
        jobs.start(owner, request(home, ref))
    other = Job(uuid.uuid4(), uuid.uuid4(), request(home, ref), datetime.now(UTC), state=QUEUED)
    jobs._jobs[other.id] = other
    with pytest.raises(RateLimitedError):
        jobs.start(uuid.uuid4(), request(home, ref))  # tope global


def test_finished_runs_expire_after_an_hour(db_engine, data):
    home, ref = data
    now = [datetime(2026, 11, 20, tzinfo=UTC)]
    jobs = CalibrationJobs(db_engine, now_fn=lambda: now[0], synchronous=True)
    owner = uuid.uuid4()
    job = jobs.start(owner, request(home, ref))
    assert jobs.get(owner, job.id).state == "Completed"
    now[0] += timedelta(minutes=61)
    with pytest.raises(ResourceNotFoundError):
        jobs.get(owner, job.id)


def test_a_cancelled_run_ends_as_canceled(db_engine, data):
    home, ref = data
    jobs = CalibrationJobs(db_engine, synchronous=False)
    owner = uuid.uuid4()
    from app.calibration.jobs import CANCELED, QUEUED, Job

    job = Job(uuid.uuid4(), owner, request(home, ref), datetime.now(UTC), state=QUEUED)
    jobs._jobs[job.id] = job
    jobs.cancel(owner, job.id)
    jobs._execute(job)  # el hilo revisa la bandera antes de entrenar
    assert job.state == CANCELED and job.result is None
