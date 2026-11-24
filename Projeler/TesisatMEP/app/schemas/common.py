"""Ortak veri şemaları: sonuç satırı, adım, BOM ve sorun kaydı modelleri.

Alan adları CONTRACT v1 bölüm 2 ile birebir aynıdır; diğer katmanlar bu
modelleri Import eder ve yardımcı metotlarla sonuç nesnesi oluşturur.
"""
from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator

from app.core.config import get_default

_DEFAULT_SUGGESTION: str = get_default("common", "default_suggestion")

__all__: list[str] = [
    "Severity", "Issue", "ResultRow", "StepResult", "BOMItem", "CalculationResult",
]


class Severity(str, Enum):
    """Sorun ciddiyeti: hesaplamayı durduran hata veya devam eden uyarı."""

    ERROR = "error"
    WARNING = "warning"


class Issue(BaseModel):
    """Doğrulama veya kontrol sırasında üretilen sorun kaydı."""

    code: str
    severity: Severity
    message: str
    suggestion: str = ""

    @model_validator(mode="after")
    def _ensure_suggestion(self) -> Issue:
        """Her sorun kaydında NE YAPMALI bilgisi bulunmasını garanti eder."""
        if not self.suggestion.strip():
            self.suggestion = _DEFAULT_SUGGESTION
        return self


class ResultRow(BaseModel):
    """Hesaplama sonuç tablosunun tek satırı."""

    parameter: str
    value: float | str
    unit: str
    standard: str
    note: str = ""


class StepResult(BaseModel):
    """Formül, girdiler ve çıktılarıyla tek bir hesaplama adımı."""

    name: str
    formula: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    outputs: dict[str, Any] = Field(default_factory=dict)
    note: str = ""


class BOMItem(BaseModel):
    """Malzeme listesi kalemi."""

    name: str
    material: str
    unit: str
    quantity: float
    standard: str = ""
    note: str = ""


class CalculationResult(BaseModel):
    """Bir modül hesabının tamamlanmış sonucu."""

    module: str
    scenario: str = "default"
    steps: list[StepResult] = Field(default_factory=list)
    results: list[ResultRow] = Field(default_factory=list)
    issues: list[Issue] = Field(default_factory=list)
    bom: list[BOMItem] = Field(default_factory=list)
    checks: list[Issue] = Field(default_factory=list)

    def add_step(
        self,
        name: str,
        formula: str,
        inputs: dict[str, Any],
        outputs: dict[str, Any],
        note: str = "",
    ) -> None:
        """Hesaplama adımını sonuç listesine ekler."""
        self.steps.append(
            StepResult(name=name, formula=formula, inputs=inputs, outputs=outputs, note=note)
        )

    def add_result(
        self,
        parameter: str,
        value: float | str,
        unit: str,
        standard: str,
        note: str = "",
    ) -> None:
        """Sonuç tablosuna standart atıflı satır ekler."""
        self.results.append(
            ResultRow(parameter=parameter, value=value, unit=unit, standard=standard, note=note)
        )

    def add_issue(
        self,
        code: str,
        severity: Severity,
        message: str,
        suggestion: str = "",
    ) -> None:
        """Hata veya uyarı kaydını, önerisi dolu olarak ekler."""
        self.issues.append(
            Issue(code=code, severity=severity, message=message, suggestion=suggestion)
        )

    def add_bom(
        self,
        name: str,
        material: str,
        unit: str,
        quantity: float,
        standard: str = "",
        note: str = "",
    ) -> None:
        """Malzeme listesine kalem ekler."""
        self.bom.append(
            BOMItem(
                name=name, material=material, unit=unit, quantity=quantity,
                standard=standard, note=note,
            )
        )
