"""Havalandırma hesaplayıcısı (ASHRAE 62.1 mantığı ve kanal boyutlandırma)."""
from __future__ import annotations

from app.calc.base import (
    AIR_LPS_PER_PERSON,
    BOM_NAMES,
    EPSILON,
    G,
    LOCAL_LOSS_K,
    LPS_PER_M3S,
    M3H_PER_M3S,
    MM_PER_M,
    NU_AIR,
    RHO_AIR,
    STD_ASHRAE62,
    W_PER_KW,
    add_bom_if_positive,
    add_error,
    add_warning,
    darcy_friction_factor,
    darcy_head_loss,
    finalize,
    rectangular_equivalent_diameter,
    require_positive,
    reynolds_number,
)
from app.schemas.common import CalculationResult
from app.schemas.modules import HavalandirmaInput


class HavalandirmaCalculator:
    """Hava debisi, eşdeğer çap, kanal kaybı ve fan gücü hesaplar."""

    def calculate(self, inp: HavalandirmaInput, scenario: str = "default") -> CalculationResult:
        """Havalandırma sisteminin adım adım hesabını üretir."""
        result = CalculationResult(module="havalandirma", scenario=scenario)
        if not self._validate(result, inp):
            return result
        flow = self._air_flow(result, inp)
        self._outdoor_air(result, inp, flow)
        width_m = inp.duct_width_mm / MM_PER_M
        height_m = inp.duct_height_mm / MM_PER_M
        diameter = rectangular_equivalent_diameter(width_m, height_m)
        area = width_m * height_m
        velocity = flow / area if area > 0 else 0.0
        re = reynolds_number(velocity, diameter, NU_AIR)
        friction = darcy_friction_factor(re)
        head_loss = darcy_head_loss(friction, inp.duct_length_m, diameter, velocity)
        drop_pa = head_loss * RHO_AIR * G + inp.fitting_count * LOCAL_LOSS_K * RHO_AIR * velocity**2 / 2
        result.add_step(
            "Kanal basınç kaybı", "Δp = ρ·g·hf + ΣK·ρ·v²/2",
            {"L_m": inp.duct_length_m, "fittings": inp.fitting_count, "v_m_s": velocity},
            {"hf_m": head_loss, "dp_Pa": drop_pa, "kanal_hizi": velocity},
            STD_ASHRAE62,
        )
        result.add_result("Eşdeğer çap", round(diameter * MM_PER_M, 1), "mm", STD_ASHRAE62)
        result.add_result("Kanal hızı", round(velocity, 3), "m/s", STD_ASHRAE62)
        result.add_result("Toplam basınç kaybı", round(drop_pa, 2), "Pa", STD_ASHRAE62)
        power = flow * drop_pa / inp.fan_efficiency / W_PER_KW
        result.add_result("Fan gücü", round(power, 3), "kW", STD_ASHRAE62)
        self._add_bom(result, inp, power)
        return finalize("havalandirma", result)

    def _validate(self, result: CalculationResult, inp: HavalandirmaInput) -> bool:
        """Girdileri ve oranları kontrol eder."""
        values = [
            ("room_volume_m3", inp.room_volume_m3),
            ("air_changes_per_hour", inp.air_changes_per_hour),
            ("duct_width_mm", inp.duct_width_mm),
            ("duct_height_mm", inp.duct_height_mm),
        ]
        ok = all([require_positive(result, key, float(value)) for key, value in values])
        if inp.duct_length_m < 0:
            add_error(result, "invalid_duct_length", f"Kanal boyu negatif olamaz: {inp.duct_length_m}.", "Kanal boyunu sıfır veya pozitif girin.")
            ok = False
        if not 0 < inp.fan_efficiency <= 1:
            add_error(result, "invalid_fan_efficiency", f"Fan verimi (0,1] aralığında olmalı: {inp.fan_efficiency}.", "Fan verimini 0 ile 1 arasında girin.")
            ok = False
        if not 0 <= inp.outdoor_air_ratio <= 1:
            add_error(result, "invalid_outdoor_ratio", f"Dış hava oranı [0,1] aralığında olmalı: {inp.outdoor_air_ratio}.", "Dış hava oranını 0 ile 1 arasında girin.")
            ok = False
        if inp.occupants < 0 or inp.fitting_count < 0:
            add_error(result, "invalid_count", "Kişi sayısı ve fitting sayısı negatif olamaz.", "Sayıları sıfır veya pozitif girin.")
            ok = False
        return ok

    def _air_flow(self, result: CalculationResult, inp: HavalandirmaInput) -> float:
        """Hacim ve hava değişim sayısından debiyi hesaplar [m³/s]."""
        flow = inp.room_volume_m3 * inp.air_changes_per_hour / M3H_PER_M3S
        result.add_step(
            "Hava debisi", "Q = V · h / 3600",
            {"V_m3": inp.room_volume_m3, "h_1_h": inp.air_changes_per_hour},
            {"Q_m3_s": flow},
            STD_ASHRAE62,
        )
        result.add_result("Hava debisi", round(flow, 4), "m³/s", STD_ASHRAE62)
        return flow

    def _outdoor_air(self, result: CalculationResult, inp: HavalandirmaInput, flow: float) -> None:
        """Dış hava debisini kontrol eder ve gerekirse uyarı üretir."""
        outdoor = flow * inp.outdoor_air_ratio
        required = inp.occupants * AIR_LPS_PER_PERSON / LPS_PER_M3S
        result.add_step(
            "Dış hava kontrolü", "Q_dış = Q · r; Q_gerekli = n · q_kişi",
            {"r": inp.outdoor_air_ratio, "occupants": inp.occupants},
            {"Q_dis_m3_s": outdoor, "Q_gerekli_m3_s": required},
            STD_ASHRAE62,
        )
        result.add_result("Dış hava debisi", round(outdoor, 4), "m³/s", STD_ASHRAE62)
        if outdoor + EPSILON < required:
            add_warning(
                result, "outdoor_air_insufficient",
                f"Dış hava debisi ({outdoor * LPS_PER_M3S:.1f} L/s) kişi ihtiyacının altında.",
                "Dış hava oranını artırın veya taze hava ünitesi ekleyin.",
            )

    def _add_bom(self, result: CalculationResult, inp: HavalandirmaInput, power: float) -> None:
        """Fan, kanal ve fitting kalemlerini ekler."""
        add_bom_if_positive(result, BOM_NAMES["fan"], BOM_NAMES["fan"], "adet", 1 if power > 0 else 0, STD_ASHRAE62, f"{power:.2f} kW")
        add_bom_if_positive(result, BOM_NAMES["duct"], BOM_NAMES["duct"], "m", inp.duct_length_m, STD_ASHRAE62)
        add_bom_if_positive(result, BOM_NAMES["fitting"], BOM_NAMES["fitting"], "adet", inp.fitting_count, STD_ASHRAE62)
