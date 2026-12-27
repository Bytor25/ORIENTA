import os

# Las pruebas nunca envían eventos a Sentry, aunque backend/.env tenga un DSN.
os.environ["SENTRY_DSN"] = ""

from datetime import UTC, datetime, timedelta

# Las pruebas no deben tocar Infisical ni una base real aunque el .env local los configure.
os.environ.update({"INFISICAL_CLIENT_ID": "", "DB_HOST": "", "DATABASE_URL": ""})

import pytest
from fastapi.testclient import TestClient

from app.api import deps
from app.auth import passwords
from app.auth.service import AuthService
from app.auth.store import AdminStore
from app.config.settings import Settings, get_settings
from app.db import tables as t
from app.db.seed import seed_catalog
from app.db.store import SqlStore, create_engine_from_url
from app.ingestion.topics import readings_topic
from app.main import app
from app.stations.broker import StationCredentials
from app.stations.geocoding import Place
from app.stations.models import AreaBounds
from app.stations.repository import SqlStationRepository
from app.stations.service import StationAdminService

ADMIN_EMAIL = "admin@ejemplo.org"
ADMIN_PASSWORD = "Clave-Segura-1"


@pytest.fixture(scope="session", autouse=True)
def _fast_password_hashing():
    """Argon2 con costo mínimo: solo para que las pruebas no tarden."""
    passwords.use_fast_hasher_for_tests()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


# -- base de datos y servicios (SQLite en memoria) ---------------------------------


class Clock:
    def __init__(self):
        self.now = datetime(2026, 11, 18, 14, 0, 0, tzinfo=UTC)

    def __call__(self):
        return self.now

    def advance(self, **kwargs):
        self.now += timedelta(**kwargs)


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def db_engine():
    engine = create_engine_from_url("sqlite+pysqlite:///:memory:")
    t.metadata.create_all(engine)
    with engine.begin() as conn:
        seed_catalog(conn)
    yield engine
    engine.dispose()  # cierra las conexiones: evita avisos de recursos sin cerrar


class FakeBroker:
    """Registra lo que se le pide al bróker; puede fallar a voluntad."""

    def __init__(self):
        self.calls: list[tuple[str, str]] = []
        self.fail_create = False

    def create_credentials(self, code):
        self.calls.append(("create", code))
        if self.fail_create:
            raise RuntimeError("el bróker no responde")
        return StationCredentials(code, f"clave-de-{code}", readings_topic(code), True)

    def regenerate_credentials(self, code):
        self.calls.append(("regenerate", code))
        n = sum(1 for c in self.calls if c == ("regenerate", code))
        return StationCredentials(code, f"clave-nueva-{n}-de-{code}", readings_topic(code), True)

    def suspend(self, code):
        self.calls.append(("suspend", code))

    def resume(self, code):
        self.calls.append(("resume", code))

    def revoke(self, code):
        self.calls.append(("revoke", code))


@pytest.fixture
def broker() -> FakeBroker:
    return FakeBroker()


class FakeGeocoder:
    def __init__(self):
        self.searches: list[str] = []

    def search(self, query):
        self.searches.append(query)
        return [Place(6.1552, -75.3738, "Rionegro, Antioquia, Colombia")]

    def reverse(self, latitude, longitude):
        return Place(latitude, longitude, "Calle 1, Rionegro") if 5 < latitude < 7 else None


@pytest.fixture
def geocoder() -> FakeGeocoder:
    return FakeGeocoder()


@pytest.fixture
def auth_service(db_engine, clock) -> AuthService:
    return AuthService(AdminStore(db_engine), now_fn=clock)


@pytest.fixture
def admin(auth_service):
    """Un administrador activo ya creado."""
    record = auth_service.create_admin("Ana Pérez", ADMIN_EMAIL, ADMIN_PASSWORD)
    from app.auth.service import AdminPrincipal

    return AdminPrincipal(record.id, record.name, record.email)


@pytest.fixture
def station_service(db_engine, broker, auth_service, clock) -> StationAdminService:
    return StationAdminService(
        SqlStationRepository(db_engine),
        broker,
        SqlStore(db_engine, now_fn=clock),
        auth_service,
        area=AreaBounds(),
        now_fn=clock,
    )


@pytest.fixture
def api(db_engine, broker, geocoder, clock):
    """Cliente HTTP con la base de datos de pruebas, sin cookie ``Secure`` (http)."""
    settings = Settings(_env_file=None, session_cookie_secure=False)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[deps.get_engine] = lambda: db_engine
    app.dependency_overrides[deps.get_broker_admin] = lambda: broker
    app.dependency_overrides[deps.get_geocoder] = lambda: geocoder
    test_client = TestClient(app)
    yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def admin_api(api, admin):
    """Cliente HTTP con la sesión de un administrador iniciada."""
    response = api.post(
        "/api/v1/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    assert response.status_code == 200
    api.headers["X-Requested-With"] = "pruebas"
    return api
