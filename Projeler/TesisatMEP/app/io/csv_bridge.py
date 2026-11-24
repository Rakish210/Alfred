"""CSV veri köprüsü — koordinat/etiket verisini CAD ve rapor katmanları arasında
aktarır. DXF/SVG/LISP ile aynı sema_geometrisi kaynağını kullanır (DRY).
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from app.io import fmt, sema_geometrisi

if TYPE_CHECKING:  # pragma: no cover
    from app.schemas.common import CalculationResult
    from app.schemas.project import Project

BASLIKLAR = ("katman", "varlik", "ad", "modul", "x", "y", "z1", "z2",
             "cap", "metin", "not")


def _satir(katman: str, varlik: str, ad: str, modul: str, x: float, y: float,
           z1: float = 0.0, z2: float = 0.0, cap: float = 0.0,
           metin: str = "", not_: str = "") -> list[str]:
    """Tek CSV veri satırını sabit sütun sırasıyla üretir."""
    return [katman, varlik, ad, modul, f"{x:g}", f"{y:g}", f"{z1:g}",
            f"{z2:g}", f"{cap:g}", metin, not_]


def _kolon_satirlari(kolonlar: Sequence[Mapping[str, Any]]) -> list[list[str]]:
    """Kolon koordinatlarını CSV satırlarına çevirir."""
    return [_satir("KOLON", "kolon", fmt(k["ad"]), fmt(k["modul"]),
                   float(k["x"]), float(k["y"]), 0.0, float(k["h"]),
                   not_=f"genislik={fmt(k['w'])}") for k in kolonlar]


def _boru_satirlari(borular: Sequence[Mapping[str, Any]]) -> list[list[str]]:
    """Boru güzergâh noktalarını CSV satırlarına çevirir."""
    satirlar: list[list[str]] = []
    for b in borular:
        for i, p in enumerate(b["puanlar"]):
            satirlar.append(_satir("BORU", "guzergah_noktasi",
                                   f"{fmt(b['ad'])}-{i + 1}", fmt(b["modul"]),
                                   float(p[0]), float(p[1]), cap=float(b["cap"])))
    return satirlar


def _sembol_satirlari(semboller: Sequence[Mapping[str, Any]]) -> list[list[str]]:
    """Sembol merkezlerini CSV satırlarına çevirir."""
    return [_satir("SEMBOL", "vana", fmt(s["ad"]), fmt(s["modul"]),
                   float(s["x"]), float(s["y"]), not_=f"r={fmt(s['r'])}")
            for s in semboller]


def _etiket_satirlari(etiketler: Sequence[Mapping[str, Any]]) -> list[list[str]]:
    """Etiketleri CSV satırlarına çevirir."""
    return [_satir("ETIKET", "etiket", fmt(e["ad"]), fmt(e["modul"]),
                   float(e["x"]), float(e["y"]), metin=fmt(e["metin"]))
            for e in etiketler]


def export(project: "Project", results: dict[str, "CalculationResult"], path: Path) -> Path:
    """Koordinat/etiket köprüsünü UTF-8 CSV olarak yazar."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    geo = sema_geometrisi(project, results)
    satirlar = (_kolon_satirlari(geo["kolonlar"])
                + _boru_satirlari(geo["borular"])
                + _sembol_satirlari(geo["semboller"])
                + _etiket_satirlari(geo["etiketler"]))
    with path.open("w", encoding="utf-8", newline="") as dosya:
        yazar = csv.writer(dosya)
        yazar.writerow(BASLIKLAR)
        yazar.writerows(satirlar)
    return path
