"""Birim dönüşümleri.

Dönüşüm katsayıları yalnızca data/constants/units.json dosyasından okunur.
Çarpanlı birimler ve Derece/Fahrenheit gibi ofsetli birimler desteklenir.
"""
from __future__ import annotations

from typing import Any

from app.core.config import load_units_table
from app.core.errors import CalculationError

__all__: list[str] = ["convert"]


def convert(value: float, qty: str, src: str, dst: str) -> float:
    """Değeri belirtilen büyüklük için kaynak birimden hedef birime çevirir."""
    table: dict[str, Any] = load_units_table()
    entry: Any = table.get(qty)
    if not isinstance(entry, dict):
        raise CalculationError(f"Desteklenmeyen büyüklük: {qty}")
    if src == dst:
        return float(value)
    if "to_base" in entry:
        return _convert_offset(value, entry["to_base"], src, dst, qty)
    return _convert_factor(value, entry.get("factors", {}), src, dst, qty)


def _convert_factor(
    value: float, factors: dict[str, Any], src: str, dst: str, qty: str
) -> float:
    """Taban birim üzerinden çarpanlı dönüşüm yapar."""
    if src not in factors or dst not in factors:
        raise CalculationError(f"Birim çifti tanımsız: {qty}: {src} -> {dst}")
    return float(value) / float(factors[src]) * float(factors[dst])


def _convert_offset(
    value: float, to_base: dict[str, Any], src: str, dst: str, qty: str
) -> float:
    """Ofsetli (örneğin sıcaklık) dönüşümü taban birim üzerinden yapar."""
    if src not in to_base or dst not in to_base:
        raise CalculationError(f"Birim çifti tanımsız: {qty}: {src} -> {dst}")
    source: dict[str, Any] = to_base[src]
    target: dict[str, Any] = to_base[dst]
    base_value: float = float(value) * float(source["scale"]) + float(source["offset"])
    return (base_value - float(target["offset"])) / float(target["scale"])
