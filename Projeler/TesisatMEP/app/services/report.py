"""Rapor servisi: biçime göre ilgili app.io dışa aktarıcısına delege eder."""
from __future__ import annotations

import importlib
from pathlib import Path

from app.core.constants import SUPPORTED_FORMATS
from app.core.errors import CalculationError, ExportError
from app.io import slug
from app.schemas.common import CalculationResult
from app.schemas.project import Project

IO_MODULES: dict[str, str] = {
    "pdf": "app.io.pdf",
    "excel": "app.io.excel",
    "dxf": "app.io.dxf",
    "lisp": "app.io.lisp",
    "svg": "app.io.svg",
    "csv": "app.io.csv_bridge",
}
EXTENSIONS: dict[str, str] = {
    "pdf": ".pdf",
    "excel": ".xlsx",
    "dxf": ".dxf",
    "lisp": ".lsp",
    "svg": ".svg",
    "csv": ".csv",
}


class ReportService:
    """Çıktı biçimini bilmez; yalnızca doğru app.io modülünü çağırır."""

    def export(
        self, project: Project, results: dict[str, CalculationResult], fmt: str, out_dir: Path
    ) -> Path:
        """Sonuçları belirtilen biçimde dışa aktarır ve dosya yolunu döndürür."""
        key = self._format_key(fmt)
        path = self.output_path(project, fmt, out_dir)
        module_name = IO_MODULES[key]
        try:
            exporter = importlib.import_module(module_name)
        except ImportError as exc:
            raise ExportError(f"Çıktı modülü yüklenemedi: {module_name}") from exc
        return exporter.export(project, results, path)

    def output_path(self, project: Project, fmt: str, out_dir: Path) -> Path:
        """Proje adından ve biçimden güvenli çıktı dosya yolu üretir."""
        key = self._format_key(fmt)
        out_dir.mkdir(parents=True, exist_ok=True)
        return out_dir / f"{slug(project.meta.name)}{EXTENSIONS[key]}"

    def _format_key(self, fmt: str) -> str:
        """Biçim adını doğrular ve normalize eder."""
        key = fmt.strip().lower()
        if key not in SUPPORTED_FORMATS:
            raise CalculationError(f"Desteklenmeyen rapor biçimi: {fmt}")
        return key
