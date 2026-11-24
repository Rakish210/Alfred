"""SVG teknik kolon şeması üreticisi — DXF ile aynı geometriyi kullanır.
cairosvg kuruluysa aynı şemanın PNG kopyası da yazılır.
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Mapping, Sequence
from xml.sax.saxutils import escape

from app.io import fmt, sema_geometrisi, val

if TYPE_CHECKING:  # pragma: no cover
    from app.schemas.common import CalculationResult
    from app.schemas.project import Project

OLCEK = 42.0
KENAR = 60.0


def _donusum(geo: Mapping[str, Sequence[dict[str, Any]]]) -> tuple[float, float, float]:
    """Geometri sınırlarından görünüm kutusu ve y-ekseni çevirisini hesaplar."""
    xs: list[float] = []
    ys: list[float] = []
    for k in geo["kolonlar"]:
        xs += [float(k["x"]), float(k["x"]) + float(k["w"])]
        ys += [float(k["y"]), float(k["y"]) + float(k["h"])]
    for e in geo["etiketler"]:
        xs.append(float(e["x"]))
        ys.append(float(e["y"]))
    max_x = max(xs, default=10.0) + 6.0
    max_y = max(ys, default=5.0) + 2.0
    return max_x, max_y, (max_y + 2.0) * OLCEK + 2 * KENAR


def _ecek(x: float, y: float, taban: float) -> tuple[float, float]:
    """Dünya koordinatını SVG piksel koordinatına çevirir (y ekseni ters)."""
    return KENAR + x * OLCEK, KENAR + (taban - y) * OLCEK


def _kolon_svg(k: Mapping[str, Any], taban: float) -> str:
    """Bir kolonu dikdörtgen ve etiket olarak SVG'ye ekler."""
    x, y = _ecek(float(k["x"]), float(k["y"]), taban)
    w, h = float(k["w"]) * OLCEK, float(k["h"]) * OLCEK
    return (f'<rect x="{x:.1f}" y="{y - h:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'class="kolon"/><text x="{x:.1f}" y="{y - h - 5:.1f}" class="etiket">'
            f'{escape(fmt(k["ad"]))}</text>')


def _boru_svg(b: Mapping[str, Any], taban: float) -> str:
    """Boru güzergâhını polyline olarak SVG'ye ekler."""
    noktalar = " ".join(f"{_ecek(float(p[0]), float(p[1]), taban)[0]:.1f},"
                        f"{_ecek(float(p[0]), float(p[1]), taban)[1]:.1f}"
                        for p in b["puanlar"])
    return f'<polyline points="{noktalar}" class="boru"/>'


def _sembol_svg(s: Mapping[str, Any], taban: float) -> str:
    """Vana sembolünü daire + haç olarak SVG'ye ekler."""
    x, y = _ecek(float(s["x"]), float(s["y"]), taban)
    r = float(s["r"]) * OLCEK
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" class="sembol"/>'
            f'<line x1="{x - r:.1f}" y1="{y - r:.1f}" x2="{x + r:.1f}" y2="{y + r:.1f}" '
            f'class="sembol"/><line x1="{x - r:.1f}" y1="{y + r:.1f}" '
            f'x2="{x + r:.1f}" y2="{y - r:.1f}" class="sembol"/>')


def _etiket_svg(e: Mapping[str, Any], taban: float) -> str:
    """Metin etiketini SVG'ye ekler."""
    x, y = _ecek(float(e["x"]), float(e["y"]), taban)
    return f'<text x="{x:.1f}" y="{y:.1f}" class="etiket">{escape(fmt(e["metin"]))}</text>'


def _govde(geo: Mapping[str, Sequence[dict[str, Any]]], baslik: str) -> str:
    """Tüm şema öğelerini birleştirip SVG gövdesini üretir."""
    max_x, max_y, yukseklik = _donusum(geo)
    parcalar = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{max_x * OLCEK + 2 * KENAR:.0f}" '
        f'height="{yukseklik:.0f}" viewBox="0 0 {max_x * OLCEK + 2 * KENAR:.0f} {yukseklik:.0f}">',
        "<style>.kolon{fill:#dce9f2;stroke:#123a5a;stroke-width:2}"
        ".boru{fill:none;stroke:#1e88e5;stroke-width:4}"
        ".sembol{fill:none;stroke:#c62828;stroke-width:2}"
        ".etiket{font-family:DejaVu Sans,sans-serif;font-size:12px;fill:#222}</style>",
        f'<text x="{KENAR}" y="30" class="etiket" '
        f'style="font-size:18px;font-weight:bold">TESİSAT MEP — {escape(baslik)}</text>',
    ]
    parcalar += [_boru_svg(b, max_y) for b in geo["borular"]]
    parcalar += [_kolon_svg(k, max_y) for k in geo["kolonlar"]]
    parcalar += [_sembol_svg(s, max_y) for s in geo["semboller"]]
    parcalar += [_etiket_svg(e, max_y) for e in geo["etiketler"]]
    parcalar.append("</svg>")
    return "\n".join(parcalar)


def export(project: "Project", results: dict[str, "CalculationResult"], path: Path) -> Path:
    """Şemayı SVG olarak yazar; cairosvg varsa PNG kopyasını da üretir."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    geo = sema_geometrisi(project, results)
    baslik = fmt(val(val(project, "meta"), "name"))
    path.write_text(_govde(geo, baslik), encoding="utf-8")
    try:
        import cairosvg
        cairosvg.svg2png(url=str(path), write_to=str(path.with_suffix(".png")))
    except (ImportError, OSError, ValueError):
        pass
    return path
