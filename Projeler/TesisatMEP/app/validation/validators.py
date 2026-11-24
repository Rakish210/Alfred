"""Girdi doğrulama: alan bazlı kontrol ve mantıksal tutarlılık.

Pydantic şeması tür/sınır hatalarını yakalar; ek olarak fiziksel tutarlılık
kuralları (sıcaklık sırası, basınç farkı, debi vb.) Issue listesi üretir.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, ValidationError as PydanticValidationError

from app.core.config import load_acceptance, normalize_module
from app.core.constants import MODULES
from app.schemas.common import Issue, Severity
from app.schemas.modules import input_model_for

__all__: list[str] = ["validate_input"]


def _error(code: str, message: str, suggestion: str) -> Issue:
    """Hata seviyesinde Issue üretir."""
    return Issue(code=code, severity=Severity.ERROR, message=message, suggestion=suggestion)


def _warn(code: str, message: str, suggestion: str) -> Issue:
    """Uyarı seviyesinde Issue üretir."""
    return Issue(code=code, severity=Severity.WARNING, message=message, suggestion=suggestion)


def _require(
    ok: bool, code: str, message: str, suggestion: str, severity: Severity = Severity.ERROR
) -> list[Issue]:
    """Koşul sağlanmadığında tek kayıtlı Issue listesi döndürür."""
    if ok:
        return []
    return [Issue(code=code, severity=severity, message=message, suggestion=suggestion)]


def _num(payload: dict[str, Any], key: str) -> float | None:
    """Sözlükten sayısal değer okur; yoksa veya geçersizse None döndürür."""
    try:
        return float(payload[key])
    except (KeyError, TypeError, ValueError):
        return None


def _suggestion_for(error: Any) -> str:
    """Pydantic alan hatasına göre NE YAPMALI metni üretir."""
    location: str = ".".join(str(part) for part in error.get("loc", ())) or "alan"
    context: dict[str, Any] = dict(error.get("ctx") or {})
    kind: str = str(error.get("type", ""))
    bounds: tuple[str, ...] = ("ge", "gt", "le", "lt")
    for bound in bounds:
        if bound in context:
            return f"{location} alanını {bound} {context[bound]} koşulunu sağlayacak şekilde değiştirin."
    if kind in {"string_too_short", "too_short"}:
        return f"{location} alanını en az {context.get('min_length', 1)} karakter olacak şekilde düzeltin."
    if kind in {"string_too_long", "too_long"}:
        return f"{location} alanını en fazla {context.get('max_length', 1)} karakter olacak şekilde kısaltın."
    return f"{location} alanını beklenen türde ve kabul edilen aralıkta girin."


def _validate_fields(model: type[BaseModel], payload: dict[str, Any]) -> list[Issue]:
    """Bilinmeyen alanları ve Pydantic alan hatalarını raporlar."""
    issues: list[Issue] = []
    if not isinstance(payload, dict):
        return [_error("PAYLOAD_TYPE", "Girdi yükü sözlük (dict) olmalıdır.", "Girdiyi JSON nesnesi olarak gönderin.")]
    unknown: list[str] = sorted(set(payload) - set(model.model_fields))
    for name in unknown:
        issues.append(_warn("UNKNOWN_FIELD", f"Bilinmeyen alan: {name}", f"{name} alanını kaldırın veya doğru alan adıyla yazın."))
    known: dict[str, Any] = {key: value for key, value in payload.items() if key in model.model_fields}
    try:
        model.model_validate(known)
    except PydanticValidationError as exc:
        for detail in exc.errors():
            location: str = ".".join(str(part) for part in detail.get("loc", ())) or "model"
            issues.append(_error("FIELD_INVALID", f"{location}: {detail.get('msg', 'geçersiz değer')}", _suggestion_for(detail)))
    return issues


def _blank_fields(payload: dict[str, Any], keys: tuple[str, ...], code: str) -> list[Issue]:
    """Belirtilen metin alanlarının boş bırakılmadığını kontrol eder."""
    issues: list[Issue] = []
    for key in keys:
        value = payload.get(key)
        if isinstance(value, str) and not value.strip():
            issues.append(_error(code, f"{key} alanı boş bırakılamaz.", f"{key} alanını anlamlı bir değerle doldurun."))
    return issues


def _check_sihhi(payload: dict[str, Any]) -> list[Issue]:
    """Sıhhi tesisatın mantıksal tutarlılığını kontrol eder."""
    issues: list[Issue] = _blank_fields(payload, ("fixture_unit", "material"), "BLANK_FIELD")
    supply: float | None = _num(payload, "supply_temp_c")
    demand: float | None = _num(payload, "demand_temp_c")
    if supply is not None and demand is not None:
        issues += _require(
            demand > supply, "TEMP_ORDER",
            "Talep sıcaklığı tedarik sıcaklığından yüksek olmalıdır.",
            "demand_temp_c değerini supply_temp_c değerinin üzerine çıkarın.",
            Severity.WARNING,
        )
    simultaneity: float | None = _num(payload, "simultaneity")
    if simultaneity is not None:
        issues += _require(
            simultaneity > 0, "ZERO_SIMULTANEITY",
            "Eşzamanlılık katsayısı sıfır olamaz; hesaplanan debi sıfır çıkar.",
            "Eşzamanlılık katsayısını 0 ile 1 arasında bir değere ayarlayın.",
        )
    return issues


def _check_isitma(payload: dict[str, Any]) -> list[Issue]:
    """Isıtma sisteminin sıcaklık kademelerini kontrol eder."""
    issues: list[Issue] = _blank_fields(payload, ("material",), "BLANK_FIELD")
    supply: float | None = _num(payload, "supply_temp_c")
    ret: float | None = _num(payload, "return_temp_c")
    room: float | None = _num(payload, "room_temp_c")
    if supply is not None and ret is not None:
        issues += _require(
            supply > ret, "SUPPLY_RETURN_ORDER",
            "Gidiş sıcaklığı dönüş sıcaklığından yüksek olmalıdır.",
            "supply_temp_c değerini return_temp_c değerinin üzerine çıkarın.",
        )
    if ret is not None and room is not None:
        issues += _require(
            ret > room, "RETURN_ROOM_ORDER",
            "Dönüş sıcaklığı oda sıcaklığından yüksek olmalıdır.",
            "return_temp_c değerini room_temp_c değerinin üzerine çıkarın.",
            Severity.WARNING,
        )
    return issues


def _check_havalandirma(payload: dict[str, Any]) -> list[Issue]:
    """Havalandırma girişlerinin hava akışı koşullarını kontrol eder."""
    changes: float | None = _num(payload, "air_changes_per_hour")
    outdoor: float | None = _num(payload, "outdoor_air_ratio")
    issues: list[Issue] = []
    if changes is not None and outdoor is not None:
        issues += _require(
            changes > 0 or outdoor > 0, "NO_AIRFLOW",
            "Hava değişimi ve dış hava oranı aynı anda sıfır olamaz.",
            "Hava değişimi sayısını veya dış hava oranını sıfırdan büyük seçin.",
        )
    efficiency: float | None = _num(payload, "fan_efficiency")
    if efficiency is not None:
        issues += _require(
            efficiency > 0, "ZERO_FAN_EFFICIENCY", "Fan verimi sıfır olamaz.",
            "Fan verimini 0 ile 1 arasında bir değere ayarlayın.",
        )
    return issues


def _check_yangin(payload: dict[str, Any]) -> list[Issue]:
    """Yangın sistemi girişlerinin doluluğunu ve geçerliliğini kontrol eder."""
    issues: list[Issue] = _blank_fields(payload, ("material", "hazard_class"), "BLANK_FIELD")
    density: float | None = _num(payload, "design_density_mm_min")
    area: float | None = _num(payload, "design_area_m2")
    if density is not None and area is not None:
        issues += _require(
            density * area > 0, "ZERO_DESIGN", "Tasarım debisi sıfır olamaz.",
            "Tasarım yoğunluğu ve etki alanı değerlerini sıfırdan büyük girin.",
        )
    return issues


def _check_dogalgaz(payload: dict[str, Any]) -> list[Issue]:
    """Doğalgaz giriş basıncı ile düşüm sınırını kontrol eder."""
    issues: list[Issue] = _blank_fields(payload, ("gas_type",), "BLANK_FIELD")
    inlet: float | None = _num(payload, "inlet_pressure_mbar")
    limit: float | None = _num(payload, "pressure_drop_limit_mbar")
    if inlet is not None and limit is not None:
        issues += _require(
            inlet > limit, "PRESSURE_LIMIT",
            "Giriş basıncı izin verilen basınç düşümünden küçük olamaz.",
            "Giriş basıncını yükseltin veya basınç düşümü sınırını düşürün.",
        )
    return issues


def _check_sogutma(payload: dict[str, Any]) -> list[Issue]:
    """Soğutma sisteminin sıcaklık ve verim tutarlılığını kontrol eder."""
    issues: list[Issue] = _blank_fields(payload, ("refrigerant",), "BLANK_FIELD")
    indoor: float | None = _num(payload, "indoor_temp_c")
    outdoor: float | None = _num(payload, "outdoor_temp_c")
    if indoor is not None and outdoor is not None:
        issues += _require(
            outdoor > indoor, "TEMP_ORDER",
            "Dış ortam sıcaklığı iç ortam sıcaklığından yüksek olmalıdır.",
            "outdoor_temp_c değerini indoor_temp_c değerinin üzerine çıkarın.",
        )
    cop: float | None = _num(payload, "cop")
    if cop is not None:
        minimum: float = float(load_acceptance("cop_min")["min"])
        issues += _require(
            cop >= minimum, "LOW_COP", f"COP değeri {minimum:g}'den küçük olamaz.",
            f"COP değerini {minimum:g} veya üzeri bir gerçekçi değere ayarlayın.", Severity.WARNING,
        )
    return issues


def _check_diger(payload: dict[str, Any]) -> list[Issue]:
    """Genel girdi şemasının doluluğunu kontrol eder."""
    return _blank_fields(payload, ("kind",), "BLANK_FIELD")


PHYSICAL_CHECKS: dict[str, Callable[[dict[str, Any]], list[Issue]]] = {
    "sihhi": _check_sihhi,
    "isitma": _check_isitma,
    "havalandirma": _check_havalandirma,
    "yangin": _check_yangin,
    "dogalgaz": _check_dogalgaz,
    "sogutma": _check_sogutma,
    "diger": _check_diger,
}


def validate_input(module: str, payload: dict[str, Any]) -> list[Issue]:
    """Modül girdisini alan bazlı ve mantıksal olarak doğrular."""
    key: str = normalize_module(module)
    model: type[BaseModel] | None = input_model_for(key)
    if model is None:
        suggestion = f"Geçerli modüllerden birini seçin: {', '.join(MODULES)}."
        return [_error("UNKNOWN_MODULE", f"Bilinmeyen modül: {module}", suggestion)]
    issues: list[Issue] = _validate_fields(model, payload)
    checker: Callable[[dict[str, Any]], list[Issue]] | None = PHYSICAL_CHECKS.get(key)
    if checker is not None:
        issues.extend(checker(payload))
    return issues
