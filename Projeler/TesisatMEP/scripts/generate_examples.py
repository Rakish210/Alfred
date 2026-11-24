"""Gerçek örnek üretim betiği.

data/examples/ altındaki örnek projeleri okur, her senaryoyu CalculationService
ile çalıştırır ve altı çıktı biçimini (pdf, excel, dxf, lisp, svg, csv) gerçek
olarak outputs/examples/<proje>/<senaryo>/<tarih>/ dizinine yazar.

Kullanım:
    python3 scripts/generate_examples.py
    python3 scripts/generate_examples.py --wait-seconds 120
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.constants import DATA_DIR, OUTPUTS_DIR, SUPPORTED_FORMATS  # noqa: E402
from app.io import slug, tarih_damgasi, val  # noqa: E402
from app.io.csv_bridge import export as csv_export  # noqa: E402
from app.io.dxf import export as dxf_export  # noqa: E402
from app.io.excel import export as excel_export  # noqa: E402
from app.io.lisp import export as lisp_export  # noqa: E402
from app.io.pdf import export as pdf_export  # noqa: E402
from app.io.svg import export as svg_export  # noqa: E402

if TYPE_CHECKING:  # pragma: no cover
    from app.schemas.common import CalculationResult
    from app.schemas.project import Project

EXPORTERS = {
    "pdf": pdf_export,
    "excel": excel_export,
    "dxf": dxf_export,
    "lisp": lisp_export,
    "svg": svg_export,
    "csv": csv_export,
}
DOSYA_ADLARI = {
    "pdf": "rapor.pdf", "excel": "rapor.xlsx", "dxf": "sema.dxf",
    "lisp": "sema.lsp", "svg": "sema.svg", "csv": "koordinat.csv",
}
BEKLENEN_ORNEK_SAYISI = 2


def _arglar() -> argparse.Namespace:
    """Komut satırı seçeneklerini ayrıştırır (varsayılanlar gerçek yollardır)."""
    ayrıştırıcı = argparse.ArgumentParser(description="TesisatMEP örnek çıktı üreticisi")
    ayrıştırıcı.add_argument("--examples-dir", type=Path, default=DATA_DIR / "examples")
    ayrıştırıcı.add_argument("--outputs-dir", type=Path, default=OUTPUTS_DIR / "examples")
    ayrıştırıcı.add_argument("--wait-seconds", type=int, default=90)
    return ayrıştırıcı.parse_args()


def _ornekleri_bekle(klasor: Path, bekleme: int) -> list[Path]:
    """Atlas paralel yazdığı için örnek JSON'ları kısa süre bekleyip okur."""
    son: list[Path] = []
    for deneme in range(max(bekleme, 1)):
        son = sorted(p for p in klasor.glob("*.json") if p.stat().st_size > 0)
        if len(son) >= BEKLENEN_ORNEK_SAYISI:
            return son
        time.sleep(1)
    if not son:
        raise FileNotFoundError(f"Örnek proje JSON'u bulunamadı: {klasor}")
    return son


def _proje_yukle(path: Path) -> "Project":
    """JSON dosyasını Project şemasına göre doğrular."""
    from app.schemas.project import Project
    return Project.model_validate_json(path.read_text(encoding="utf-8"))


def _servis_sinifi() -> Any:
    """CalculationService sınıfını, kardeş ajan yazana kadar bekleyip alır."""
    for _ in range(60):
        try:
            from app.services.calculation import CalculationService
            return CalculationService
        except (ImportError, ModuleNotFoundError, SyntaxError):
            time.sleep(2)
    raise ImportError("app.services.calculation.CalculationService bulunamadı")


def _sonuclari_uret(servis: Any, proje: "Project") -> dict[str, "CalculationResult"]:
    """Projedeki her senaryoyu CalculationService ile hesaplar."""
    sonuclar: dict[str, Any] = {}
    for anahtar, senaryo in proje.scenarios.items():
        sonuclar[anahtar] = servis.run(
            val(senaryo, "module"), val(senaryo, "inputs", {}), val(senaryo, "name", anahtar)
        )
    return sonuclar


def _cikti_klasoru(cikti_kok: Path, proje_adi: str, senaryo_adi: str) -> Path:
    """<cikti_kok>/<proje>/<senaryo>/<tarih> yolunu üretir."""
    return cikti_kok / slug(proje_adi) / slug(senaryo_adi) / tarih_damgasi()


def _bir_senaryo_yaz(proje: "Project", sonuclar: dict[str, Any],
                     anahtar: str, klasor: Path) -> list[Path]:
    """Tek senaryo için altı biçimi gerçekten yazar ve dosya yollarını döner."""
    tek = {anahtar: sonuclar[anahtar]}
    uretilen: list[Path] = []
    for fmt_adi in SUPPORTED_FORMATS:
        hedef = klasor / DOSYA_ADLARI[fmt_adi]
        uretilen.append(EXPORTERS[fmt_adi](proje, tek, hedef))
    png = klasor / "sema.png"
    if png.exists():
        uretilen.append(png)
    return uretilen


def main() -> int:
    """Tüm örnekleri üretir ve oluşturulan dosya yollarını yazdırır."""
    args = _arglar()
    ornekler = _ornekleri_bekle(args.examples_dir, args.wait_seconds)
    sinif = _servis_sinifi()
    servis = sinif()
    tum_yollar: list[Path] = []
    for ornek in ornekler:
        proje = _proje_yukle(ornek)
        sonuclar = _sonuclari_uret(servis, proje)
        for anahtar in proje.scenarios:
            klasor = _cikti_klasoru(args.outputs_dir, ornek.stem, anahtar)
            tum_yollar += _bir_senaryo_yaz(proje, sonuclar, anahtar, klasor)
    print(f"Üretilen dosya sayısı: {len(tum_yollar)}")
    for yol in tum_yollar:
        print(yol)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
