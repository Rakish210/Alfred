"""AutoCAD LISP komut dosyası üreticisi — DXF/SVG ile aynı şemayı çizer.
Metin, AutoCAD uyumluluğu için ASCII'ye çevrilir.
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from app.io import fmt, sema_geometrisi, val

if TYPE_CHECKING:  # pragma: no cover
    from app.schemas.common import CalculationResult
    from app.schemas.project import Project

HARITA = str.maketrans({
    "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
    "Ç": "C", "Ğ": "G", "İ": "I", "Ö": "O", "Ş": "S", "Ü": "U",
})
KATMAN_RENKLERI = (("KOLON", 7), ("BORU", 5), ("SEMBOL", 1), ("ETIKET", 3))


def _ascii(metin: Any) -> str:
    """Türkçe karakterleri ASCII karşılıklarıyla değiştirir."""
    return fmt(metin).translate(HARITA).replace('"', "'")


def _nokta(x: float, y: float) -> str:
    """AutoCAD nokta yanıtı olarak 'x,y' dizesi üretir."""
    return f"{float(x):.3f},{float(y):.3f}"


def _katman_satirlari() -> list[str]:
    """Dört standart katmanı kuran LISP satırlarını üretir."""
    return [f'  (command "_.-LAYER" "_M" "{ad}" "_C" {renk} "{ad}" "")'
            for ad, renk in KATMAN_RENKLERI]


def _kolon_satirlari(kolonlar: Sequence[dict[str, Any]]) -> list[str]:
    """Kolon dikdörtgenlerini LINE komutlarına çevirir."""
    satirlar: list[str] = []
    for k in kolonlar:
        x, y, w, h = float(k["x"]), float(k["y"]), float(k["w"]), float(k["h"])
        kose = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        for i in range(4):
            a, b = kose[i], kose[(i + 1) % 4]
            satirlar.append(f'  (command "_.LINE" "{_nokta(*a)}" "{_nokta(*b)}" "")')
    return satirlar


def _boru_satirlari(borular: Sequence[dict[str, Any]]) -> list[str]:
    """Boru güzergâhlarını PLINE komutlarına çevirir."""
    satirlar: list[str] = []
    for b in borular:
        noktalar = " ".join(f'"{_nokta(p[0], p[1])}"' for p in b["puanlar"])
        satirlar.append(f'  (command "_.PLINE" {noktalar} "")')
    return satirlar


def _sembol_satirlari(semboller: Sequence[dict[str, Any]]) -> list[str]:
    """Vana dairelerini ve haçlarını LISP komutlarına çevirir."""
    satirlar: list[str] = []
    for s in semboller:
        x, y, r = float(s["x"]), float(s["y"]), float(s["r"])
        satirlar.append(f'  (command "_.CIRCLE" "{_nokta(x, y)}" {r:.3f} "")')
        satirlar.append(f'  (command "_.LINE" "{_nokta(x - r, y - r)}" '
                        f'"{_nokta(x + r, y + r)}" "")')
        satirlar.append(f'  (command "_.LINE" "{_nokta(x - r, y + r)}" '
                        f'"{_nokta(x + r, y - r)}" "")')
    return satirlar


def _etiket_satirlari(etiketler: Sequence[dict[str, Any]]) -> list[str]:
    """Metin etiketlerini TEXT komutlarına çevirir."""
    return [f'  (command "_.TEXT" "{_nokta(float(e["x"]), float(e["y"]))}" '
            f'0.35 0 "{_ascii(e["metin"])}")' for e in etiketler]


def _dosya_icerigi(geo: Mapping[str, Sequence[dict[str, Any]]], baslik: str) -> str:
    """Tüm komut satırlarını çalıştırılabilir .lsp dosyasına birleştirir."""
    satirlar = [
        ";; TESISAT MEP - AutoCAD cizim komut dosyasi (otomatik uretilmistir)",
        f';; Proje: {_ascii(baslik)}',
        "(defun c:TESISATMEP (/ *error* eski)",
        '  (setq eski (getvar "CMDECHO"))',
        '  (setvar "CMDECHO" 0)',
        '  (setq *error* (lambda (m) (setvar "CMDECHO" eski) (princ m)))',
    ]
    satirlar += _katman_satirlari()
    satirlar += _kolon_satirlari(geo["kolonlar"])
    satirlar += _boru_satirlari(geo["borular"])
    satirlar += _sembol_satirlari(geo["semboller"])
    satirlar += _etiket_satirlari(geo["etiketler"])
    satirlar += ['  (setvar "CMDECHO" eski)', "  (princ)", ")",
                 '(princ "\\nTESISATMEP komutu hazir. Cizim icin TESISATMEP yazip Enter Basin.")']
    return "\n".join(satirlar) + "\n"


def export(project: "Project", results: dict[str, "CalculationResult"], path: Path) -> Path:
    """AutoCAD'de şemayı çizen .lsp dosyasını yazar."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    geo = sema_geometrisi(project, results)
    baslik = fmt(val(val(project, "meta"), "name"))
    path.write_text(_dosya_icerigi(geo, baslik), encoding="ascii", errors="replace")
    return path
