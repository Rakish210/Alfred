"""Diğer tesisat kalemleri için genel hesaplayıcı."""
from __future__ import annotations

from app.calc.base import (
    BOM_NAMES,
    MM_PER_M,
    PI,
    RHO_WATER,
    STD_DARCY,
    add_bom_if_positive,
    add_error,
    finalize,
    require_positive,
)
from app.schemas.common import CalculationResult
from app.schemas.modules import DigerInput


class DigerCalculator:
    """Genel hat uzunluğu, hacmi ve tahmini kütlesini hesaplar."""

    def calculate(self, inp: DigerInput, scenario: str = "default") -> CalculationResult:
        """Genel kalem için adım adım hesap üretir."""
        result = CalculationResult(module="diger", scenario=scenario)
        if not self._validate(result, inp):
            return result
        diameter_m = inp.diameter_mm / MM_PER_M
        area = PI * diameter_m**2 / 4
        total_length = inp.quantity * inp.length_m
        volume = area * total_length
        mass = volume * RHO_WATER
        result.add_step(
            "Genel hat hesabı", "V = π·D²/4 · L · n; m = ρ·V",
            {"D_mm": inp.diameter_mm, "L_m": inp.length_m, "n": inp.quantity},
            {"A_m2": area, "L_toplam_m": total_length, "V_m3": volume, "m_kg": mass},
            inp.note,
        )
        result.add_result("Toplam uzunluk", round(total_length, 3), "m", STD_DARCY, inp.note)
        result.add_result("Hat hacmi", round(volume, 6), "m³", STD_DARCY, inp.note)
        result.add_result("Tahmini kütle", round(mass, 3), "kg", STD_DARCY, inp.note)
        add_bom_if_positive(result, inp.kind, BOM_NAMES["pipe"], "adet", inp.quantity, STD_DARCY, inp.note)
        return finalize("diger", result)

    def _validate(self, result: CalculationResult, inp: DigerInput) -> bool:
        """Miktar ve çapı kontrol eder; uzunluk sıfır olabilir."""
        values = [("quantity", inp.quantity), ("diameter_mm", inp.diameter_mm)]
        ok = all([require_positive(result, key, float(value)) for key, value in values])
        if inp.length_m < 0:
            add_error(result, "invalid_length", f"Uzunluk negatif olamaz: {inp.length_m}.", "Uzunluğu sıfır veya pozitif girin.")
            ok = False
        return ok
