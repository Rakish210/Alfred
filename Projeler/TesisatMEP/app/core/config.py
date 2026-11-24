"""Yapılandırma erişimi ve JSON tabanlı merkezi veri okuma.

Varsayılanlar, sınırlar, dönüşüm tabloları ve kabul kriterleri yalnızca
veri dosyalarından okunur; kodda sihirli sayı veya metin bulunmaz.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from app.core.constants import (
    ACCEPTANCE_PATH,
    DATA_DIR,
    DEFAULTS_PATH,
    DEFAULT_LANGUAGE,
    DEFAULT_UNITS,
    LANGUAGE_ENV_VAR,
    OUTPUTS_DIR,
    STANDARDS_PATH,
    UNITS_ENV_VAR,
    UNITS_PATH,
)
from app.core.context import Context
from app.core.errors import CalculationError

__all__: list[str] = [
    "DATA_DIR", "OUTPUTS_DIR", "read_json", "normalize_module", "load_defaults",
    "load_limits", "get_default", "field_bounds", "load_acceptance",
    "load_units_table", "load_standards", "default_scenario", "get_settings",
]


def read_json(path: Path) -> dict[str, Any]:
    """JSON dosyasını sözlük olarak okur; hatalı dosyada CalculationError üretir."""
    try:
        with path.open("r", encoding="utf-8") as stream:
            content: Any = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise CalculationError(f"JSON dosyası okunamadı: {path}") from exc
    if not isinstance(content, dict):
        raise CalculationError(f"JSON kökü sözlük olmalı: {path}")
    return content


def normalize_module(module: str) -> str:
    """Modül adını küçük harfe indirger ve bilinen takma adları çözer."""
    key: str = module.strip().lower().removesuffix("input").removesuffix("calculator")
    aliases: dict[str, Any] = read_json(DEFAULTS_PATH).get("aliases", {})
    return str(aliases.get(key, key))


def _section(module: str, name: str) -> dict[str, Any]:
    """Modülün defaults veya limits bölümini döndürür."""
    data: dict[str, Any] = read_json(DEFAULTS_PATH)
    section: Any = data.get(normalize_module(module), {}).get(name, {})
    return dict(section) if isinstance(section, dict) else {}


def load_defaults(module: str) -> dict[str, Any]:
    """Modülün varsayılan değerler sözlüğünü döndürür."""
    return _section(module, "defaults")


def load_limits(module: str) -> dict[str, Any]:
    """Modülün alan sınır değerleri sözlüğünü döndürür."""
    return _section(module, "limits")


def get_default(module: str, key: str) -> Any:
    """Belirtilen alanın varsayılan değerini veri dosyasından alır."""
    values: dict[str, Any] = load_defaults(module)
    if key not in values:
        raise CalculationError(f"Varsayılan tanımsız: {module}.{key}")
    return values[key]


def field_bounds(module: str, key: str) -> dict[str, Any]:
    """Pydantic Field için ge/le/min_length gibi sınır argümanlarını üretir."""
    limits: dict[str, Any] = load_limits(module)
    if key not in limits:
        raise CalculationError(f"Alan sınırı tanımsız: {module}.{key}")
    return dict(limits[key])


def load_acceptance(key: str) -> dict[str, Any]:
    """Kabul kriteri kaydını (min, max, birim, standart) döndürür."""
    data: dict[str, Any] = read_json(ACCEPTANCE_PATH)
    if key not in data:
        raise CalculationError(f"Kabul kriteri tanımsız: {key}")
    return dict(data[key])


def load_units_table() -> dict[str, Any]:
    """Birim dönüşüm tablosunu döndürür."""
    return read_json(UNITS_PATH)


def load_standards() -> list[dict[str, str]]:
    """Standart adı ve kaynak bilgisi listesini döndürür."""
    data: dict[str, Any] = read_json(STANDARDS_PATH)
    return [dict(item) for item in data.get("standards", [])]


def default_scenario() -> str:
    """Yapılandırılmış varsayılan senaryo adını döndürür."""
    return str(get_default("common", "default_scenario"))


def get_settings() -> Context:
    """Ortam değişkenleriyle geçersiz kılınabilen bağlamı üretir."""
    return Context(
        data_dir=DATA_DIR,
        outputs_dir=OUTPUTS_DIR,
        units=os.getenv(UNITS_ENV_VAR, DEFAULT_UNITS),
        language=os.getenv(LANGUAGE_ENV_VAR, DEFAULT_LANGUAGE),
    )
