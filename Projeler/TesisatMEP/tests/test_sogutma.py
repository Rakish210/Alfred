"""Soğutma hesaplayıcısı testleri: tipik, sınır, hatalı girdi."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.calc.sogutma import SogutmaCalculator
from app.schemas.modules import SogutmaInput


def test_typical_cooling_load_and_cop(check_result) -> None:
    result = SogutmaCalculator().calculate(SogutmaInput())
    check_result(result, "sogutma")
    load = next(row.value for row in result.results if row.parameter == "Soğutma yükü")
    power = next(row.value for row in result.results if row.parameter == "Elektrik gücü")
    assert load == pytest.approx(20.0)
    assert power == pytest.approx(20.0 / 3.0, abs=1e-3)


def test_boundary_low_cop_warns(check_result) -> None:
    result = SogutmaCalculator().calculate(SogutmaInput(cop=1.0))
    check_result(result, "sogutma")
    assert any(issue.code == "low_cop" for issue in result.issues)


def test_no_cooling_demand_warns(check_result) -> None:
    result = SogutmaCalculator().calculate(
        SogutmaInput(indoor_temp_c=24.0, outdoor_temp_c=20.0)
    )
    check_result(result, "sogutma")
    assert any(issue.code == "no_cooling_demand" for issue in result.issues)


def test_schema_rejects_zero_cop() -> None:
    with pytest.raises(ValidationError):
        SogutmaInput(cop=0.0)
