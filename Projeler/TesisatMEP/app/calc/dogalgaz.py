"""Doğalgaz tesisatı basınç kaybı hesaplayıcısı (TS 7363 mantığı)."""
from __future__ import annotations

from app.calc.base import (
    ALTITUDE_SCALE_M,
    BOM_NAMES,
    G,
    GAS_LHV_KWH_M3,
    M3H_PER_M3S,
    MM_PER_M,
    NU_GAS,
    PA_PER_MBAR,
    RHO_GAS,
    STD_7363,
    STD_805,
    add_bom_if_positive,
    add_error,
    add_warning,
    darcy_friction_factor,
    darcy_head_loss,
    finalize,
    require_positive,
    reynolds_number,
    velocity_from_flow,
)
from app.schemas.common import CalculationResult
from app.schemas.modules import DogalgazInput

GAS_TYPES: frozenset[str] = frozenset({"doğalgaz", "dogalgaz", "lpg", "natural gas"})


class DogalgazCalculator:
    """Gaz debisi, hat basınç kaybı ve irtifa düzeltmesi hesaplar."""

    def calculate(self, inp: DogalgazInput, scenario: str = "default") -> CalculationResult:
        """Doğalgaz hattının adım adım hesabını üretir."""
        result = CalculationResult(module="dogalgaz", scenario=scenario)
        if not self._validate(result, inp):
            return result
        flow_m3h = self._gas_flow(result, inp)
        flow_m3s = flow_m3h / M3H_PER_M3S
        diameter_m = inp.pipe_diameter_mm / MM_PER_M
        velocity = velocity_from_flow(flow_m3s, diameter_m)
        re = reynolds_number(velocity, diameter_m, NU_GAS)
        friction = darcy_friction_factor(re)
        head_loss = darcy_head_loss(friction, inp.pipe_length_m, diameter_m, velocity)
        drop_mbar = head_loss * RHO_GAS * G / PA_PER_MBAR
        effective_inlet = self._altitude_adjust(result, inp)
        result.add_step(
            "Hat basınç kaybı", "Δp = ρ·g·f·(L/D)·v²/(2g)",
            {"L_m": inp.pipe_length_m, "D_mm": inp.pipe_diameter_mm, "v_m_s": velocity},
            {"Re": re, "f": friction, "dp_mbar": drop_mbar, "gaz_hizi": velocity}, STD_7363,
        )
        result.add_result("Gaz hızı", round(velocity, 3), "m/s", STD_7363)
        result.add_result("Basınç kaybı", round(drop_mbar, 3), "mbar", STD_7363)
        result.add_result("Efektif giriş basıncı", round(effective_inlet, 3), "mbar", STD_805)
        self._pressure_checks(result, inp, drop_mbar, effective_inlet)
        self._add_bom(result, inp)
        return finalize("dogalgaz", result)

    def _validate(self, result: CalculationResult, inp: DogalgazInput) -> bool:
        """Girdileri ve gaz tipini kontrol eder."""
        values = [
            ("connected_load_kw", inp.connected_load_kw),
            ("pipe_diameter_mm", inp.pipe_diameter_mm),
            ("inlet_pressure_mbar", inp.inlet_pressure_mbar),
            ("pressure_drop_limit_mbar", inp.pressure_drop_limit_mbar),
        ]
        ok = all([require_positive(result, key, float(value)) for key, value in values])
        if inp.pipe_length_m < 0 or inp.altitude_m < 0 or inp.appliance_count < 0:
            add_error(result, "invalid_domain", "Hat boyu, irtifa ve cihaz sayısı negatif olamaz.", "Bu alanları sıfır veya pozitif girin.")
            ok = False
        if inp.gas_type.strip().lower() not in GAS_TYPES:
            add_warning(
                result, "unknown_gas_type",
                f"Gaz tipi tanınmadı: {inp.gas_type}.",
                f"Gaz tipini {', '.join(sorted(GAS_TYPES))} değerlerinden biriyle girin.",
            )
        return ok

    def _gas_flow(self, result: CalculationResult, inp: DogalgazInput) -> float:
        """Bağlı yükten gaz debisini hesaplar [m³/sa]."""
        flow = inp.connected_load_kw / GAS_LHV_KWH_M3
        result.add_step(
            "Gaz debisi", "Q_gaz = Y / H_alt",
            {"load_kW": inp.connected_load_kw, "H_kWh_m3": GAS_LHV_KWH_M3},
            {"Q_m3_h": flow}, STD_7363,
        )
        result.add_result("Gaz debisi", round(flow, 3), "m³/sa", STD_7363)
        return flow

    def _altitude_adjust(self, result: CalculationResult, inp: DogalgazInput) -> float:
        """İrtifa etkisiyle efektif giriş basıncını hesaplar [mbar]."""
        correction = inp.inlet_pressure_mbar * inp.altitude_m / ALTITUDE_SCALE_M
        effective = inp.inlet_pressure_mbar - correction
        result.add_step(
            "İrtifa düzeltmesi", f"p_ef = p_giriş · (1 - h/{ALTITUDE_SCALE_M:g})",
            {"p_mbar": inp.inlet_pressure_mbar, "h_m": inp.altitude_m},
            {"p_ef_mbar": effective}, STD_805,
        )
        return effective

    def _pressure_checks(self, result: CalculationResult, inp: DogalgazInput, drop: float, available: float) -> None:
        """Basınç kaybını sınır ve mevcut basınca göre doğrular."""
        if drop > inp.pressure_drop_limit_mbar:
            add_warning(
                result, "drop_above_limit",
                f"Basınç kaybı ({drop:.2f} mbar) izin verilen sınırı aşıyor.",
                "Boru çapını büyütün veya hattı kısaltın.",
            )
        if drop > available:
            add_error(
                result, "insufficient_pressure",
                f"Basınç kaybı ({drop:.2f} mbar) mevcut giriş basıncını ({available:.2f} mbar) aşıyor.",
                "Boru çapını büyütün, basınç regülatörü ekleyin veya giriş basıncını artırın.",
            )

    def _add_bom(self, result: CalculationResult, inp: DogalgazInput) -> None:
        """Boru, vana, sayaç ve regülatör kalemlerini ekler."""
        add_bom_if_positive(result, BOM_NAMES["pipe"], BOM_NAMES["pipe"], "m", inp.pipe_length_m, STD_7363)
        add_bom_if_positive(result, BOM_NAMES["valve"], BOM_NAMES["valve"], "adet", inp.appliance_count, STD_7363)
        add_bom_if_positive(result, BOM_NAMES["meter"], BOM_NAMES["meter"], "adet", 1, STD_805)
        add_bom_if_positive(result, BOM_NAMES["regulator"], BOM_NAMES["regulator"], "adet", 1, STD_805)
