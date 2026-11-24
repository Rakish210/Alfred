"""Hesaplama sonrası çapraz kontroller.

Pompa yeterliliği, debi toplamı, boru/kanal hızı, basınç düşümü ve NPSH
kontrolleri data/constants/acceptance.json kabul aralıklarıyla yapılır.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.core.config import get_default, load_acceptance, normalize_module
from app.core.units import convert
from app.schemas.common import CalculationResult, Issue, Severity

__all__: list[str] = ["crosscheck"]

FLOW_DECLARED_KEYS: tuple[str, ...] = (
    "toplam_debi", "toplam_debi_lps", "declared_flow", "design_flow_lps", "required_flow",
    "tasarım debisi", "sirkülasyon debisi", "hava debisi", "dış hava debisi", "gaz debisi",
)
FLOW_CALCULATED_KEYS: tuple[str, ...] = (
    "hesaplanan_debi", "hesaplanan_toplam_debi", "calculated_flow", "calculated_flow_lps", "flow_total",
    "q_l_s", "q_m3_s", "hesaplanan debi",
)
HEAD_AVAILABLE_KEYS: tuple[str, ...] = (
    "pompa_basinici", "pompa_basinci", "mevcut_basinc", "pump_head", "pump_head_m", "available_head_m", "head_m",
    "pompa basıncı", "mevcut yük", "kullanılabilir yük",
)
HEAD_REQUIRED_KEYS: tuple[str, ...] = (
    "gerekli_basinc", "toplam_basinc_kaybi", "required_head", "required_head_m",
    "head_required_m", "total_head_loss_m", "toplam yük", "gerekli toplam yük",
)
PIPE_VELOCITY_KEYS: tuple[str, ...] = (
    "boru_hizi", "boru_hizi_ms", "pipe_velocity", "pipe_velocity_ms", "v_pipe", "su_hizi",
    "boru içi hız",
)
DUCT_VELOCITY_KEYS: tuple[str, ...] = (
    "kanal_hizi", "kanal_hizi_ms", "duct_velocity", "duct_velocity_ms", "v_duct", "hava_hizi",
    "kanal hızı",
)
PRESSURE_DROP_KEYS: tuple[str, ...] = (
    "basinc_dusumu", "basinc_dusumu_pa_m", "pressure_drop", "pressure_drop_pa_per_m", "delta_p",
)
NPSH_AVAILABLE_KEYS: tuple[str, ...] = (
    "npsh_mevcut", "npsh_mevcut_m", "npsh_available", "npsha", "npsh_available_m",
)
NPSH_REQUIRED_KEYS: tuple[str, ...] = (
    "npsh_gerekli", "npsh_gerekli_m", "npsh_required", "npshr", "npsh_required_m",
)
SPRINKLER_DENSITY_KEYS: tuple[str, ...] = (
    "tasarim_yogunlugu", "sprinkler_density", "design_density", "design_density_mm_min",
)
GAS_VELOCITY_KEYS: tuple[str, ...] = ("gaz_hizi", "gas_velocity", "gas_velocity_ms", "v_gas", "gaz hızı")
DT_KEYS: tuple[str, ...] = (
    "sicaklik_farki", "sıcaklık_farkı", "delta_t", "dt", "temperature_difference",
)

# Debi birim yazımları (m³/sa, L/dk, Q_L_s vb.) merkezi dönüşüm tablosuna eşlenir.
FLOW_UNITS: dict[str, str] = {
    "l/s": "L/s", "l_s": "L/s", "lps": "L/s", "l/dk": "L/min", "l/min": "L/min",
    "l_min": "L/min", "l/h": "L/h", "m3/s": "m3/s", "m³/s": "m3/s", "m3_s": "m3/s",
    "m3/h": "m3/h", "m³/h": "m3/h", "m³/sa": "m3/h", "m3_h": "m3/h",
}


def _error(code: str, message: str, suggestion: str) -> Issue:
    """Hata seviyesinde Issue üretir."""
    return Issue(code=code, severity=Severity.ERROR, message=message, suggestion=suggestion)


def _warn(code: str, message: str, suggestion: str) -> Issue:
    """Uyarı seviyesinde Issue üretir."""
    return Issue(code=code, severity=Severity.WARNING, message=message, suggestion=suggestion)


def _number(value: Any) -> float | None:
    """Değeri sayıya çevirir; mümkün değilse None döndürür."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _value(result: CalculationResult, keys: tuple[str, ...]) -> float | None:
    """Sonuç satırlarında ve adım çıktılarında anahtar arar."""
    aliases: set[str] = {key.casefold() for key in keys}
    for row in result.results:
        if row.parameter.casefold() in aliases:
            return _number(row.value)
    for step in result.steps:
        for key, value in step.outputs.items():
            if str(key).casefold() in aliases:
                return _number(value)
    return None


def _range_text(criteria: dict[str, Any]) -> str:
    """Kabul kriterini okunur aralık metnine dönüştürür."""
    standard: str = str(criteria.get("standard", ""))
    suffix: str = f" ({standard})" if standard else ""
    return f"{criteria.get('min')}-{criteria.get('max')} {criteria.get('unit', '')}{suffix}"


def _check_range(
    result: CalculationResult,
    keys: tuple[str, ...],
    criterion: str,
    code: str,
    label: str,
) -> list[Issue]:
    """Tek bir değeri kabul aralığıyla karşılaştırır."""
    value: float | None = _value(result, keys)
    if value is None:
        return []
    limits: dict[str, Any] = load_acceptance(criterion)
    if limits["min"] <= value <= limits["max"]:
        return []
    message = f"{label} değeri {value:.3g} {limits.get('unit', '')}, kabul aralığının dışında."
    suggestion = f"{label} değerini {_range_text(limits)} aralığına getirin."
    return [_warn(code, message, suggestion)]


def _generic(module: str, result: CalculationResult) -> list[Issue]:
    """Modülden bağımsız genel sonuç kontrollerini yapar."""
    issues: list[Issue] = []
    suggestion: str = str(get_default("common", "default_suggestion"))
    if not result.results:
        issues.append(_warn("NO_RESULTS", "Sonuç tablosu boş.", f"Hesaplayıcıyı çalıştırıp {suggestion}"))
    if result.module.casefold() != module.casefold():
        issues.append(_warn(
            "MODULE_MISMATCH", f"Sonuç modülü ({result.module}) istenen modüle ({module}) uymuyor.",
            "Hesaplayıcıyı doğru modülle yeniden çalıştırın.",
        ))
    if module != "diger" and any(not row.standard.strip() for row in result.results):
        issues.append(_warn(
            "STANDARD_MISSING", "Bir veya daha fazla sonuç satırında standart atfı eksik.",
            "Standart adını data/standards/standards.json listesinden seçip ekleyin.",
        ))
    if any(item.quantity <= 0 for item in result.bom):
        issues.append(_error(
            "BOM_QUANTITY", "Malzeme listesinde sıfır veya negatif miktar var.",
            "BOM miktarlarını pozitif ve gerçekçi değerlerle güncelleyin.",
        ))
    return issues


def _check_pump(result: CalculationResult) -> list[Issue]:
    """Mevcut pompa basıncının gerekli basıncı karşıladığını kontrol eder."""
    available: float | None = _value(result, HEAD_AVAILABLE_KEYS)
    required: float | None = _value(result, HEAD_REQUIRED_KEYS)
    if available is None or required is None:
        return []
    tolerance: float = float(load_acceptance("value_tolerance")["max"])
    if available >= required * (1 - tolerance):
        return []
    message = f"Pompa basıncı ({available:.3g} m) gerekli basıncın ({required:.3g} m) altında."
    return [_error(
        "PUMP_INSUFFICIENT", message,
        "Pompa basıncını yükseltin veya boru çapını büyütüp kayıpları azaltın.",
    )]


def _flow_in_base(value: float | None, unit: str) -> float | None:
    """Debiyi merkezi tabloyla m³/s taban birimine çevirir."""
    if value is None:
        return None
    key: str = unit.strip().casefold().replace(" ", "")
    canonical: str | None = FLOW_UNITS.get(key)
    if canonical is None:
        return None
    return convert(value, "flow", canonical, "m3/s")


def _flow_value(result: CalculationResult, keys: tuple[str, ...]) -> float | None:
    """Debi değerini satır biriminden veya adım anahtarından okuyup m³/s döndürür."""
    aliases: set[str] = {key.casefold() for key in keys}
    for row in result.results:
        if row.parameter.casefold() in aliases:
            return _flow_in_base(_number(row.value), row.unit)
    for step in result.steps:
        for key, value in step.outputs.items():
            if str(key).casefold() in aliases:
                suffix: str = str(key).rsplit("_", 1)[-1]
                return _flow_in_base(_number(value), suffix)
    return None


def _check_flow_total(result: CalculationResult) -> list[Issue]:
    """Bildirilen ve hesaplanan toplam debiyi birimden bağımsız karşılaştırır."""
    declared: float | None = _flow_value(result, FLOW_DECLARED_KEYS)
    calculated: float | None = _flow_value(result, FLOW_CALCULATED_KEYS)
    if declared is None or calculated is None or declared <= 0:
        return []
    tolerance: float = float(load_acceptance("value_tolerance")["max"])
    if abs(declared - calculated) <= declared * tolerance:
        return []
    message = f"Toplam debi uyuşmuyor: bildirilen {declared:.6g} m³/s, hesaplanan {calculated:.6g} m³/s."
    return [_warn(
        "FLOW_MISMATCH", message,
        "Eşzamanlılık katsayısını ve fikstür debilerini gözden geçirip debi toplamını yeniden hesaplayın.",
    )]


def _check_npsh(result: CalculationResult) -> list[Issue]:
    """NPSH emniyet payını kabul kriteriyle karşılaştırır."""
    available: float | None = _value(result, NPSH_AVAILABLE_KEYS)
    required: float | None = _value(result, NPSH_REQUIRED_KEYS)
    if available is None or required is None:
        return []
    limits: dict[str, Any] = load_acceptance("npsh_margin_m")
    margin: float = available - required
    if margin >= limits["min"]:
        return []
    message = f"NPSH emniyet payı {margin:.3g} m; asgari {limits['min']} m gerekiyor."
    return [_error(
        "NPSH_INSUFFICIENT", message,
        f"Emniyet payını {_range_text(limits)} değerine getirmek için pompayı alçaltın veya giriş kayıplarını azaltın.",
    )]


def _check_hydraulic(result: CalculationResult) -> list[Issue]:
    """Su taşıyan sistemlerin ortak hidrolik kontrollerini yapar."""
    issues: list[Issue] = _check_pump(result)
    issues.extend(_check_flow_total(result))
    issues.extend(_check_npsh(result))
    issues.extend(_check_range(result, PIPE_VELOCITY_KEYS, "pipe_velocity_ms", "PIPE_VELOCITY", "Boru hızı"))
    issues.extend(_check_range(result, PRESSURE_DROP_KEYS, "pressure_drop_pa_per_m", "PRESSURE_DROP", "Basınç düşümü"))
    return issues


def _check_isitma(result: CalculationResult) -> list[Issue]:
    """Isıtma sonuçlarını hidrolik ve sıcaklık farkı yönünden kontrol eder."""
    issues: list[Issue] = _check_hydraulic(result)
    issues.extend(_check_range(result, DT_KEYS, "temperature_difference_k", "DT_RANGE", "Sıcaklık farkı"))
    return issues


def _check_havalandirma(result: CalculationResult) -> list[Issue]:
    """Havalandırma sonuçlarında kanal hızını kontrol eder."""
    return _check_range(result, DUCT_VELOCITY_KEYS, "duct_velocity_ms", "DUCT_VELOCITY", "Kanal hızı")


def _check_yangin(result: CalculationResult) -> list[Issue]:
    """Yangın sonuçlarını hidrolik ve tasarım yoğunluğu yönünden kontrol eder."""
    issues: list[Issue] = _check_hydraulic(result)
    issues.extend(_check_range(
        result, SPRINKLER_DENSITY_KEYS, "sprinkler_density_mm_min", "DENSITY_RANGE", "Tasarım yoğunluğu",
    ))
    return issues


def _check_dogalgaz(result: CalculationResult) -> list[Issue]:
    """Doğalgaz sonuçlarında gaz hızını kontrol eder."""
    return _check_range(result, GAS_VELOCITY_KEYS, "gas_velocity_ms", "GAS_VELOCITY", "Gaz hızı")


MODULE_CHECKS: dict[str, Callable[[CalculationResult], list[Issue]]] = {
    "sihhi": _check_hydraulic,
    "isitma": _check_isitma,
    "havalandirma": _check_havalandirma,
    "yangin": _check_yangin,
    "dogalgaz": _check_dogalgaz,
    "sogutma": _check_hydraulic,
}


def crosscheck(module: str, result: CalculationResult) -> list[Issue]:
    """Modül sonucunu genel ve modüle özgü kurallarla çapraz kontrol eder."""
    key: str = normalize_module(module)
    issues: list[Issue] = _generic(key, result)
    checker: Callable[[CalculationResult], list[Issue]] | None = MODULE_CHECKS.get(key)
    if checker is not None:
        issues.extend(checker(result))
    return issues
