"""Senaryo servisi: projeye senaryo ekleme ve senaryoları karşılaştırma."""
from __future__ import annotations

from typing import Any

from app.core.config import normalize_module
from app.core.errors import CalculationError
from app.schemas.modules import input_model_for
from app.schemas.project import Project, Scenario
from app.services.calculation import CalculationService


class ScenarioService:
    """Proje senaryolarını yönetir ve hesap sonuçlarını yan yana getirir."""

    def __init__(self, calculator: CalculationService | None = None) -> None:
        self._calculator = calculator or CalculationService()

    def add(self, project: Project, name: str, module: str, inputs: dict) -> Project:
        """Adlandırılmış senaryoyu doğrulanmış girdilerle projeye ekler."""
        key = normalize_module(module)
        model = input_model_for(key)
        if model is None:
            raise CalculationError(f"Bilinmeyen modül: {module}")
        if not isinstance(inputs, dict):
            raise CalculationError("Senaryo girdileri sözlük (dict) olmalıdır.")
        normalized: dict[str, Any] = model.model_validate(inputs).model_dump()
        project.scenarios[name] = Scenario(name=name, module=key, inputs=normalized)
        return project

    def compare(self, project: Project) -> list[dict]:
        """Her senaryoyu çalıştırıp karşılaştırma tablosu satırları üretir."""
        rows: list[dict] = []
        for name, scenario in project.scenarios.items():
            result = self._calculator.run(scenario.module, scenario.inputs, name)
            row: dict[str, Any] = {
                "senaryo": name,
                "modul": scenario.module,
                "sonuc_sayisi": len(result.results),
                "uyari_sayisi": len(result.issues),
                "kontrol_sayisi": len(result.checks),
            }
            for item in result.results:
                row[item.parameter] = item.value
            rows.append(row)
        return rows
