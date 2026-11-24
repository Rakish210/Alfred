"""Isıtma hesaplayıcısı (TS EN 12831 mantığı ile ısı kaybı ve hidrolik)."""
from __future__ import annotations

import math

from app.calc.base import (
    BOM_NAMES,
    CP_WATER,
    LPS_PER_M3S,
    NU_WATER,
    RADIATOR_W,
    RHO_WATER,
    STD_12831,
    W_PER_KW,
    add_bom_if_positive,
    add_error,
    add_hydraulics,
    finalize,
    pump_power_kw,
    require_positive,
)
from app.schemas.common import CalculationResult
from app.schemas.modules import IsitmaInput


class IsitmaCalculator:
    """Isı kaybı, sirkülasyon debisi, kayıp ve pompa gücü hesaplar."""

    def calculate(self, inp: IsitmaInput, scenario: str = "default") -> CalculationResult:
        """Isıtma sisteminin adım adım hesabını üretir."""
        result = CalculationResult(module="isitma", scenario=scenario)
        if not self._validate(result, inp):
            return result
        heat_w = self._heat_loss(result, inp)
        flow = self._flow(result, inp, heat_w)
        hyd = add_hydraulics(
            result, flow, inp.pipe_diameter_mm, inp.pipe_length_m,
            NU_WATER, RHO_WATER, STD_12831,
        )
        power = pump_power_kw(flow, hyd["hf"], inp.pump_efficiency)
        result.add_result("Pompa gücü", round(power, 3), "kW", STD_12831)
        result.add_result("Kat sayısı", inp.floors, "adet", STD_12831)
        self._add_bom(result, inp, heat_w, power)
        return finalize("isitma", result)

    def _validate(self, result: CalculationResult, inp: IsitmaInput) -> bool:
        """Girdileri ve ortalama sıcaklık farkını kontrol eder."""
        values = [
            ("area_m2", inp.area_m2),
            ("heat_loss_w_m2", inp.heat_loss_w_m2),
            ("pipe_diameter_mm", inp.pipe_diameter_mm),
            ("pipe_length_m", inp.pipe_length_m),
        ]
        ok = all([require_positive(result, key, float(value)) for key, value in values])
        if inp.floors < 1:
            add_error(result, "invalid_floors", f"Kat sayısı en az 1 olmalı: {inp.floors}.", "Kat sayısını 1 veya daha büyük girin.")
            ok = False
        if not 0 < inp.pump_efficiency <= 1:
            add_error(result, "invalid_pump_efficiency", f"Pompa verimi (0,1] aralığında olmalı: {inp.pump_efficiency}.", "Pompa verimini 0 ile 1 arasında girin.")
            ok = False
        delta_t = (inp.supply_temp_c + inp.return_temp_c) / 2 - inp.room_temp_c
        if delta_t <= 0:
            add_error(result, "invalid_delta_t", f"Ortalama su-oda sıcaklık farkı pozitif olmalı: {delta_t} K.", "Besleme/geri sıcaklığını oda sıcaklığının üstüne ayarlayın.")
            ok = False
        return ok

    def _heat_loss(self, result: CalculationResult, inp: IsitmaInput) -> float:
        """Toplam ısı kaybını hesaplar [W]."""
        heat_w = inp.area_m2 * inp.heat_loss_w_m2
        result.add_step(
            "Isı kaybı", "Q = A · q",
            {"A_m2": inp.area_m2, "q_W_m2": inp.heat_loss_w_m2},
            {"Q_W": heat_w, "Q_kW": heat_w / W_PER_KW},
            STD_12831,
        )
        result.add_result("Isı kaybı", round(heat_w / W_PER_KW, 3), "kW", STD_12831)
        return heat_w

    def _flow(self, result: CalculationResult, inp: IsitmaInput, heat_w: float) -> float:
        """Sirkülasyon debisini hesaplar [m³/s]."""
        avg_temp = (inp.supply_temp_c + inp.return_temp_c) / 2
        delta_t = avg_temp - inp.room_temp_c
        mass_flow = heat_w / (CP_WATER * delta_t)
        flow = mass_flow / RHO_WATER
        result.add_step(
            "Sirkülasyon debisi", "ṁ = Q/(cp·ΔT); V̇ = ṁ/ρ",
            {"Q_W": heat_w, "delta_T_K": delta_t, "cp_J_kgK": CP_WATER},
            {"m_dot_kg_s": mass_flow, "V_dot_m3_s": flow, "V_dot_L_s": flow * LPS_PER_M3S, "delta_t": inp.supply_temp_c - inp.return_temp_c},
            STD_12831,
        )
        result.add_result("Sirkülasyon debisi", round(flow * LPS_PER_M3S, 3), "L/s", STD_12831)
        return flow

    def _add_bom(self, result: CalculationResult, inp: IsitmaInput, heat_w: float, power: float) -> None:
        """Radyatör, boru ve pompa kalemlerini ekler."""
        radiator_count = math.ceil(heat_w / RADIATOR_W)
        add_bom_if_positive(result, BOM_NAMES["radiator"], BOM_NAMES["radiator"], "adet", radiator_count, STD_12831)
        add_bom_if_positive(result, BOM_NAMES["pipe"], inp.material, "m", inp.pipe_length_m, STD_12831)
        add_bom_if_positive(result, BOM_NAMES["pump"], BOM_NAMES["pump"], "adet", 1 if power > 0 else 0, STD_12831, f"{power:.2f} kW")
