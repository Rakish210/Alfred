"""Çalışma bağlamı: veri, çıktı dizinleri ve kullanıcı tercihleri."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.core.constants import DEFAULT_LANGUAGE, DEFAULT_UNITS


@dataclass(frozen=True)
class Context:
    """Servisler arasında taşınan salt-okunur çalışma bağlamı."""

    data_dir: Path
    outputs_dir: Path
    units: str = DEFAULT_UNITS
    language: str = DEFAULT_LANGUAGE

    def data_path(self, *parts: str) -> Path:
        """Veri dizini altındaki bir yolu döndürür."""
        return self.data_dir.joinpath(*parts)

    def output_path(self, *parts: str) -> Path:
        """Çıktı dizini altındaki bir yolu döndürür."""
        return self.outputs_dir.joinpath(*parts)


__all__: list[str] = ["Context"]
