"""Sıhhi tesisat hesaplayıcısı testleri: tipik, sınır, hatalı girdi."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.calc.sihhi import SihhiCalculator
from app.schemas.common import Severity
from app.schemas.modules import SihhiInput


def test_typical_design(check_result) -> None:
    result = SihhiCalculator().calculate(SihhiInput())
    check_result(result, "sihhi")
    flow = next(row.value for row in result.results if row.parameter == "Tasarım debisi")
    assert flow == pytest.approx(2.4)
    assert not any(issue.severity == Severity.ERROR for issue in result.issues)


def test_boundary_high_fixture_count(check_result) -> None:
    result = SihhiCalculator().calculate(
        SihhiInput(fixture_count=1000, simultaneity=1.0), "yogun"
    )
    check_result(result, "sihhi")
    flow = next(row.value for row in result.results if row.parameter == "Tasarım debisi")
    assert flow == pytest.approx(200.0)
    assert result.scenario == "yogun"


def test_invalid_simultaneity_stops_calculation(check_result) -> None:
    result = SihhiCalculator().calculate(SihhiInput(simultaneity=0.0))
    assert any(issue.code == "invalid_simultaneity" for issue in result.issues)
    assert all(issue.severity == Severity.ERROR for issue in result.issues)
    assert result.results == []


def test_supply_below_demand_warns(check_result) -> None:
    result = SihhiCalculator().calculate(
        SihhiInput(supply_temp_c=60.0, demand_temp_c=5.0)
    )
    check_result(result, "sihhi")
    assert any(issue.code == "supply_below_demand" for issue in result.issues)


def test_schema_rejects_negative_diameter() -> None:
    with pytest.raises(ValidationError):
        SihhiInput(pipe_diameter_mm=-5.0)
