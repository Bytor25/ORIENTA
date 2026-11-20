"""Métricas de calibración y división por bloques de tiempo (HU-4.1.2, borrador de la Épica 4)."""

import math
from datetime import UTC, datetime, timedelta

import pytest

from app.calibration.alignment import AlignedRow
from app.calibration.metrics import compare, compute_metrics
from app.calibration.split import out_of_range_fraction, split_by_time
from app.core.exceptions import InvalidValidationError

# -- métricas ---------------------------------------------------------------------------------------


def test_a_perfect_sensor_has_r2_one_and_no_error():
    m = compute_metrics([1, 2, 3, 4], [1, 2, 3, 4])
    assert m.r2 == 1 and m.rmse == 0 and m.mae == 0 and m.bias == 0 and m.slope == 1 and m.n == 4


def test_known_values():
    # referencia 1..4, el sensor acierta salvo el último (5 en vez de 4)
    m = compute_metrics([1, 2, 3, 4], [1, 2, 3, 5])
    assert m.r2 == pytest.approx(0.8)  # 1 - 1/5
    assert m.rmse == pytest.approx(0.5)  # sqrt(1/4)
    assert m.mae == pytest.approx(0.25)
    assert m.bias == pytest.approx(0.25)  # sobrestima en promedio
    assert m.slope == pytest.approx(1.3)  # 6,5 / 5


def test_r2_is_against_the_diagonal_not_the_squared_correlation():
    # Un sensor que mide siempre la tercera parte: correlación perfecta, pero lejos de la diagonal.
    m = compute_metrics([3, 6, 9], [1, 2, 3])
    assert m.slope == pytest.approx(1 / 3)
    assert m.r2 == pytest.approx(1 - 56 / 18)  # muy negativo: el R² de una recta de ajuste daría 1
    assert m.r2 < 0


def test_bias_has_a_sign():
    assert compute_metrics([10, 10, 12], [8, 8, 10]).bias == pytest.approx(-2)  # subestima
    assert compute_metrics([10, 10, 12], [12, 12, 14]).bias == pytest.approx(2)  # sobrestima


def test_a_constant_reference_leaves_r2_and_slope_undefined_but_errors_defined():
    m = compute_metrics([5, 5, 5], [4, 5, 6])
    assert m.r2 is None and m.slope is None
    assert m.rmse == pytest.approx(math.sqrt(2 / 3)) and m.bias == pytest.approx(0)


def test_compare_shows_whether_the_calibration_improved_on_the_raw_sensor():
    reference = [10.0, 20.0, 30.0, 40.0]
    raw = [5.0, 9.0, 16.0, 19.0]  # subestima mucho
    calibrated = [10.5, 19.0, 31.0, 39.0]
    result = compare(reference, raw, calibrated)
    assert result.raw.r2 < result.calibrated.r2 <= 1
    assert result.improved_r2 is True
    assert result.calibrated.rmse < result.raw.rmse
    assert compare([5, 5], [1, 2], [3, 4]).improved_r2 is None  # R² no definido


def test_invalid_inputs_are_rejected():
    with pytest.raises(InvalidValidationError):
        compute_metrics([1, 2], [1])
    with pytest.raises(InvalidValidationError):
        compute_metrics([], [])
    with pytest.raises(InvalidValidationError):
        compute_metrics([1, 2], [1, float("nan")])


# -- división por bloques de tiempo ---------------------------------------------------------------------


def rows(n, start=datetime(2026, 11, 1, tzinfo=UTC)):
    return [AlignedRow(start + timedelta(minutes=i), {"x": float(i)}) for i in range(n)]


def test_the_first_block_trains_and_the_last_one_tests_in_time_order():
    split = split_by_time(rows(10), train_fraction=0.7, min_pairs=10)
    assert [r.values["x"] for r in split.train] == [0, 1, 2, 3, 4, 5, 6]
    assert [r.values["x"] for r in split.test] == [7, 8, 9]
    assert max(r.minute for r in split.train) < min(r.minute for r in split.test)  # sin mezclar


def test_the_split_orders_unsorted_rows_by_time():
    shuffled = list(reversed(rows(10)))
    split = split_by_time(shuffled, min_pairs=10)
    assert [r.values["x"] for r in split.test] == [7, 8, 9]


def test_default_split_is_70_30_and_needs_500_pairs():
    split = split_by_time(rows(1000))
    assert len(split.train) == 700 and len(split.test) == 300
    with pytest.raises(InvalidValidationError) as e:
        split_by_time(rows(499))
    assert "500" in e.value.message and "499" in e.value.message


def test_invalid_fractions_are_rejected_and_both_blocks_are_never_empty():
    for bad in (0, 1, -0.1, 1.5):
        with pytest.raises(InvalidValidationError):
            split_by_time(rows(10), train_fraction=bad, min_pairs=2)
    tiny = split_by_time(rows(2), train_fraction=0.99, min_pairs=2)
    assert len(tiny.train) == 1 and len(tiny.test) == 1


def test_out_of_range_fraction_flags_peaks_the_model_never_saw():
    assert out_of_range_fraction([10, 20, 30], [15, 25]) == 0
    assert out_of_range_fraction([10, 20, 30], [5, 25, 35, 28]) == pytest.approx(0.5)
    with pytest.raises(InvalidValidationError):
        out_of_range_fraction([], [1])
