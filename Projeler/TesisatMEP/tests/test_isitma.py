"""Isıtma hesaplayıcısı testleri: tipik, sınır, hatalı girdi."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.calc.isitma import IsitmaCalculator
from app.schemas.common import Severity
from app.schemas.modules import IsitmaInput


def test_typical_heat_loss(check_result) -> None:
    result = IsitmaCalculator().calculate(IsitmaInput())
    check_result(result, "isitma")
    heat = next(row.value for row in result.results if row.parameter == "Isı kaybı")
    assert heat == pytest.approx(7.0)


def test_boundary_small_area(check_result) -> None:
    result = IsitmaCalculator().calculate(IsitmaInput(area_m2=1.0))
    check_result(result, "isitma")
    radiators = [item for item in result.bom if item.name == "Radyatör"]
    assert radiators and radiators[0].quantity == pytest.approx(1.0)


def test_invalid_temperature_difference_stops(check_result) -> None:
    result = IsitmaCalculator().calculate(
        IsitmaInput(supply_temp_c=20.0, return_temp_c=15.0, room_temp_c=25.0)
    )
    assert any(issue.code == "invalid_delta_t" for issue in result.issues)
    assert all(issue.severity == Severity.ERROR for issue in result.issues)
    assert result.results == []


def test_schema_rejects_zero_area() -> None:
    with pytest.raises(ValidationError):
        IsitmaInput(area_m2=0.0)
