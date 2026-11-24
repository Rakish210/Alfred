"""Doğalgaz hesaplayıcısı testleri: tipik, sınır, hatalı girdi."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.calc.dogalgaz import DogalgazCalculator
from app.schemas.modules import DogalgazInput


def test_typical_gas_flow(check_result) -> None:
    result = DogalgazCalculator().calculate(DogalgazInput())
    check_result(result, "dogalgaz")
    flow = next(row.value for row in result.results if row.parameter == "Gaz debisi")
    assert flow == pytest.approx(10.0)


def test_boundary_altitude_correction(check_result) -> None:
    result = DogalgazCalculator().calculate(DogalgazInput(altitude_m=3000.0))
    check_result(result, "dogalgaz")
    inlet = next(
        row.value for row in result.results if row.parameter == "Efektif giriş basıncı"
    )
    assert inlet == pytest.approx(12.5)


def test_unknown_gas_type_warns(check_result) -> None:
    result = DogalgazCalculator().calculate(DogalgazInput(gas_type="BILINMEZ"))
    check_result(result, "dogalgaz")
    assert any(issue.code == "unknown_gas_type" for issue in result.issues)


def test_schema_rejects_zero_inlet_pressure() -> None:
    with pytest.raises(ValidationError):
        DogalgazInput(inlet_pressure_mbar=0.0)
