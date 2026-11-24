"""Servis katmanı testleri: hesaplama, senaryo, rapor ve crosscheck bağı."""
from __future__ import annotations

import pytest

from app.calc.sihhi import SihhiCalculator
from app.core.errors import CalculationError
from app.schemas.common import Issue, Severity
from app.schemas.modules import SihhiInput
from app.schemas.project import Project, ProjectMeta
from app.services import CalculationService, ReportService, ScenarioService


def _project() -> Project:
    return Project(meta=ProjectMeta(name="Test Proje", created_at="2026-01-01T00:00:00Z"))


def test_list_modules() -> None:
    modules = CalculationService().list_modules()
    assert len(modules) == 7
    assert set(modules) == {
        "sihhi", "isitma", "havalandirma", "yangin", "dogalgaz", "sogutma", "diger",
    }


@pytest.mark.parametrize(
    "module",
    ["sihhi", "isitma", "havalandirma", "yangin", "dogalgaz", "sogutma", "diger"],
)
def test_run_every_module_with_defaults(module: str, check_result) -> None:
    result = CalculationService().run(module, {}, "senaryo")
    check_result(result, module)
    assert result.scenario == "senaryo"
    assert result.results and result.steps and result.bom


def test_run_invalid_payload_returns_issues() -> None:
    result = CalculationService().run("sihhi", {"pipe_diameter_mm": -5.0})
    assert any(issue.severity == Severity.ERROR for issue in result.issues)
    assert result.results == []


def test_unknown_module_raises() -> None:
    with pytest.raises(CalculationError):
        CalculationService().run("bilinmeyen", {})


def test_scenario_add_and_compare() -> None:
    project = _project()
    service = ScenarioService()
    service.add(project, "A", "sihhi", {})
    service.add(project, "B", "sihhi", {"fixture_count": 48})
    assert set(project.scenarios) == {"A", "B"}
    rows = service.compare(project)
    assert len(rows) == 2
    assert {row["senaryo"] for row in rows} == {"A", "B"}
    assert all("Tasarım debisi" in row for row in rows)


def test_scenario_rejects_unknown_module() -> None:
    with pytest.raises(CalculationError):
        ScenarioService().add(_project(), "A", "yok", {})


def test_report_path_and_format_validation(tmp_path) -> None:
    service = ReportService()
    path = service.output_path(_project(), "pdf", tmp_path)
    assert path.name == "Test_Proje.pdf"
    with pytest.raises(CalculationError):
        service.output_path(_project(), "doc", tmp_path)


def test_report_export_delegates_to_io(monkeypatch, tmp_path) -> None:
    from app.services import report as report_module

    calls: list[tuple] = []

    class _FakeExporter:
        def export(self, project, results, path):
            calls.append((project, results, path))
            return path

    monkeypatch.setattr(report_module.importlib, "import_module", lambda name: _FakeExporter())
    result = CalculationService().run("sihhi", {})
    out = ReportService().export(_project(), {"sihhi": result}, "csv", tmp_path)
    assert out == calls[0][2]
    assert out.suffix == ".csv"


def test_crosscheck_fills_result_checks(monkeypatch) -> None:
    import importlib

    crosscheck_module = importlib.import_module("app.validation.crosscheck")
    sentinel = Issue(
        code="SPY", severity=Severity.WARNING, message="kontrol", suggestion="gözden geçirin"
    )
    monkeypatch.setattr(
        crosscheck_module, "crosscheck", lambda module, result: [sentinel]
    )
    result = SihhiCalculator().calculate(SihhiInput())
    assert result.checks == [sentinel]
