"""Pytest yapılandırması: `src/` ve proje kökünü içe aktarma yoluna ekler."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJE_KOKU = Path(__file__).resolve().parents[1]

for _yol in (PROJE_KOKU, PROJE_KOKU / "src"):
    if str(_yol) not in sys.path:
        sys.path.insert(0, str(_yol))


@pytest.fixture(scope="session")
def proje_koku() -> Path:
    return PROJE_KOKU


@pytest.fixture(scope="session")
def gecerli_fixture() -> Path:
    return PROJE_KOKU / "tests" / "fixtures" / "gecerli"
