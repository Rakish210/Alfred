"""Soğutma yükü ve COP hesaplayıcısı."""
from __future__ import annotations

from app.calc.base import (
    BOM_NAMES,
    CHILLED_WATER_DT_K,
    CP_WATER,
    LPS_PER_M3S,
    NU_WATER,
    RHO_WATER,
    STD_DARCY,
    W_PER_KW,
    add_bom_if_positive,
    add_error,
    add_hydraulics,
    add_warning,
    finalize,
    require_positive,
)
from app.schemas.common import CalculationResult
from app.schemas.modules import SogutmaInput

MIN_COP: float = 2.0
REFRIGERANTS: frozenset[str] = frozenset({"R134a", "R410A", "R32", "R290", "R717"})


class SogutmaCalculator:
    """Soğutma yükü, elektrik gücü, soğutucu debisi ve hat kaybı hesaplar."""

    def calculate(self, inp: SogutmaInput, scenario: str = "default") -> CalculationResult:
        """Soğutma sisteminin adım adım hesabını üretir."""
        result = CalculationResult(module="sogutma", scenario=scenario)
        if not self._validate(result, inp):
            return result
        load_w = self._cooling_load(result, inp)
        power_kw = load_w / inp.cop / W_PER_KW
        result.add_result("Elektrik gücü", round(power_kw, 3), "kW", STD_DARCY)
        mass_flow = load_w / (CP_WATER * CHILLED_WATER_DT_K)
        flow = mass_flow / RHO_WATER
        result.add_step(
            "Soğutucu debisi", "ṁ = Q/(cp·ΔT); V̇ = ṁ/ρ",
            {"Q_W": load_w, "delta_T_K": CHILLED_WATER_DT_K},
            {"m_dot_kg_s": mass_flow, "V_dot_m3_s": flow, "V_dot_L_s": flow * LPS_PER_M3S},
            STD_DARCY,
        )
        add_hydraulics(
            result, flow, inp.pipe_diameter_mm, inp.pipe_length_m,
            NU_WATER, RHO_WATER, STD_DARCY,
        )
        self._add_bom(result, inp, power_kw)
        self._checks(result, inp)
        return finalize("sogutma", result)

    def _validate(self, result: CalculationResult, inp: SogutmaInput) -> bool:
        """Girdileri ve COP değerini kontrol eder."""
        values = [
            ("area_m2", inp.area_m2),
            ("cooling_load_w_m2", inp.cooling_load_w_m2),
            ("cop", inp.cop),
            ("pipe_diameter_mm", inp.pipe_diameter_mm),
        ]
        ok = all([require_positive(result, key, float(value)) for key, value in values])
        if inp.pipe_length_m < 0:
            add_error(result, "invalid_pipe_length", f"Hat boyu negatif: {inp.pipe_length_m}.", "Hat boyunu sıfır veya pozitif girin.")
            ok = False
        return ok

    def _cooling_load(self, result: CalculationResult, inp: SogutmaInput) -> float:
        """Alan ve birim yükten soğutma yükünü hesaplar [W]."""
        load_w = inp.area_m2 * inp.cooling_load_w_m2
        result.add_step(
            "Soğutma yükü", "Q = A · q",
            {"A_m2": inp.area_m2, "q_W_m2": inp.cooling_load_w_m2},
            {"Q_W": load_w, "Q_kW": load_w / W_PER_KW}, STD_DARCY,
        )
        result.add_result("Soğutma yükü", round(load_w / W_PER_KW, 3), "kW", STD_DARCY)
        return load_w

    def _checks(self, result: CalculationResult, inp: SogutmaInput) -> None:
        """COP, sıcaklık farkı ve soğutucu akışkan kontrolleri."""
        if inp.cop < MIN_COP:
            add_warning(result, "low_cop", f"COP ({inp.cop}) verimli çalışma sınırının altında.", "COP değerini yükseltin veya ekipmanı yenileyin.")
        if inp.outdoor_temp_c <= inp.indoor_temp_c:
            add_warning(result, "no_cooling_demand", "Dış sıcaklık iç sıcaklığa eşit veya altında.", "Soğutma ihtiyacını ve sıcaklık girdilerini gözden geçirin.")
        normalized = inp.refrigerant.strip().upper().replace("-", "")
        if normalized not in {item.replace("-", "") for item in REFRIGERANTS}:
            add_warning(result, "unknown_refrigerant", f"Soğutucu akışkan tanınmadı: {inp.refrigerant}.", f"Soğutucu akışkanı {', '.join(sorted(REFRIGERANTS))} listesinden seçin.")

    def _add_bom(self, result: CalculationResult, inp: SogutmaInput, power_kw: float) -> None:
        """Soğutma grubu ve boru kalemlerini ekler."""
        add_bom_if_positive(result, BOM_NAMES["chiller"], BOM_NAMES["chiller"], "adet", 1, STD_DARCY, f"{power_kw:.2f} kW")
