"""Genel (diğer) hesaplayıcı testleri: tipik, sınır, hatalı girdi."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.calc.diger import DigerCalculator
from app.schemas.modules import DigerInput


def test_typical_general_item(check_result) -> None:
    result = DigerCalculator().calculate(
        DigerInput(quantity=3.0, length_m=10.0, diameter_mm=50.0)
    )
    check_result(result, "diger")
    length = next(row.value for row in result.results if row.parameter == "Toplam uzunluk")
    assert length == pytest.approx(30.0)


def test_boundary_zero_length(check_result) -> None:
    result = DigerCalculator().calculate(DigerInput(length_m=0.0))
    check_result(result, "diger")
    volume = next(row.value for row in result.results if row.parameter == "Hat hacmi")
    assert volume == pytest.approx(0.0)
    assert all(item.quantity > 0 for item in result.bom)


def test_schema_rejects_negative_quantity() -> None:
    with pytest.raises(ValidationError):
        DigerInput(quantity=-1.0)
