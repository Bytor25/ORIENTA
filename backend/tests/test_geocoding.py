"""Cliente de Nominatim: respuestas, límite de 1 solicitud por segundo y errores. Sin red."""

import httpx
import pytest

from app.core.exceptions import ExternalServiceError
from app.stations.geocoding import DEFAULT_USER_AGENT, NominatimGeocoder


def make(handler, **kwargs):
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return NominatimGeocoder(client=client, **kwargs)


def test_search_parses_places_and_sends_an_identifying_user_agent():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["agent"] = request.headers["user-agent"]
        return httpx.Response(
            200,
            json=[
                {
                    "lat": "6.1552",
                    "lon": "-75.3738",
                    "display_name": "Rionegro, Antioquia, Colombia",
                },
                {"lat": "malo", "lon": "x", "display_name": "ignorado"},
                {"sin": "campos"},
            ],
        )

    places = make(handler).search("Calle 50, Rionegro")
    assert [(p.latitude, p.longitude, p.address) for p in places] == [
        (6.1552, -75.3738, "Rionegro, Antioquia, Colombia")
    ]
    assert seen["agent"] == DEFAULT_USER_AGENT
    assert "countrycodes=co" in seen["url"] and "format=jsonv2" in seen["url"]


def test_user_agent_does_not_carry_personal_or_project_data():
    assert "@" not in DEFAULT_USER_AGENT and "uco" not in DEFAULT_USER_AGENT.lower()


def test_empty_query_makes_no_request():
    def handler(request):  # pragma: no cover - no debe llamarse
        raise AssertionError("no debía hacer una solicitud")

    assert make(handler).search("   ") == []


def test_reverse_returns_the_address_or_none():
    def handler(request: httpx.Request) -> httpx.Response:
        if "lat=6.15" in str(request.url):
            return httpx.Response(200, json={"display_name": "Calle 1, Rionegro"})
        return httpx.Response(200, json={"error": "Unable to geocode"})

    geocoder = make(handler)
    assert geocoder.reverse(6.15, -75.37).address == "Calle 1, Rionegro"
    assert geocoder.reverse(0.0, 0.0) is None


def test_requests_are_spaced_at_least_one_second_apart():
    """Política de uso de Nominatim: máximo 1 solicitud por segundo."""
    clock = {"now": 100.0}
    sleeps: list[float] = []

    def sleep(seconds):
        sleeps.append(seconds)
        clock["now"] += seconds

    geocoder = make(
        lambda request: httpx.Response(200, json=[]),
        monotonic=lambda: clock["now"],
        sleep=sleep,
    )
    geocoder.search("uno")  # primera: sin espera
    clock["now"] += 0.3
    geocoder.search("dos")  # 0,3 s después: espera el resto del segundo
    clock["now"] += 5
    geocoder.search("tres")  # 5 s después: no espera
    assert sleeps == [pytest.approx(0.7)]


@pytest.mark.parametrize(
    "response",
    [httpx.Response(500), httpx.Response(429), httpx.Response(200, content=b"no es json")],
)
def test_service_failures_become_a_502(response):
    with pytest.raises(ExternalServiceError):
        make(lambda request: response).search("Rionegro")


def test_network_errors_become_a_502():
    def handler(request):
        raise httpx.ConnectError("sin red")

    with pytest.raises(ExternalServiceError) as error:
        make(handler).reverse(6.1, -75.3)
    assert error.value.status_code == 502
