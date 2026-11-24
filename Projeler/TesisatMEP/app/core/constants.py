"""Uygulama genelinde kullanılan değiştirilemez sabitler.

Tüm yol, modül ve biçim tanımları tek noktada toplanır; sihirli değer kullanılmaz.
"""
from __future__ import annotations

from pathlib import Path

APP_NAME: str = "TesisatMEP"
APP_VERSION: str = "1.0.0"
DEFAULT_SCENARIO: str = "default"
DEFAULT_UNITS: str = "SI"
DEFAULT_LANGUAGE: str = "tr"
UNITS_ENV_VAR: str = "TESISATMEP_UNITS"
LANGUAGE_ENV_VAR: str = "TESISATMEP_LANGUAGE"

ROOT_DIR: Path = Path(__file__).resolve().parents[2]
DATA_DIR: Path = ROOT_DIR / "data"
OUTPUTS_DIR: Path = ROOT_DIR / "outputs"
STANDARDS_DIR: Path = DATA_DIR / "standards"
DEFAULTS_PATH: Path = DATA_DIR / "constants" / "defaults.json"
UNITS_PATH: Path = DATA_DIR / "constants" / "units.json"
ACCEPTANCE_PATH: Path = DATA_DIR / "constants" / "acceptance.json"
STANDARDS_PATH: Path = STANDARDS_DIR / "standards.json"

MODULES: tuple[str, ...] = (
    "sihhi", "isitma", "havalandirma", "yangin", "dogalgaz", "sogutma", "diger",
)
SUPPORTED_FORMATS: tuple[str, ...] = ("pdf", "excel", "dxf", "lisp", "svg", "csv")
QUANTITY_KINDS: tuple[str, ...] = (
    "length", "pressure", "flow", "temperature", "power", "velocity",
)

TURKISH_FONT_PATH: str = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
TURKISH_FONT_BOLD_PATH: str = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

STANDARD_NAMES: tuple[str, ...] = (
    "TS EN 12831", "TS EN 12845", "NFPA 13", "TS 7363", "ASHRAE 62.1",
    "Darcy-Weisbach", "Colebrook", "TS EN 805", "ISO 5167",
)

__all__: list[str] = [
    "APP_NAME", "APP_VERSION", "DEFAULT_SCENARIO", "DEFAULT_UNITS", "DEFAULT_LANGUAGE",
    "UNITS_ENV_VAR", "LANGUAGE_ENV_VAR", "ROOT_DIR", "DATA_DIR", "OUTPUTS_DIR",
    "STANDARDS_DIR", "DEFAULTS_PATH", "UNITS_PATH", "ACCEPTANCE_PATH", "STANDARDS_PATH",
    "MODULES", "SUPPORTED_FORMATS", "QUANTITY_KINDS", "TURKISH_FONT_PATH",
    "TURKISH_FONT_BOLD_PATH", "STANDARD_NAMES",
]
