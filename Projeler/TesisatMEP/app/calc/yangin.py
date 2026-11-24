"""Yangın (sprinkler) hidroliği hesaplayıcısı (TS EN 12845 / NFPA 13)."""
from __future__ import annotations

from app.calc.base import (
    BOM_NAMES,
    LPS_PER_M3S,
    MM_MIN_TO_M3S,
    NU_WATER,
    RHO_WATER,
    SEC_PER_MIN,
    SPRINKLER_RESIDUAL_M,
    STD_12845,
    STD_NFPA13,
    add_bom_if_positive,
    add_error,
    add_hydraulics,
    add_warning,
    finalize,
    pump_power_kw,
    require_positive,
)
from app.schemas.common import CalculationResult
from app.schemas.modules import YanginInput

HAZARD_CLASSES: frozenset[str] = frozenset(
    {"light", "ordinary", "extra", "hafif", "normal", "ağır", "lk1", "lk2", "lk3"}
)


class YanginCalculator:
    """Tasarım debisi, hat kaybı ve yangın pompası gücü hesaplar."""

    def calculate(self, inp: YanginInput, scenario: str = "default") -> CalculationResult:
        """Sprinkler sisteminin adım adım hesabını üretir."""
        result = CalculationResult(module="yangin", scenario=scenario)
        if not self._validate(result, inp):
            return result
        flow = self._design_flow(result, inp)
        hyd = add_hydraulics(
            result, flow, inp.pipe_diameter_mm, inp.pipe_length_m,
            NU_WATER, RHO_WATER, STD_NFPA13,
        )
        total_head = hyd["hf"] + SPRINKLER_RESIDUAL_M
        result.add_step(
            "Artık basınç", "H_top = hf + H_artık",
            {"hf_m": hyd["hf"], "H_artik_m": SPRINKLER_RESIDUAL_M},
            {"H_top_m": total_head}, STD_NFPA13,
        )
        power = pump_power_kw(flow, total_head, inp.pump_efficiency)
        result.add_result("Toplam yük", round(total_head, 3), "m ss", STD_NFPA13)
        result.add_result("Pompa gücü", round(power, 3), "kW", STD_NFPA13)
        self._add_bom(result, inp, power, flow)
        self._hazard_check(result, inp)
        return finalize("yangin", result)

    def _validate(self, result: CalculationResult, inp: YanginInput) -> bool:
        """Girdileri ve pompa verimini kontrol eder."""
        values = [
            ("sprinkler_count", inp.sprinkler_count),
            ("design_density_mm_min", inp.design_density_mm_min),
            ("design_area_m2", inp.design_area_m2),
            ("pipe_diameter_mm", inp.pipe_diameter_mm),
        ]
        ok = all([require_positive(result, key, float(value)) for key, value in values])
        if inp.pipe_length_m < 0:
            add_error(result, "invalid_pipe_length", f"Hat boyu negatif olamaz: {inp.pipe_length_m}.", "Hat boyunu sıfır veya pozitif girin.")
            ok = False
        if not 0 < inp.pump_efficiency <= 1:
            add_error(result, "invalid_pump_efficiency", f"Pompa verimi (0,1] aralığında olmalı: {inp.pump_efficiency}.", "Pompa verimini 0 ile 1 arasında girin.")
            ok = False
        return ok

    def _design_flow(self, result: CalculationResult, inp: YanginInput) -> float:
        """Yoğunluk ve etki alanından tasarım debisini hesaplar [m³/s]."""
        flow = inp.design_density_mm_min * inp.design_area_m2 * MM_MIN_TO_M3S
        flow_lmin = flow * LPS_PER_M3S * SEC_PER_MIN
        per_sprinkler = flow_lmin / inp.sprinkler_count
        result.add_step(
            "Tasarım debisi", "Q = yoğunluk · etki alanı; q_baş = Q/n",
            {"density_mm_min": inp.design_density_mm_min, "area_m2": inp.design_area_m2, "n": inp.sprinkler_count},
            {"Q_L_min": flow_lmin, "q_bas_L_min": per_sprinkler, "Q_m3_s": flow, "tasarim_yogunlugu": inp.design_density_mm_min},
            STD_12845,
        )
        result.add_result("Tasarım debisi", round(flow_lmin, 2), "L/min", STD_NFPA13)
        result.add_result("Başına düşen debi", round(per_sprinkler, 2), "L/min", STD_NFPA13)
        return flow

    def _hazard_check(self, result: CalculationResult, inp: YanginInput) -> None:
        """Tehlike sınıfını doğrular; bilinmeyen sınıf için uyarı üretir."""
        if inp.hazard_class.strip().lower() not in HAZARD_CLASSES:
            add_warning(
                result, "unknown_hazard_class",
                f"Tehlike sınıfı tanınmadı: {inp.hazard_class}.",
                f"Tehlike sınıfını {', '.join(sorted(HAZARD_CLASSES))} değerlerinden biriyle girin.",
            )

    def _add_bom(self, result: CalculationResult, inp: YanginInput, power: float, flow: float) -> None:
        """Sprinkler, boru ve pompa kalemlerini ekler."""
        add_bom_if_positive(result, BOM_NAMES["sprinkler"], BOM_NAMES["sprinkler"], "adet", inp.sprinkler_count, STD_NFPA13)
        add_bom_if_positive(result, BOM_NAMES["pipe"], inp.material, "m", inp.pipe_length_m, STD_12845)
        add_bom_if_positive(result, BOM_NAMES["pump"], BOM_NAMES["pump"], "adet", 1 if power > 0 else 0, STD_NFPA13, f"{power:.2f} kW")
