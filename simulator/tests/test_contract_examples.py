"""Los ejemplos de contracts/mqtt cumplen (o no) el esquema, como se documenta."""

import json

import pytest


def _files(contract_dir, folder):
    return sorted((contract_dir / "examples" / folder).glob("*.json"))


def test_the_examples_exist(contract_dir):
    assert _files(contract_dir, "valid")
    assert _files(contract_dir, "invalid")
    assert _files(contract_dir, "timestamp")


def test_valid_examples_pass_the_schema(contract_dir, validator):
    for path in _files(contract_dir, "valid"):
        message = json.loads(path.read_text(encoding="utf-8"))
        errors = list(validator.iter_errors(message))
        assert errors == [], f"{path.name}: {errors}"


def test_invalid_examples_fail_the_schema(contract_dir, validator):
    for path in _files(contract_dir, "invalid"):
        message = json.loads(path.read_text(encoding="utf-8"))
        assert not validator.is_valid(message), f"{path.name} debería ser inválido"


def test_timestamp_examples_are_structurally_valid(contract_dir, validator):
    """La marca de tiempo no se rechaza en el esquema: la plataforma la
    convierte o la corrige (RN-33)."""
    for path in _files(contract_dir, "timestamp"):
        message = json.loads(path.read_text(encoding="utf-8"))
        assert validator.is_valid(message), path.name


@pytest.mark.parametrize("version", [0, 2, "1"])
def test_other_contract_versions_are_rejected(validator, version):
    message = {
        "v": version,
        "station": "est-001",
        "ts": "2026-11-18T14:30:00Z",
        "sensors": {"am2305b": {"temperature": 22.0, "humidity": 70.5}},
    }
    assert not validator.is_valid(message)


def test_error_code_must_be_a_non_negative_integer(validator):
    base = {"v": 1, "station": "est-001", "ts": "2026-11-18T14:30:00Z"}
    ok = {**base, "sensors": {"honeywell": {"error_code": 2, "pm25": None}}}
    negative = {**base, "sensors": {"honeywell": {"error_code": -1, "pm25": None}}}
    text = {**base, "sensors": {"honeywell": {"error_code": "E2", "pm25": None}}}
    assert validator.is_valid(ok)
    assert not validator.is_valid(negative)
    assert not validator.is_valid(text)
