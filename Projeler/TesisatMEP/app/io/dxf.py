"""DXF üreticisi — ezdxf ile katmanlı teknik kolon şeması ve boru güzergâhı.
Katmanlar: KOLON, BORU, SEMBOL, ETIKET.
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

import ezdxf
from ezdxf.layouts import Modelspace

from app.io import fmt, sema_geometrisi, val

if TYPE_CHECKING:  # pragma: no cover
    from app.schemas.common import CalculationResult
    from app.schemas.project import Project

KATMANLAR: dict[str, int] = {
    "KOLON": 7,
    "BORU": 5,
    "SEMBOL": 1,
    "ETIKET": 3,
}


def _katmanlari_kur(doc: Any) -> None:
    """Standart çizim katmanlarını renkleriyle oluşturur."""
    for ad, renk in KATMANLAR.items():
        if ad not in doc.layers:
            doc.layers.new(name=ad, dxfattribs={"color": renk, "lineweight": 35})


def _kolonlari_ciz(msp: Modelspace, kolonlar: list[dict[str, Any]]) -> None:
    """Kolonları kapalı poligon olarak KOLON katmanına çizer."""
    for k in kolonlar:
        x, y, w, h = k["x"], k["y"], k["w"], k["h"]
        msp.add_lwpolyline(
            [(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
            close=True, dxfattribs={"layer": "KOLON"},
        )


def _borulari_ciz(msp: Modelspace, borular: list[dict[str, Any]]) -> None:
    """Boru güzergâhlarını BORU katmanına çizer."""
    for boru in borular:
        noktalar = [(float(p[0]), float(p[1])) for p in boru["puanlar"]]
        if len(noktalar) >= 2:
            msp.add_lwpolyline(noktalar, dxfattribs={"layer": "BORU"})


def _sembolleri_ciz(msp: Modelspace, semboller: list[dict[str, Any]]) -> None:
    """Vana/sembol dairelerini ve haç işaretlerini SEMBOL katmanına çizer."""
    for s in semboller:
        x, y, r = s["x"], s["y"], s["r"]
        msp.add_circle((x, y), r, dxfattribs={"layer": "SEMBOL"})
        msp.add_line((x - r, y - r), (x + r, y + r), dxfattribs={"layer": "SEMBOL"})
        msp.add_line((x - r, y + r), (x + r, y - r), dxfattribs={"layer": "SEMBOL"})


def _etiketleri_ciz(msp: Modelspace, etiketler: list[dict[str, Any]]) -> None:
    """Koordinat etiketlerini ETIKET katmanına yazar."""
    for e in etiketler:
        msp.add_text(fmt(e["metin"]), dxfattribs={
            "layer": "ETIKET", "height": 0.35, "insert": (e["x"], e["y"]),
        })


def export(project: "Project", results: dict[str, "CalculationResult"], path: Path) -> Path:
    """Teknik şemayı katmanlı DXF dosyasına yazar."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = ezdxf.new("R2010", setup=True)
    doc.header["$DWGCODEPAGE"] = "UTF-8"
    _katmanlari_kur(doc)
    msp = doc.modelspace()
    geo = sema_geometrisi(project, results)
    _kolonlari_ciz(msp, geo["kolonlar"])
    _borulari_ciz(msp, geo["borular"])
    _sembolleri_ciz(msp, geo["semboller"])
    _etiketleri_ciz(msp, geo["etiketler"])
    baslik = fmt(val(val(project, "meta"), "name"))
    msp.add_text(f"TESISAT MEP - {baslik}", dxfattribs={
        "layer": "ETIKET", "height": 0.7, "insert": (0.0, 5.0),
    })
    doc.saveas(str(path))
    return path
