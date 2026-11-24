"""Hesaplama servisi: modül keşfi, girdi doğrulaması ve hesaplama orkestrasyonu."""
from __future__ import annotations

from typing import Any

from app.calc import (
    DigerCalculator,
    DogalgazCalculator,
    HavalandirmaCalculator,
    IsitmaCalculator,
    SihhiCalculator,
    SogutmaCalculator,
    YanginCalculator,
)
from app.core.config import normalize_module
from app.core.constants import MODULES
from app.core.errors import CalculationError
from app.schemas.common import CalculationResult, Severity
from app.schemas.modules import input_model_for
from app.validation.validators import validate_input

CALCULATORS: dict[str, Any] = {
    "sihhi": SihhiCalculator,
    "isitma": IsitmaCalculator,
    "havalandirma": HavalandirmaCalculator,
    "yangin": YanginCalculator,
    "dogalgaz": DogalgazCalculator,
    "sogutma": SogutmaCalculator,
    "diger": DigerCalculator,
}


class CalculationService:
    """Modülleri listeler ve doğrulanmış girdiyle hesabı çalıştırır."""

    def list_modules(self) -> list[str]:
        """Desteklenen modül adlarını döndürür."""
        return list(MODULES)

    def run(self, module: str, payload: dict, scenario: str = "default") -> CalculationResult:
        """Girdiyi doğrular, hesaplar ve crosscheck'li sonucu döndürür."""
        key = normalize_module(module)
        calculator_type = CALCULATORS.get(key)
        model = input_model_for(key)
        if calculator_type is None or model is None:
            raise CalculationError(f"Bilinmeyen modül: {module}")
        issues = validate_input(key, payload)
        if any(issue.severity == Severity.ERROR for issue in issues):
            return CalculationResult(module=key, scenario=scenario, issues=issues)
        result = calculator_type().calculate(model.model_validate(payload), scenario)
        result.issues = issues + result.issues
        return result
