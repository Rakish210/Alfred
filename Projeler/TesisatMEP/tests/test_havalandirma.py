"""Havalandırma hesaplayıcısı testleri: tipik, sınır, hatalı girdi."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.calc.havalandirma import HavalandirmaCalculator
from app.schemas.common import Severity
from app.schemas.modules import HavalandirmaInput


def test_typical_air_flow(check_result) -> None:
    result = HavalandirmaCalculator().calculate(HavalandirmaInput())
    check_result(result, "havalandirma")
    flow = next(row.value for row in result.results if row.parameter == "Hava debisi")
    assert flow == pytest.approx(1000.0 * 2.0 / 3600.0, abs=1e-3)


def test_boundary_zero_fittings_and_occupants(check_result) -> None:
    result = HavalandirmaCalculator().calculate(
        HavalandirmaInput(fitting_count=0, occupants=0, outdoor_air_ratio=0.0)
    )
    check_result(result, "havalandirma")
    assert all(item.quantity > 0 for item in result.bom)


def test_invalid_air_changes_stops(check_result) -> None:
    result = HavalandirmaCalculator().calculate(
        HavalandirmaInput(air_changes_per_hour=0.0)
    )
    assert any(issue.code == "invalid_air_changes_per_hour" for issue in result.issues)
    assert all(issue.severity == Severity.ERROR for issue in result.issues)
    assert result.results == []


def test_insufficient_outdoor_air_warns(check_result) -> None:
    result = HavalandirmaCalculator().calculate(
        HavalandirmaInput(occupants=1000, outdoor_air_ratio=0.01)
    )
    check_result(result, "havalandirma")
    assert any(issue.code == "outdoor_air_insufficient" for issue in result.issues)


def test_schema_rejects_negative_duct_width() -> None:
    with pytest.raises(ValidationError):
        HavalandirmaInput(duct_width_mm=-1.0)
