from datetime import UTC, datetime

import pytest

from app.providers.mock_provider import MockProvider
from app.services.measurement_service import MeasurementService
from app.services.statistics_service import StatisticsService


@pytest.fixture
def provider():
    return MockProvider(datetime(2026, 1, 10, 12, tzinfo=UTC))


@pytest.mark.asyncio
async def test_mock_data_is_reproducible(provider):
    service = MeasurementService(provider)
    first = await service.history("station-center", "24h")
    second = await service.history("station-center", "24h")
    assert first == second
    assert len(first) == 25


@pytest.mark.asyncio
async def test_statistics_service(provider):
    summary = await StatisticsService(provider).dashboard_summary()
    assert summary.total_stations == 4
    assert summary.average_co2 > 0


@pytest.mark.asyncio
async def test_measurement_service_validates_range(provider):
    with pytest.raises(ValueError):
        await MeasurementService(provider).history("station-north", "1y")
