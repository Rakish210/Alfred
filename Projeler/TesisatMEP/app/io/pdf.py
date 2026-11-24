"""PDF rapor üreticisi — kapak, içindekiler, künye, kabuller, hesap adımları,
Standart sütunlu sonuç tabloları, BOM, uyarılar, kontrol listesi ve imza bloğu.
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents
from xml.sax.saxutils import escape

from app.io import (
    BOM_BASLIKLARI, KONTROL_BASLIKLARI, SORUN_BASLIKLARI, SONUC_BASLIKLARI,
    adim_listesi, bom_listesi, fmt, kabul_satirlari, kontrol_listesi,
    kunye_satirlari, modul_adi, sonuc_tablosu, tarih_damgasi, tum_uyarilar, val,
)

if TYPE_CHECKING:  # pragma: no cover
    from app.schemas.common import CalculationResult
    from app.schemas.project import Project

FONT = "DejaVuSans"
FONT_B = "DejaVuSans-Bold"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
KENAR = 1.8 * cm
ICERIK_GENISLIGI = A4[0] - 2 * KENAR


class _TocDoc(BaseDocTemplate):
    """Başlıkları gördükçe içindekiler kaydı üreten belge şablonu."""

    def afterFlowable(self, flowable: Any) -> None:
        """Seviye etiketli paragrafları TOCEntry olarak bildirir."""
        seviye = getattr(flowable, "_toc_level", None)
        if seviye is not None:
            metin = getattr(flowable, "_toc_text", flowable.getPlainText())
            self.notify("TOCEntry", (seviye, metin, self.page))


def _fontlari_kaydet() -> None:
    """Türçe TTF fontlarını reportlab kayıt defterine ekler (idempotent)."""
    kayitli = set(pdfmetrics.getRegisteredFontNames())
    for ad, dosya in ((FONT, "DejaVuSans.ttf"), (FONT_B, "DejaVuSans-Bold.ttf")):
        if ad not in kayitli:
            pdfmetrics.registerFont(TTFont(ad, str(FONT_DIR / dosya)))


def _stiller() -> dict[str, ParagraphStyle]:
    """Rapor parallarının kullanacağı tutarlı stilleri üretir."""
    ortak = {"fontName": FONT, "fontSize": 9, "leading": 13, "textColor": colors.HexColor("#222222")}
    return {
        "kapak": ParagraphStyle("kapak", fontName=FONT_B, fontSize=26, leading=32,
                                alignment=1, textColor=colors.HexColor("#123A5A")),
        "kapak_alt": ParagraphStyle("kapak_alt", fontName=FONT, fontSize=12, leading=18,
                                    alignment=1, textColor=colors.HexColor("#4A5A66")),
        "h1": ParagraphStyle("h1", **{**ortak, "fontName": FONT_B, "fontSize": 15,
                                     "leading": 20, "spaceBefore": 14, "spaceAfter": 7,
                                     "textColor": colors.HexColor("#123A5A")}),
        "h2": ParagraphStyle("h2", **{**ortak, "fontName": FONT_B, "fontSize": 11,
                                     "leading": 15, "spaceBefore": 9, "spaceAfter": 4,
                                     "textColor": colors.HexColor("#1E5F88")}),
        "govde": ParagraphStyle("govde", **ortak, spaceAfter=5),
        "kucuk": ParagraphStyle("kucuk", fontName=FONT, fontSize=7.6, leading=10,
                                textColor=colors.HexColor("#222222")),
        "baslik": ParagraphStyle("baslik", fontName=FONT_B, fontSize=7.8, leading=10,
                                 textColor=colors.white),
        "toc0": ParagraphStyle("toc0", fontName=FONT, fontSize=9, leading=14),
        "toc1": ParagraphStyle("toc1", fontName=FONT, fontSize=8, leading=13,
                               leftIndent=16),
    }


def _baslik(metin: str, seviye: int, stiller: Mapping[str, ParagraphStyle]) -> Paragraph:
    """İçindekiler kaydı taşıyan bölüm başlığı paragrafı üretir."""
    par = Paragraph(escape(metin), stiller["h1" if seviye == 0 else "h2"])
    par._toc_level = seviye  # type: ignore[attr-defined]
    par._toc_text = metin  # type: ignore[attr-defined]
    return par


def _hucre(metin: Any, stiller: Mapping[str, ParagraphStyle]) -> Paragraph:
    """Tablo hücresini sarılabilir paragraf yapar (uzun notlar taşmaz)."""
    return Paragraph(escape(fmt(metin)).replace("\n", "<br/>"), stiller["kucuk"])


def _tablo(basliklar: Sequence[str], satirlar: Sequence[Sequence[Any]],
           stiller: Mapping[str, ParagraphStyle],
           oranlar: Sequence[float] | None = None) -> Table:
    """Standart görünümlü, başlıklı ve ızgara çizgili tablo kurar."""
    basliklar_hucre = [Paragraph(escape(str(b)), stiller["baslik"]) for b in basliklar]
    satir_hucreler = [[_hucre(h, stiller) for h in satir] for satir in satirlar]
    veri = [basliklar_hucre] + (satir_hucreler or [["—"] * len(basliklar)])
    agirlik = list(oranlar) if oranlar else [1.0] * len(basliklar)
    toplam = sum(agirlik) or 1.0
    genislikler = [ICERIK_GENISLIGI * a / toplam for a in agirlik]
    tablo = Table(veri, colWidths=genislikler, repeatRows=1, hAlign="LEFT")
    tablo.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E5F88")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EEF4F8")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8C8D4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return tablo


def _kapak(project: Any, stiller: Mapping[str, ParagraphStyle]) -> list[Any]:
    """Kapak sayfası akış öğelerini üretir."""
    meta = val(project, "meta")
    return [
        Spacer(1, 4 * cm),
        Paragraph("TESİSAT MEP", stiller["kapak"]),
        Paragraph("Hesaplama ve Üretim Raporu", stiller["kapak_alt"]),
        Spacer(1, 1.2 * cm),
        Paragraph(escape(fmt(val(meta, "name"))), stiller["kapak"]),
        Spacer(1, 0.6 * cm),
        Paragraph(f"Revizyon: {escape(fmt(val(meta, 'revision')))}  |  "
                  f"Hazırlayan: {escape(fmt(val(meta, 'author')))}", stiller["kapak_alt"]),
        Paragraph(f"Tarih: {tarih_damgasi()}", stiller["kapak_alt"]),
        PageBreak(),
    ]


def _kimlik_ve_kabuller(project: Any, stiller: Mapping[str, ParagraphStyle]) -> list[Any]:
    """Proje künyesi ve tasarım kabulleri bölümlerini üretir."""
    return [
        _baslik("1. Proje Künyesi", 0, stiller),
        _tablo(["Alan", "Değer"], kunye_satirlari(project), stiller, [1, 2]),
        _baslik("2. Tasarım Kabulleri", 0, stiller),
        _tablo(["Kabul", "Değer"], kabul_satirlari(project), stiller, [1, 2]),
        PageBreak(),
    ]


def _adimlar(result: Any, stiller: Mapping[str, ParagraphStyle]) -> list[Any]:
    """Hesap adımlarını ve ara sonuçları biçimlendirir."""
    akis: list[Any] = [_baslik("Hesap Adımları ve Ara Sonuçlar", 1, stiller)]
    satirlar = [[a["ad"], a["formul"], a["girdiler"], a["ciktilar"], a["not"]]
                for a in adim_listesi(result)] or [["—", "—", "—", "—", "—"]]
    akis.append(_tablo(["Adım", "Formül", "Girdiler", "Çıktılar", "Not"],
                       satirlar, stiller, [1.1, 1.6, 1.4, 1.4, 1.0]))
    return akis


def _modul_bolumu(anahtar: str, result: Any,
                  stiller: Mapping[str, ParagraphStyle]) -> list[Any]:
    """Tek bir modülün hesap adımları, sonuç tablosu ve BOM bölümünü kurar."""
    ad = modul_adi(result, anahtar)
    akis: list[Any] = [_baslik(f"{ad} — Senaryo: {fmt(val(result, 'scenario'))}", 0, stiller)]
    akis += _adimlar(result, stiller)
    akis.append(Spacer(1, 6))
    akis.append(_baslik("Sonuçlar", 1, stiller))
    akis.append(_tablo(SONUC_BASLIKLARI, sonuc_tablosu(result), stiller,
                       [1.4, 0.9, 0.7, 1.2, 1.5]))
    return akis


def _liste_bolumleri(results: Mapping[str, Any],
                     stiller: Mapping[str, ParagraphStyle]) -> list[Any]:
    """BOM, uyarılar ve kontrol listesi bölümlerini üretir."""
    akis: list[Any] = [PageBreak()]
    akis += [_baslik("Malzeme Listesi (BOM)", 0, stiller),
             _tablo(BOM_BASLIKLARI, bom_listesi(results), stiller,
                    [0.9, 0.8, 1.4, 1.0, 0.6, 0.6, 0.9, 1.3])]
    akis += [_baslik("Uyarılar ve Kontroller", 0, stiller),
             _tablo(SORUN_BASLIKLARI, tum_uyarilar(results), stiller,
                    [0.7, 0.9, 0.8, 0.7, 1.8, 2.0])]
    akis += [_baslik("KONTROL LİSTESİ", 0, stiller),
             _tablo(KONTROL_BASLIKLARI, kontrol_listesi(results), stiller,
                    [1.0, 1.2, 0.8, 2.6])]
    return akis


def _imza(project: Any, stiller: Mapping[str, ParagraphStyle]) -> list[Any]:
    """Onay/imza bloğunu üretir."""
    meta = val(project, "meta")
    satirlar = [
        ["Hazırlayan", fmt(val(meta, "author")), "Tarih", tarih_damgasi()],
        ["Kontrol Eden", "________________", "Tarih", "____________"],
        ["Onaylayan", "________________", "Tarih", "____________"],
    ]
    return [Spacer(1, 10), _baslik("İmza ve Onay", 0, stiller),
            _tablo(["Görev", "Ad Soyad", "Alan", "Değer"], satirlar, stiller,
                   [1.0, 1.6, 0.7, 1.4])]


def export(project: "Project", results: dict[str, "CalculationResult"], path: Path) -> Path:
    """Projeyi ve hesap sonuçlarını Türkçe PDF raporuna yazar."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    _fontlari_kaydet()
    stiller = _stiller()

    def _sus(canvas: Any, doc: Any) -> None:
        if doc.page > 1:
            canvas.saveState()
            canvas.setFont(FONT, 7.5)
            canvas.setFillColor(colors.HexColor("#5A6B78"))
            canvas.drawString(KENAR, A4[1] - 1.15 * cm,
                              f"TESİSAT MEP  |  {fmt(val(val(project, 'meta'), 'name'))}")
            canvas.drawRightString(A4[0] - KENAR, A4[1] - 1.15 * cm, "Hesaplama Raporu")
            canvas.line(KENAR, A4[1] - 1.3 * cm, A4[0] - KENAR, A4[1] - 1.3 * cm)
            canvas.line(KENAR, 1.35 * cm, A4[0] - KENAR, 1.35 * cm)
            canvas.drawString(KENAR, 0.95 * cm, f"Rev: {fmt(val(val(project, 'meta'), 'revision'))}")
            canvas.drawCentredString(A4[0] / 2, 0.95 * cm, "Bu rapor otomatik üretilmiştir.")
            canvas.drawRightString(A4[0] - KENAR, 0.95 * cm, f"Sayfa {doc.page}")
            canvas.restoreState()

    cerceve = Frame(KENAR, 1.6 * cm, ICERIK_GENISLIGI, A4[1] - 3.0 * cm, id="icerik")
    sablon = PageTemplate(id="ana", frames=[cerceve], onPage=_sus, pagesize=A4)
    belge = _TocDoc(str(path), pagesize=A4, pageTemplates=[sablon],
                    title=fmt(val(val(project, "meta"), "name")),
                    author=fmt(val(val(project, "meta"), "author")))
    akis: list[Any] = _kapak(project, stiller)
    akis.append(_baslik("İçindekiler", 0, stiller))
    akis.append(TableOfContents(levelStyles=[stiller["toc0"], stiller["toc1"]]))
    akis += _kimlik_ve_kabuller(project, stiller)
    for anahtar, result in results.items():
        akis += _modul_bolumu(anahtar, result, stiller)
    akis += _liste_bolumleri(results, stiller)
    akis += _imza(project, stiller)
    belge.multiBuild(akis)
    return path
