"""Modül girdi şemaları (CONTRACT v1 bölüm 4).

Alan adları sabittir. Varsayılanlar ve Pydantic sınır argümanları
data/constants/defaults.json dosyasından okunur; kodda sihirli değer yoktur.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from app.core.config import field_bounds, get_default, normalize_module

__all__: list[str] = [
    "SihhiInput", "IsitmaInput", "HavalandirmaInput", "YanginInput",
    "DogalgazInput", "SogutmaInput", "DigerInput", "INPUT_MODELS", "input_model_for",
]


def _field(module: str, key: str) -> Any:
    """JSON'dan varsayılan üretici ve sınır argümanlarıyla Field oluşturur.

    Pydantic alan bildirimlerinde FieldInfo döndürüldüğü için dönüş tipi Any'dir.
    """
    return Field(default_factory=lambda: get_default(module, key), **field_bounds(module, key))


class SihhiInput(BaseModel):
    """Sıhhi tesisat (kullanım suyu) hesap girdileri."""

    fixture_count: int = _field("sihhi", "fixture_count")
    fixture_unit: str = _field("sihhi", "fixture_unit")
    flow_per_fixture_lps: float = _field("sihhi", "flow_per_fixture_lps")
    pipe_length_m: float = _field("sihhi", "pipe_length_m")
    pipe_diameter_mm: float = _field("sihhi", "pipe_diameter_mm")
    material: str = _field("sihhi", "material")
    supply_temp_c: float = _field("sihhi", "supply_temp_c")
    demand_temp_c: float = _field("sihhi", "demand_temp_c")
    simultaneity: float = _field("sihhi", "simultaneity")
    static_height_m: float = _field("sihhi", "static_height_m")
    pump_efficiency: float = _field("sihhi", "pump_efficiency")
    elevation_m: float = _field("sihhi", "elevation_m")


class IsitmaInput(BaseModel):
    """Isıtma sistemi hesap girdileri."""

    area_m2: float = _field("isitma", "area_m2")
    heat_loss_w_m2: float = _field("isitma", "heat_loss_w_m2")
    supply_temp_c: float = _field("isitma", "supply_temp_c")
    return_temp_c: float = _field("isitma", "return_temp_c")
    room_temp_c: float = _field("isitma", "room_temp_c")
    pipe_length_m: float = _field("isitma", "pipe_length_m")
    pipe_diameter_mm: float = _field("isitma", "pipe_diameter_mm")
    material: str = _field("isitma", "material")
    pump_efficiency: float = _field("isitma", "pump_efficiency")
    floors: int = _field("isitma", "floors")


class HavalandirmaInput(BaseModel):
    """Havalandırma ve klima hava hesap girdileri."""

    room_volume_m3: float = _field("havalandirma", "room_volume_m3")
    air_changes_per_hour: float = _field("havalandirma", "air_changes_per_hour")
    duct_length_m: float = _field("havalandirma", "duct_length_m")
    duct_width_mm: float = _field("havalandirma", "duct_width_mm")
    duct_height_mm: float = _field("havalandirma", "duct_height_mm")
    fitting_count: int = _field("havalandirma", "fitting_count")
    fan_efficiency: float = _field("havalandirma", "fan_efficiency")
    outdoor_air_ratio: float = _field("havalandirma", "outdoor_air_ratio")
    occupants: int = _field("havalandirma", "occupants")


class YanginInput(BaseModel):
    """Yangın sprinkler sistemi hesap girdileri."""

    sprinkler_count: int = _field("yangin", "sprinkler_count")
    design_density_mm_min: float = _field("yangin", "design_density_mm_min")
    design_area_m2: float = _field("yangin", "design_area_m2")
    pipe_length_m: float = _field("yangin", "pipe_length_m")
    pipe_diameter_mm: float = _field("yangin", "pipe_diameter_mm")
    material: str = _field("yangin", "material")
    pump_efficiency: float = _field("yangin", "pump_efficiency")
    hazard_class: str = _field("yangin", "hazard_class")


class DogalgazInput(BaseModel):
    """Doğalgaz tesisatı hesap girdileri."""

    connected_load_kw: float = _field("dogalgaz", "connected_load_kw")
    gas_type: str = _field("dogalgaz", "gas_type")
    pipe_length_m: float = _field("dogalgaz", "pipe_length_m")
    pipe_diameter_mm: float = _field("dogalgaz", "pipe_diameter_mm")
    inlet_pressure_mbar: float = _field("dogalgaz", "inlet_pressure_mbar")
    pressure_drop_limit_mbar: float = _field("dogalgaz", "pressure_drop_limit_mbar")
    appliance_count: int = _field("dogalgaz", "appliance_count")
    altitude_m: float = _field("dogalgaz", "altitude_m")


class SogutmaInput(BaseModel):
    """Soğutma sistemi hesap girdileri."""

    area_m2: float = _field("sogutma", "area_m2")
    cooling_load_w_m2: float = _field("sogutma", "cooling_load_w_m2")
    indoor_temp_c: float = _field("sogutma", "indoor_temp_c")
    outdoor_temp_c: float = _field("sogutma", "outdoor_temp_c")
    cop: float = _field("sogutma", "cop")
    refrigerant: str = _field("sogutma", "refrigerant")
    pipe_length_m: float = _field("sogutma", "pipe_length_m")
    pipe_diameter_mm: float = _field("sogutma", "pipe_diameter_mm")


class DigerInput(BaseModel):
    """Diğer tesisat kalemleri için genel girdi şeması."""

    kind: str = _field("diger", "kind")
    quantity: float = _field("diger", "quantity")
    length_m: float = _field("diger", "length_m")
    diameter_mm: float = _field("diger", "diameter_mm")
    note: str = _field("diger", "note")


INPUT_MODELS: dict[str, type[BaseModel]] = {
    "sihhi": SihhiInput,
    "isitma": IsitmaInput,
    "havalandirma": HavalandirmaInput,
    "yangin": YanginInput,
    "dogalgaz": DogalgazInput,
    "sogutma": SogutmaInput,
    "diger": DigerInput,
}


def input_model_for(module: str) -> type[BaseModel] | None:
    """Modül adına karşılık gelen girdi modelini döndürür."""
    return INPUT_MODELS.get(normalize_module(module))
