"""HU-2.2.4: validar y corregir la marca de tiempo."""

from datetime import datetime, timedelta, timezone

import pytest

from app.ingestion.timestamps import DEFAULT_TOLERANCE, resolve_timestamp

NOW = datetime(2026, 10, 26, 14, 30, 5, tzinfo=timezone.utc)


def test_iso_8601_utc_is_accepted_as_it_comes():
    result = resolve_timestamp("2026-10-26T14:30:00Z", NOW)
    assert result.instant == datetime(2026, 10, 26, 14, 30, 0, tzinfo=timezone.utc)
    assert result.corrected is False
    assert result.reason is None


def test_fractional_seconds_are_accepted():
    result = resolve_timestamp("2026-10-26T14:30:00.250Z", NOW)
    assert not result.corrected
    assert result.instant.microsecond == 250000


def test_a_legible_but_different_format_is_converted_and_marked():
    """El ejemplo de la historia: 26/10/2026 14:30:00."""
    result = resolve_timestamp("26/10/2026 14:30:00", NOW)
    assert result.instant == datetime(2026, 10, 26, 14, 30, 0, tzinfo=timezone.utc)
    assert result.corrected is True
    assert result.reason == "converted"


@pytest.mark.parametrize(
    "raw",
    [
        "2026-10-26 14:30:00",  # sin zona horaria: se interpreta como UTC
        "2026-10-26T09:30:00-05:00",  # con desfase
        "26-10-2026 14:30:00",
        "1793025000",  # segundos desde 1970 (2026-10-26T14:30:00Z)
    ],
)
def test_other_legible_formats_are_converted(raw):
    result = resolve_timestamp(raw, NOW)
    assert result.corrected is True
    assert result.reason == "converted"
    assert result.instant == datetime(2026, 10, 26, 14, 30, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize("raw", ["ayer a las tres", "not-a-date", "31/31/2026", "", "   "])
def test_an_unreadable_timestamp_uses_the_arrival_time(raw):
    result = resolve_timestamp(raw, NOW)
    assert result.instant == NOW
    assert result.corrected is True
    assert result.reason == "unreadable"


def test_a_timestamp_in_the_future_is_replaced():
    result = resolve_timestamp("2031-01-01T00:00:00Z", NOW)
    assert result.instant == NOW
    assert (result.corrected, result.reason) == (True, "out_of_tolerance")


def test_a_very_old_timestamp_is_replaced():
    result = resolve_timestamp("2026-10-23T14:30:00Z", NOW)  # 3 días atrás
    assert result.instant == NOW
    assert result.reason == "out_of_tolerance"


def test_tolerance_boundaries():
    inside = (NOW - DEFAULT_TOLERANCE).strftime("%Y-%m-%dT%H:%M:%SZ")
    outside = (NOW - DEFAULT_TOLERANCE - timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    assert resolve_timestamp(inside, NOW).corrected is False
    assert resolve_timestamp(outside, NOW).reason == "out_of_tolerance"


def test_the_tolerance_is_configurable():
    raw = (NOW - timedelta(minutes=8)).strftime("%Y-%m-%dT%H:%M:%SZ")
    assert resolve_timestamp(raw, NOW).reason == "out_of_tolerance"
    assert not resolve_timestamp(raw, NOW, tolerance=timedelta(minutes=10)).corrected


def test_the_original_text_is_kept_for_the_alert():
    assert resolve_timestamp("ayer a las tres", NOW).raw == "ayer a las tres"


def test_an_implausible_year_is_unreadable():
    assert resolve_timestamp("0001-01-01T00:00:00Z", NOW).reason == "unreadable"
