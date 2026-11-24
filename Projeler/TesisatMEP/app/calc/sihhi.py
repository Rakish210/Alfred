"""Sıhhi tesisat (kullanma suyu) hesaplayıcısı."""
from __future__ import annotations

from app.calc.base import (
    BOM_NAMES,
    LPS_PER_M3S,
    NU_WATER,
    RHO_WATER,
    STD_DARCY,
    STD_ISO5167,
    add_error,
    add_bom_if_positive,
    add_hydraulics,
    add_warning,
    finalize,
    pump_power_kw,
    require_positive,
)
from app.schemas.common import CalculationResult
from app.schemas.modules import SihhiInput


class SihhiCalculator:
    """Kullanma suyu sisteminde debi, kayıp ve pompa gücü hesaplar."""

    def calculate(self, inp: SihhiInput, scenario: str = "default") -> CalculationResult:
        """Tüm hesap adımlarını üretip sonucu crosscheck ile tamamlar."""
        result = CalculationResult(module="sihhi", scenario=scenario)
        if not self._validate(result, inp):
            return result
        flow = self._design_flow(result, inp)
        hyd = add_hydraulics(
            result, flow, inp.pipe_diameter_mm, inp.pipe_length_m,
            NU_WATER, RHO_WATER, STD_DARCY,
        )
        static_head = inp.static_height_m + inp.elevation_m
        result.add_step(
            "Statik yük", "H_st = h_s + h_e",
            {"h_s_m": inp.static_height_m, "h_e_m": inp.elevation_m},
            {"H_st_m": static_head},
        )
        total_head = hyd["hf"] + static_head
        power = pump_power_kw(flow, total_head, inp.pump_efficiency)
        result.add_result("Statik yük", round(static_head, 3), "m ss", STD_DARCY)
        result.add_result("Toplam yük", round(total_head, 3), "m ss", STD_DARCY)
        result.add_result("Pompa gücü", round(power, 3), "kW", STD_DARCY)
        self._add_bom(result, inp, power)
        self._temperature_check(result, inp)
        return finalize("sihhi", result)

    def _validate(self, result: CalculationResult, inp: SihhiInput) -> bool:
        """Girdileri kontrol eder; hata varsa ERROR issue ekler."""
        values = [
            ("fixture_count", inp.fixture_count),
            ("flow_per_fixture_lps", inp.flow_per_fixture_lps),
            ("pipe_diameter_mm", inp.pipe_diameter_mm),
            ("pipe_length_m", inp.pipe_length_m),
        ]
        ok = all([require_positive(result, key, float(value)) for key, value in values])
        if not 0 < inp.pump_efficiency <= 1:
            add_error(
                result, "invalid_pump_efficiency",
                f"Pompa verimi (0,1] aralığında olmalı: {inp.pump_efficiency}.",
                "Pompa verimini 0 ile 1 arasında bir değerle girin.",
            )
            ok = False
        if not 0 < inp.simultaneity <= 1:
            add_error(
                result, "invalid_simultaneity",
                f"Eşzamanlılık katsayısı (0,1] aralığında olmalı: {inp.simultaneity}.",
                "Eşzamanlılık katsayısını 0 ile 1 arasında bir değerle girin.",
            )
            ok = False
        return ok

    def _design_flow(self, result: CalculationResult, inp: SihhiInput) -> float:
        """Tasarım debisini hesaplar ve ara sonuç üretir [m³/s]."""
        flow_lps = inp.fixture_count * inp.flow_per_fixture_lps * inp.simultaneity
        flow = flow_lps / LPS_PER_M3S
        result.add_step(
            "Tasarım debisi", "Q = n · q_f · s",
            {"n": inp.fixture_count, "q_f_L_s": inp.flow_per_fixture_lps, "s": inp.simultaneity},
            {"Q_L_s": flow_lps, "Q_m3_s": flow},
        )
        result.add_result("Tasarım debisi", round(flow_lps, 3), "L/s", STD_ISO5167)
        return flow

    def _add_bom(self, result: CalculationResult, inp: SihhiInput, power: float) -> None:
        """Boru ve pompa kalemlerini BOM'a ekler."""
        add_bom_if_positive(result, BOM_NAMES["pipe"], inp.material, "m", inp.pipe_length_m, STD_DARCY)
        add_bom_if_positive(result, BOM_NAMES["pump"], BOM_NAMES["pump"], "adet", 1 if power > 0 else 0, STD_DARCY, f"{power:.2f} kW")

    def _temperature_check(self, result: CalculationResult, inp: SihhiInput) -> None:
        """Talep sıcaklığı besleme altındaysa uyarı üretir."""
        if inp.demand_temp_c <= inp.supply_temp_c:
            add_warning(
                result, "supply_below_demand",
                f"Talep sıcaklığı ({inp.demand_temp_c} °C) besleme sıcaklığının üstünde olmalı.",
                "Talep sıcaklığını yükseltin veya besleme sıcaklığını düşürün.",
            )
