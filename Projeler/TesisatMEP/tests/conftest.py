"""pytest yapılandırması: proje kökünü sys.path'e ekler (PYTHONPATH gerekmez)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

import pytest

ROOT: Path = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.schemas.common import CalculationResult  # noqa: E402  (kök yoldan sonra)


@pytest.fixture
def check_result() -> Callable[[CalculationResult, str], None]:
    """Hesap sonucunun CONTRACT sözleşmesine uygunluğunu doğrular."""

    def _check(result: CalculationResult, module: str) -> None:
        assert result.module == module
        assert result.steps and all(step.formula.strip() for step in result.steps)
        assert result.results and all(row.standard.strip() for row in result.results)
        assert all(step.outputs for step in result.steps)
        assert all(issue.suggestion.strip() for issue in result.issues)
        assert all(issue.suggestion.strip() for issue in result.checks)
        assert all(item.quantity > 0 for item in result.bom)

    return _check
