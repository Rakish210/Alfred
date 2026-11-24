"""Yangın sprinkler hesaplayıcısı testleri: tipik, sınır, hatalı girdi."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.calc.yangin import HAZARD_CLASSES, YanginCalculator
from app.schemas.modules import YanginInput


def test_typical_design_flow(check_result) -> None:
    result = YanginCalculator().calculate(YanginInput())
    check_result(result, "yangin")
    flow = next(row.value for row in result.results if row.parameter == "Tasarım debisi")
    assert flow == pytest.approx(640.0)


def test_boundary_minimum_density(check_result) -> None:
    result = YanginCalculator().calculate(
        YanginInput(design_density_mm_min=4.0, design_area_m2=80.0)
    )
    check_result(result, "yangin")
    flow = next(row.value for row in result.results if row.parameter == "Tasarım debisi")
    assert flow == pytest.approx(320.0)
    assert HAZARD_CLASSES


def test_unknown_hazard_class_warns(check_result) -> None:
    result = YanginCalculator().calculate(YanginInput(hazard_class="BILINMEZ"))
    check_result(result, "yangin")
    assert any(issue.code == "unknown_hazard_class" for issue in result.issues)


def test_schema_rejects_zero_density() -> None:
    with pytest.raises(ValidationError):
        YanginInput(design_density_mm_min=0.0)
