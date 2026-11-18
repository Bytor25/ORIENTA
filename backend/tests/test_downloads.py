"""F3.3: generación de archivos CSV y JSON (V-05)."""

import csv
import io
from datetime import UTC, date, datetime, timedelta

import pytest
import sqlalchemy as sa

from app.api import deps
from app.config.settings import Settings, get_settings
from app.db import tables as t
from app.downloads.factory import build_download_service
from app.downloads.repository import SqlDownloadRepository
from app.main import app
from app.stations.models import NewStation
from conftest import ADMIN_PASSWORD

BASE = "/api/v1/public/downloads"
NOON = datetime(2026, 11, 18, 17, 0, 0, tzinfo=UTC)  # 12:00 en Colombia


class FakeCaptcha:
    def __init__(self, ok=True):
        self.enabled, self.ok, self.seen = True, ok, []

    def verify(self, token, ip):
        self.seen.append((token, ip))
        return self.ok and token == "bueno"


class Launcher:
    """Guarda las tareas para ejecutarlas a mano (o de inmediato)."""

    def __init__(self, immediate=True):
        self.immediate, self.tasks = immediate, []

    def __call__(self, task):
        if self.immediate:
            task()
        else:
            self.tasks.append(task)

    def run_all(self):
        while self.tasks:
            self.tasks.pop(0)()


@pytest.fixture
def launcher():
    return Launcher()


@pytest.fixture
def cfg(tmp_path):
    return dict(downloads_dir=str(tmp_path / "descargas"))


@pytest.fixture
def dl(api, clock, launcher, cfg):
    """Cliente HTTP con la carpeta de archivos temporal, el reloj fijo y la generación inmediata."""
    settings = Settings(_env_file=None, session_cookie_secure=False, **cfg)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[deps.get_clock] = lambda: clock
    app.dependency_overrides[deps.get_download_launcher] = lambda: launcher
    return api


def make(station_service, admin, name, sensors=("honeywell",)):
    return station_service.create(admin, NewStation(name, 6.1552, -75.3738, list(sensors))).station


def put(engine, station_id, sensor, variable, when, value, corrected=False):
    with engine.begin() as conn:
        sid = conn.execute(
            sa.select(t.sensor_catalogo.c.id).where(t.sensor_catalogo.c.clave == sensor)
        ).scalar_one()
        vid = conn.execute(
            sa.select(t.variable.c.id).where(t.variable.c.clave == variable)
        ).scalar_one()
        conn.execute(
            sa.insert(t.lectura).values(
                tiempo=when,
                estacion_id=station_id,
                sensor_id=sid,
                variable_id=vid,
                valor=value,
                corregida=corrected,
            )
        )


def body(**over):
    base = {"format": "csv", "date_from": "2026-11-18", "date_to": "2026-11-18"}
    base.update(over)
    return base


def read_csv(client, job):
    text = client.get(f"{BASE}/{job['id']}/file").content.decode("utf-8")
    lines = text.splitlines()
    comments = [ln for ln in lines if ln.startswith("#")]
    rows = list(
        csv.DictReader(io.StringIO("\n".join(ln for ln in lines if not ln.startswith("#"))))
    )
    return comments, rows


@pytest.fixture
def data(station_service, admin, db_engine):
    s = make(station_service, admin, "Parque", sensors=("honeywell", "winsen"))
    put(db_engine, s.id, "honeywell", "pm25", NOON, 20.5)
    put(db_engine, s.id, "winsen", "pm25", NOON + timedelta(minutes=1), 22.0, corrected=True)
    put(db_engine, s.id, "honeywell", "pm10", NOON + timedelta(minutes=2), 40.0)
    return s


# -- contenido del archivo (HU-3.3.1) ------------------------------------------------------------------------


def test_csv_has_the_citation_a_header_and_the_readings(dl, data):
    job = dl.post(BASE, json=body()).json()
    assert job["state"] == "Generated" and job["progress"] == 100 and job["size_bytes"] > 0
    comments, rows = read_csv(dl, job)
    assert (
        comments and "IDI-FR-05" in comments[0]
    )  # incluye la cita (PC-14 pendiente: texto provisional)
    assert len(rows) == 3
    first = rows[0]
    assert (
        first["fecha_hora_utc"] == "2026-11-18T17:00:00Z"
        and first["fecha_hora_colombia"] == "2026-11-18T12:00:00-05:00"
    )
    assert (first["estacion_id"], first["estacion_nombre"], first["sensor"], first["variable"]) == (
        "est-001",
        "Parque",
        "honeywell",
        "pm25",
    )
    assert first["valor"] == "20.5" and first["unidad"] and first["corregida"] == "False"
    assert {r["corregida"] for r in rows} == {"False", "True"}


def test_json_has_citation_filters_and_records(dl, data):
    job = dl.post(BASE, json=body(format="json")).json()
    response = dl.get(f"{BASE}/{job['id']}/file")
    assert response.headers["content-type"].startswith("application/json")
    assert response.headers["content-disposition"].endswith('.json"')
    doc = response.json()
    assert "IDI-FR-05" in doc["cita"] and doc["filtros"]["date_from"] == "2026-11-18"
    assert len(doc["registros"]) == 3 and doc["registros"][0]["variable"] == "pm25"
    assert doc["generado_en"].endswith("Z")


def test_the_download_has_a_clear_file_name(dl, data):
    job = dl.post(BASE, json=body()).json()
    assert job["filename"] == "datos_idi-fr-05_2026-11-18_2026-11-18.csv"
    assert (
        "datos_idi-fr-05_2026-11-18_2026-11-18.csv"
        in dl.get(f"{BASE}/{job['id']}/file").headers["content-disposition"]
    )


def test_dates_are_colombian_days_with_both_ends_included(dl, station_service, admin, db_engine):
    s = make(station_service, admin, "Parque")
    put(
        db_engine, s.id, "honeywell", "pm25", datetime(2026, 11, 18, 4, 59, 59, tzinfo=UTC), 1.0
    )  # 17-nov 23:59:59 COT
    put(
        db_engine, s.id, "honeywell", "pm25", datetime(2026, 11, 18, 5, 0, 0, tzinfo=UTC), 2.0
    )  # 18-nov 00:00:00 COT
    put(
        db_engine, s.id, "honeywell", "pm25", datetime(2026, 11, 19, 4, 59, 59, tzinfo=UTC), 3.0
    )  # 18-nov 23:59:59 COT
    put(
        db_engine, s.id, "honeywell", "pm25", datetime(2026, 11, 19, 5, 0, 0, tzinfo=UTC), 4.0
    )  # 19-nov 00:00:00 COT
    job = dl.post(BASE, json=body()).json()
    assert [r["valor"] for r in read_csv(dl, job)[1]] == ["2.0", "3.0"]


def test_filters_by_station_sensor_and_variable(dl, station_service, admin, db_engine, data):
    other = make(station_service, admin, "Centro")
    put(db_engine, other.id, "honeywell", "pm25", NOON, 99.0)

    def only(**f):
        job = dl.post(BASE, json=body(**f)).json()
        return sorted(r["valor"] for r in read_csv(dl, job)[1])

    assert only(stations=["est-002"]) == ["99.0"]
    assert only(stations=["est-001"], sensors=["winsen"]) == ["22.0"]
    assert only(stations=["est-001"], variables=["pm10"]) == ["40.0"]
    assert len(only()) == 4  # todas


def test_hidden_and_deleted_stations_are_never_exported(
    dl, station_service, admin, db_engine, data
):
    hidden = make(station_service, admin, "Oculta")
    gone = make(station_service, admin, "Borrada")
    for s in (hidden, gone):
        put(db_engine, s.id, "honeywell", "pm25", NOON, 77.0)
    station_service.disable(admin, hidden.id, hide=True)
    station_service.delete(admin, gone.id, "Retirada", ADMIN_PASSWORD)
    rows = read_csv(dl, dl.post(BASE, json=body()).json())[1]
    assert {r["estacion_id"] for r in rows} == {"est-001"}
    asked = dl.post(BASE, json=body(stations=[hidden.code]))
    assert (
        asked.status_code == 400 and "stations" in asked.json()["errors"]["fields"]
    )  # pedirla por nombre no la revela


def test_a_file_bigger_than_a_batch_has_no_gaps_or_duplicates(
    dl, station_service, admin, db_engine
):
    s = make(station_service, admin, "Parque")
    start = NOON
    with db_engine.begin() as conn:
        sid = conn.execute(
            sa.select(t.sensor_catalogo.c.id).where(t.sensor_catalogo.c.clave == "honeywell")
        ).scalar_one()
        ids = {
            k: conn.execute(sa.select(t.variable.c.id).where(t.variable.c.clave == k)).scalar_one()
            for k in ("pm25", "pm10")
        }
        conn.execute(
            sa.insert(t.lectura),
            [
                {
                    "tiempo": start + timedelta(seconds=i),
                    "estacion_id": s.id,
                    "sensor_id": sid,
                    "variable_id": vid,
                    "valor": float(i),
                    "corregida": False,
                }
                for i in range(6000)
                for vid in ids.values()  # 12.000 filas con el mismo instante en pares
            ],
        )
    job = dl.post(BASE, json=body()).json()
    rows = read_csv(dl, job)[1]
    assert len(rows) == 12000
    assert len({(r["fecha_hora_utc"], r["variable"]) for r in rows}) == 12000
    assert [r["fecha_hora_utc"] for r in rows] == sorted(r["fecha_hora_utc"] for r in rows)


# -- validación (HU-3.3.1) ---------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "over, field",
    [
        ({"format": "xls"}, "format"),
        ({"format": ""}, "format"),
        ({"date_from": None}, "date_from"),
        ({"date_to": None}, "date_to"),
        ({"date_from": "2026-11-20", "date_to": "2026-11-18"}, "date_from"),
        ({"date_from": "2020-01-01", "date_to": "2026-11-18"}, "date_to"),  # más de 730 días
        ({"stations": ["no-existe"]}, "stations"),
        ({"sensors": ["no-existe"]}, "sensors"),
        ({"variables": ["no-existe"]}, "variables"),
    ],
)
def test_invalid_filters_are_rejected_and_nothing_starts(dl, data, db_engine, over, field):
    response = dl.post(BASE, json=body(**over))
    assert response.status_code == 400 and field in response.json()["errors"]["fields"]
    with db_engine.connect() as conn:
        assert conn.execute(sa.select(sa.func.count()).select_from(t.descarga)).scalar_one() == 0


def test_an_empty_result_is_rejected(dl, data):
    response = dl.post(BASE, json=body(date_from="2026-01-01", date_to="2026-01-02"))
    assert response.status_code == 400 and "No hay datos" in response.json()["detail"]


def test_too_many_rows_are_rejected_before_generating(api, clock, launcher, cfg, data, db_engine):
    settings = Settings(_env_file=None, session_cookie_secure=False, downloads_max_rows=2, **cfg)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[deps.get_clock] = lambda: clock
    app.dependency_overrides[deps.get_download_launcher] = lambda: launcher
    response = api.post(BASE, json=body())
    assert response.status_code == 400 and "máximo" in response.json()["detail"]
    with db_engine.connect() as conn:
        assert conn.execute(sa.select(sa.func.count()).select_from(t.descarga)).scalar_one() == 0


# -- captcha ----------------------------------------------------------------------------------------------------------


def test_the_captcha_is_required_when_enabled(dl, data, db_engine):
    captcha = FakeCaptcha()
    app.dependency_overrides[deps.get_captcha] = lambda: captcha
    assert dl.post(BASE, json=body()).status_code == 400
    wrong = dl.post(BASE, json=body(captcha_token="malo"))
    assert wrong.status_code == 400 and "captcha_token" in wrong.json()["errors"]["fields"]
    assert dl.post(BASE, json=body(captcha_token="bueno")).status_code == 202
    with db_engine.connect() as conn:
        assert conn.execute(sa.select(sa.func.count()).select_from(t.descarga)).scalar_one() == 1


def test_config_tells_the_page_about_captcha_and_limits(dl):
    config = dl.get(f"{BASE}/config").json()
    assert (
        config["captcha_provider"] is None
        and config["max_range_days"] == 730
        and config["retention_hours"] == 12
    )


# -- estados, avance y cancelación (HU-3.3.2) -------------------------------------------------------------------------


def test_status_goes_from_validating_to_generated(dl, data, launcher):
    launcher.immediate = False
    job = dl.post(BASE, json=body()).json()
    assert (
        job["state"] == "Validating"
        and job["can_cancel"]
        and job["filename"] is None
        and job["size_bytes"] is None
    )
    early = dl.get(f"{BASE}/{job['id']}/file")
    assert early.status_code == 409  # RF-44: solo en estado Generado
    launcher.run_all()
    done = dl.get(f"{BASE}/{job['id']}").json()
    assert (
        done["state"] == "Generated"
        and not done["can_cancel"]
        and done["size_bytes"] > 0
        and done["filename"]
    )
    assert dl.get(f"{BASE}/{job['id']}/file").status_code == 200


def test_a_running_job_can_be_cancelled_and_leaves_no_file(dl, data, launcher, cfg):
    launcher.immediate = False
    job = dl.post(BASE, json=body()).json()
    cancelled = dl.post(f"{BASE}/{job['id']}/cancel").json()
    assert cancelled["state"] in ("Validating", "Canceled")
    launcher.run_all()
    final = dl.get(f"{BASE}/{job['id']}").json()
    assert final["state"] == "Canceled" and not final["can_cancel"]
    assert dl.get(f"{BASE}/{job['id']}/file").status_code == 409
    import pathlib

    folder = pathlib.Path(cfg["downloads_dir"])
    assert not folder.exists() or list(folder.iterdir()) == []  # nada a medias


def test_after_cancelling_a_new_file_can_be_generated(dl, data, launcher):
    launcher.immediate = False
    first = dl.post(BASE, json=body()).json()
    assert dl.post(BASE, json=body()).status_code == 409  # ya hay una en curso
    dl.post(f"{BASE}/{first['id']}/cancel")
    launcher.run_all()
    launcher.immediate = True
    assert dl.post(BASE, json=body()).json()["state"] == "Generated"


def test_only_active_jobs_can_be_cancelled(dl, data):
    job = dl.post(BASE, json=body()).json()
    assert job["state"] == "Generated"
    assert dl.post(f"{BASE}/{job['id']}/cancel").status_code == 409  # RF-43


def test_unknown_job_is_404(dl):
    assert dl.get(f"{BASE}/00000000-0000-0000-0000-000000000000").status_code == 404
    assert dl.get(f"{BASE}/no-es-un-id").status_code == 422


def test_a_failure_while_writing_leaves_the_job_in_error_without_a_partial_file(
    db_engine, clock, cfg, data, monkeypatch
):
    import pathlib

    settings = Settings(_env_file=None, **cfg)
    launcher = Launcher()
    service = build_download_service(db_engine, settings, clock, FakeCaptcha(), launcher)
    monkeypatch.setattr(
        SqlDownloadRepository,
        "batches",
        lambda self, f, size=5000: (_ for _ in ()).throw(RuntimeError("falla")),
    )
    job = service.create(
        "1.1.1.1", "csv", date(2026, 11, 18), date(2026, 11, 18), [], [], [], "bueno"
    )
    done = service.get(job.id)
    assert (
        done.state == "Error" and "No se pudo generar" in done.error and "falla" not in done.error
    )
    folder = pathlib.Path(cfg["downloads_dir"])
    assert not list(folder.glob("*.part")) and not list(folder.glob("*.csv"))


# -- temporales y límites (HU-3.3.3) -------------------------------------------------------------------------------------


def test_only_the_last_file_of_each_person_is_kept(dl, data, cfg):
    import pathlib

    first = dl.post(BASE, json=body()).json()
    second = dl.post(BASE, json=body(format="json")).json()
    assert dl.get(f"{BASE}/{first['id']}").json()["expired"] is True
    assert dl.get(f"{BASE}/{first['id']}/file").status_code == 410
    assert dl.get(f"{BASE}/{second['id']}/file").status_code == 200
    assert len(list(pathlib.Path(cfg["downloads_dir"]).iterdir())) == 1


def test_files_are_deleted_after_twelve_hours(dl, data, clock, cfg):
    import pathlib

    job = dl.post(BASE, json=body()).json()
    clock.advance(hours=11, minutes=59)
    assert dl.get(f"{BASE}/{job['id']}/file").status_code == 200
    clock.advance(minutes=2)
    status = dl.get(f"{BASE}/{job['id']}").json()
    assert status["expired"] is True and status["filename"] is None and status["size_bytes"] is None
    assert dl.get(f"{BASE}/{job['id']}/file").status_code == 410
    assert list(pathlib.Path(cfg["downloads_dir"]).iterdir()) == []  # se eliminó del servidor


def test_each_person_is_limited_to_five_files_per_hour(dl, data, clock):
    for _ in range(5):
        assert dl.post(BASE, json=body()).status_code == 202
    blocked = dl.post(BASE, json=body())
    assert (
        blocked.status_code == 429
        and int(blocked.headers["Retry-After"]) > 0
        and "límite" in blocked.json()["detail"]
    )
    clock.advance(hours=1, minutes=1)
    assert dl.post(BASE, json=body()).status_code == 202


def test_downloads_per_hour_are_limited_too(api, clock, launcher, tmp_path, data):
    settings = Settings(
        _env_file=None,
        session_cookie_secure=False,
        downloads_dir=str(tmp_path / "d"),
        downloads_max_downloads_per_hour=3,
    )
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[deps.get_clock] = lambda: clock
    app.dependency_overrides[deps.get_download_launcher] = lambda: launcher
    job = api.post(BASE, json=body()).json()
    assert [api.get(f"{BASE}/{job['id']}/file").status_code for _ in range(4)] == [
        200,
        200,
        200,
        429,
    ]


def test_limits_are_per_ip(db_engine, clock, cfg, data):
    settings = Settings(_env_file=None, **cfg)
    service = build_download_service(db_engine, settings, clock, FakeCaptcha(), Launcher())
    args = (date(2026, 11, 18), date(2026, 11, 18), [], [], [], "bueno")
    for _ in range(5):
        service.create("10.0.0.1", "csv", *args)
    from app.core.exceptions import RateLimitedError

    with pytest.raises(RateLimitedError):
        service.create("10.0.0.1", "csv", *args)
    assert (
        service.create("10.0.0.2", "csv", *args).state == "Generated"
    )  # otra IP no se ve afectada


def test_the_ip_is_stored_hashed(db_engine, clock, cfg, data):
    service = build_download_service(
        db_engine, Settings(_env_file=None, **cfg), clock, FakeCaptcha(), Launcher()
    )
    job = service.create(
        "203.0.113.9", "csv", date(2026, 11, 18), date(2026, 11, 18), [], [], [], "bueno"
    )
    assert len(job.ip_hash) == 64 and "203.0.113.9" not in job.ip_hash
    with db_engine.connect() as conn:
        text = " ".join(str(tuple(r)) for r in conn.execute(sa.select(t.descarga_acceso)))
    assert "203.0.113.9" not in text


def test_a_job_interrupted_by_a_restart_becomes_an_error(db_engine, clock, cfg, data):
    launcher = Launcher(immediate=False)
    service = build_download_service(
        db_engine, Settings(_env_file=None, **cfg), clock, FakeCaptcha(), launcher
    )
    job = service.create(
        "1.1.1.1", "csv", date(2026, 11, 18), date(2026, 11, 18), [], [], [], "bueno"
    )
    SqlDownloadRepository(db_engine).update(job.id, clock(), state="Generating")
    assert service.fail_interrupted() == 1
    done = service.get(job.id)
    assert done.state == "Error" and "reinici" in done.error


def test_a_path_outside_the_downloads_folder_is_never_served(db_engine, clock, cfg, data, tmp_path):
    service = build_download_service(
        db_engine, Settings(_env_file=None, **cfg), clock, FakeCaptcha(), Launcher()
    )
    job = service.create(
        "1.1.1.1", "csv", date(2026, 11, 18), date(2026, 11, 18), [], [], [], "bueno"
    )
    outside = tmp_path / "secreto.txt"
    outside.write_text("no debe salir")
    SqlDownloadRepository(db_engine).update(job.id, clock(), path=str(outside))
    from app.downloads.service import GoneError

    with pytest.raises(GoneError):
        service.file_for_download(job.id, "1.1.1.1")


def test_orphan_files_older_than_twelve_hours_are_removed(db_engine, clock, cfg, data):
    import os
    import pathlib

    service = build_download_service(
        db_engine, Settings(_env_file=None, **cfg), clock, FakeCaptcha(), Launcher()
    )
    folder = pathlib.Path(cfg["downloads_dir"])
    folder.mkdir(parents=True)
    orphan = folder / "huerfano.csv"
    orphan.write_text("x")
    old = (clock() - timedelta(hours=13)).timestamp()
    os.utime(orphan, (old, old))
    service.purge_expired()
    assert not orphan.exists()
