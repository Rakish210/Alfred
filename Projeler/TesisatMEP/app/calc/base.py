"""Ortak hesaplama yardımcıları ve isimlendirilmiş mühendislik sabitleri.

Byte-B alanı. Tüm hesaplama modülleri bu modüldeki yardımcıları kullanır;
formül içinde sihirli sayı/string bulunmaz.
"""
from __future__ import annotations

import math
from typing import Any

from app.schemas.common import CalculationResult, Severity

# --- Fiziksel sabitler -------------------------------------------------------
PI: float = math.pi
G: float = 9.81                       # yerçekimi ivmesi [m/s²]
RHO_WATER: float = 1000.0             # su yoğunluğu [kg/m³]
CP_WATER: float = 4186.0              # su özkısı [J/(kg·K)]
NU_WATER: float = 1.0e-6              # su kinematik viskozitesi (~20 °C) [m²/s]
RHO_AIR: float = 1.2                  # hava yoğunluğu [kg/m³]
NU_AIR: float = 1.5e-5                # hava kinematik viskozitesi [m²/s]
RHO_GAS: float = 0.78                 # doğalgaz yoğunluğu [kg/m³]
MU_GAS: float = 1.2e-5                # doğalgaz dinamik viskozitesi [Pa·s]
NU_GAS: float = MU_GAS / RHO_GAS      # doğalgaz kinematik viskozitesi [m²/s]
GAS_LHV_KWH_M3: float = 10.0          # doğalgaz alt ısıl değeri [kWh/m³]
AIR_LPS_PER_PERSON: float = 10.0      # kişi başı dış hava önerisi [L/s]

# --- Birim dönüşümleri -------------------------------------------------------
MM_PER_M: float = 1000.0
LPS_PER_M3S: float = 1000.0
M3H_PER_M3S: float = 3600.0
SEC_PER_MIN: float = 60.0
W_PER_KW: float = 1000.0
PA_PER_MBAR: float = 10.0
MM_MIN_TO_M3S: float = 1.0 / (LPS_PER_M3S * SEC_PER_MIN)

# --- Formül katsayıları ------------------------------------------------------
LAMINAR_RE_LIMIT: float = 2300.0
LAMINAR_FRICTION_K: float = 64.0
SJ_ROUGH_K: float = 3.7
SJ_VISC_K: float = 5.74
SJ_VISC_EXP: float = 0.9
SJ_BASE: float = 0.25
DEFAULT_ROUGHNESS: float = 1.0e-4
RECT_EQ_K: float = 1.30
RECT_EQ_AREA_EXP: float = 0.625
RECT_EQ_SUM_EXP: float = 0.25
LOCAL_LOSS_K: float = 1.2
RADIATOR_W: float = 1500.0
CHILLED_WATER_DT_K: float = 5.0
SPRINKLER_RESIDUAL_M: float = 5.0
ALTITUDE_SCALE_M: float = 8000.0
EPSILON: float = 1.0e-12

# --- Standart adları (madde numarası YOK) -----------------------------------
STD_DARCY = "Darcy-Weisbach"
STD_COLEBROOK = "Colebrook"
STD_12831 = "TS EN 12831"
STD_12845 = "TS EN 12845"
STD_NFPA13 = "NFPA 13"
STD_7363 = "TS 7363"
STD_ASHRAE62 = "ASHRAE 62.1"
STD_805 = "TS EN 805"
STD_ISO5167 = "ISO 5167"

# --- BOM öğe adları ----------------------------------------------------------
BOM_NAMES: dict[str, str] = {
    "pipe": "Boru",
    "pump": "Pompa",
    "fitting": "Fitting",
    "radiator": "Radyatör",
    "fan": "Fan",
    "duct": "Kanal",
    "sprinkler": "Sprinkler",
    "valve": "Vana",
    "meter": "Gaz sayacı",
    "regulator": "Basınç regülatörü",
    "chiller": "Soğutma grubu",
}


def reynolds_number(velocity: float, diameter_m: float, nu: float = NU_WATER) -> float:
    """Reynolds sayısını hesaplar; geçersiz girdide 0 döndürür."""
    if diameter_m <= 0 or velocity <= 0:
        return 0.0
    return velocity * diameter_m / nu


def darcy_friction_factor(re: float, roughness: float = DEFAULT_ROUGHNESS) -> float:
    """Colebrook (Swamee-Jain açık yaklaşımı) ile Darcy sürtünme katsayısı."""
    if re <= 0:
        return 0.0
    if re < LAMINAR_RE_LIMIT:
        return LAMINAR_FRICTION_K / re
    term = roughness / SJ_ROUGH_K + SJ_VISC_K / re**SJ_VISC_EXP
    return SJ_BASE / math.log10(term) ** 2 if term > 0 else SJ_BASE


def velocity_from_flow(flow_m3s: float, diameter_m: float) -> float:
    """Debiden boru içi ortalama hızı hesaplar [m/s]."""
    if diameter_m <= 0:
        return 0.0
    return flow_m3s / (PI * diameter_m**2 / 4)


def darcy_head_loss(friction: float, length_m: float, diameter_m: float, velocity: float) -> float:
    """Darcy-Weisbach sürtünme yük kaybı [m ss]."""
    if diameter_m <= 0 or length_m < 0 or velocity < 0:
        return 0.0
    return friction * (length_m / diameter_m) * velocity**2 / (2 * G)


def rectangular_equivalent_diameter(width_m: float, height_m: float) -> float:
    """Dikdörtgen kanal için eşdeğer hidrolik çap [m]."""
    if width_m <= 0 or height_m <= 0:
        return 0.0
    return RECT_EQ_K * (width_m * height_m) ** RECT_EQ_AREA_EXP / (
        width_m + height_m
    ) ** RECT_EQ_SUM_EXP


def pump_power_kw(flow_m3s: float, head_m: float, efficiency: float) -> float:
    """Pompa/fan mil gücünü kW cinsinden hesaplar."""
    if efficiency <= 0 or flow_m3s <= 0 or head_m <= 0:
        return 0.0
    return RHO_WATER * G * flow_m3s * head_m / efficiency / W_PER_KW


def add_error(result: CalculationResult, code: str, message: str, suggestion: str) -> None:
    """Hata issue'si ekler (hesaplamayı durdurur)."""
    result.add_issue(code=code, severity=Severity.ERROR, message=message, suggestion=suggestion)


def add_warning(result: CalculationResult, code: str, message: str, suggestion: str) -> None:
    """Uyarı issue'si ekler (hesaplama devam eder)."""
    result.add_issue(code=code, severity=Severity.WARNING, message=message, suggestion=suggestion)


def require_positive(result: CalculationResult, parameter: str, value: float) -> bool:
    """Kritik değer pozitif değilse ERROR ekler ve False döndürür."""
    if value > 0:
        return True
    add_error(
        result,
        code=f"invalid_{parameter}",
        message=f"{parameter} sıfırdan büyük olmalı; girilen değer: {value}.",
        suggestion=f"{parameter} için sıfırdan büyük geçerli bir değer girin.",
    )
    return False


def add_hydraulics(
    result: CalculationResult,
    flow_m3s: float,
    diameter_mm: float,
    length_m: float,
    nu: float,
    rho: float,
    standard: str,
    local_fittings: int = 0,
) -> dict[str, float]:
    """Ortak hidrolik adımları ekler ve ara sonuçları sözlük olarak döndürür."""
    diameter_m = diameter_mm / MM_PER_M
    velocity = velocity_from_flow(flow_m3s, diameter_m)
    re = reynolds_number(velocity, diameter_m, nu)
    friction = darcy_friction_factor(re)
    head_loss = darcy_head_loss(friction, length_m, diameter_m, velocity)
    local_pa = local_fittings * LOCAL_LOSS_K * rho * velocity**2 / 2
    total_pa = head_loss * rho * G + local_pa
    result.add_step(
        name="Hidrolik hesap",
        formula="v=Q/A; Re=v·D/ν; f=Colebrook(Re); hf=f·(L/D)·v²/(2g); Δp=ρ·g·hf+ΣK·ρ·v²/2",
        inputs={"Q_m3s": flow_m3s, "D_mm": diameter_mm, "L_m": length_m},
        outputs={
            "v_m_s": velocity,
            "boru_hizi": velocity,
            "Re": re,
            "f": friction,
            "hf_m": head_loss,
            "dp_Pa": total_pa,
            "basinc_dusumu": total_pa / length_m if length_m > 0 else 0.0,
        },
    )
    result.add_result("Boru içi hız", round(velocity, 4), "m/s", standard)
    result.add_result("Reynolds sayısı", round(re, 1), "-", standard)
    result.add_result("Sürtünme katsayısı", round(friction, 5), "-", STD_COLEBROOK)
    result.add_result("Sürtünme yük kaybı", round(head_loss, 3), "m ss", standard)
    return {
        "v": velocity,
        "Re": re,
        "f": friction,
        "hf": head_loss,
        "dp_Pa": total_pa,
    }


def add_bom_if_positive(
    result: CalculationResult,
    name: str,
    material: str,
    unit: str,
    quantity: float,
    standard: str = "",
    note: str = "",
) -> None:
    """Miktar sıfırdan büyükse BOM kalemi ekler (crosscheck uyumu)."""
    if quantity > 0:
        result.add_bom(name, material, unit, quantity, standard, note)


def finalize(module: str, result: CalculationResult) -> CalculationResult:
    """Crosscheck bulgularını result.checks'e ekler ve sonucu döndürür."""
    from app.validation.crosscheck import crosscheck

    result.checks.extend(crosscheck(module, result))
    return result
