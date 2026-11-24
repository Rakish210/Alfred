"""Excel çalışma kitabı üreticisi — özet, modül sekmeleri, BOM ve uyarılar.
Renkli başlık, birim satırı, dondurulmuş başlık, auto-filter ve otomatik
sütun genişliği uygulanır.
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from app.io import (
    BOM_BASLIKLARI, SORUN_BASLIKLARI, SONUC_BASLIKLARI, adim_listesi,
    bom_listesi, fmt, kabul_satirlari, kontrol_listesi, kunye_satirlari,
    modul_adi, sonuc_tablosu, tum_uyarilar, val,
)

if TYPE_CHECKING:  # pragma: no cover
    from app.schemas.common import CalculationResult
    from app.schemas.project import Project

BASLIK_DOLGU = PatternFill("solid", fgColor="1E5F88")
BOLUM_DOLGU = PatternFill("solid", fgColor="DCE9F2")
BIRIM_DOLGU = PatternFill("solid", fgColor="EEF4F8")
INCE_CIZGI = Side(style="thin", color="B8C8D4")
KENARLIK = Border(left=INCE_CIZGI, right=INCE_CIZGI, top=INCE_CIZGI, bottom=INCE_CIZGI)


def _genislet(ws: Worksheet, sutun: int, deger: Any) -> None:
    """Sütun genişliğini içindeki en uzun metne göre büyütür."""
    uzunluk = min(len(fmt(deger)) + 2, 48)
    mevcut = ws.column_dimensions[get_column_letter(sutun)].width or 0
    ws.column_dimensions[get_column_letter(sutun)].width = max(mevcut, uzunluk)


def _hucreye_yaz(hucre: Any, deger: Any, dolgu: PatternFill | None = None,
                 kalin: bool = False) -> None:
    """Tek hücreye değer, kenarlık ve isteğe bağlı biçim uygular."""
    hucre.value = deger
    hucre.border = KENARLIK
    hucre.alignment = Alignment(vertical="top", wrap_text=True)
    if dolgu:
        hucre.fill = dolgu
    hucre.font = Font(name="DejaVu Sans", size=10, bold=kalin,
                      color="FFFFFF" if dolgu is BASLIK_DOLGU else "222222")


def _tablo(ws: Worksheet, satir: int, basliklar: Sequence[str],
           satirlar: Sequence[Sequence[Any]],
           birimler: Sequence[str] | None = None) -> int:
    """Başlıklı, filtreli ve genişlikleri ayarlanmış tablo yazar; son satırı döner."""
    for i, baslik in enumerate(basliklar, 1):
        _hucreye_yaz(ws.cell(satir, i), baslik, BASLIK_DOLGU, True)
        _genislet(ws, i, baslik)
    imza = satir + 1
    if birimler:
        for i, birim in enumerate(birimler, 1):
            _hucreye_yaz(ws.cell(satir + 1, i), birim, BIRIM_DOLGU)
            _genislet(ws, i, birim)
        imza += 1
    for r, veri in enumerate(satirlar, imza):
        for c, deger in enumerate(veri, 1):
            _hucreye_yaz(ws.cell(r, c), deger)
            _genislet(ws, c, deger)
    bitis = imza + len(satirlar) - 1
    if satirlar:
        ws.auto_filter.ref = f"A{satir}:{get_column_letter(len(basliklar))}{bitis}"
    return max(bitis, satir)


def _bolum(ws: Worksheet, satir: int, metin: str) -> int:
    """Bölüm başlığı satırı yazar ve bir sonraki satırı döndürür."""
    ws.cell(satir, 1, metin)
    ws.cell(satir, 1).fill = BOLUM_DOLGU
    ws.cell(satir, 1).font = Font(name="DejaVu Sans", size=11, bold=True, color="123A5A")
    ws.merge_cells(start_row=satir, start_column=1, end_row=satir, end_column=6)
    return satir + 1


def _ozet_sayfasi(ws: Worksheet, project: Any, results: Mapping[str, Any]) -> None:
    """Özet sekmesini oluşturur (künye, kabuller, modül özeti)."""
    satir = _bolum(ws, 1, "PROJE KÜNYESİ")
    satir = _tablo(ws, satir, ["Alan", "Değer"], kunye_satirlari(project)) + 2
    satir = _bolum(ws, satir, "TASARIM KABULLERİ")
    satir = _tablo(ws, satir, ["Kabul", "Değer"], kabul_satirlari(project)) + 2
    satir = _bolum(ws, satir, "MODÜL ÖZETİ")
    ozet = [[modul_adi(r, k), fmt(val(r, "scenario")), len(val(r, "results", [])),
             len(val(r, "steps", [])), len(val(r, "bom", [])), len(val(r, "issues", []))]
            for k, r in results.items()]
    satir = _tablo(ws, satir, ["Modül", "Senaryo", "Sonuç", "Adım", "BOM", "Uyarı"], ozet) + 2
    _bolum(ws, satir, "BELGE")
    _tablo(ws, satir + 1, ["Alan", "Değer"],
           [["Biçim", "Excel (.xlsx)"], ["Kaynak", "CalculationService"]])
    ws.freeze_panes = "A2"


def _sheet_adi(wb: Workbook, ad: str) -> str:
    """Excel'in 31 karakter sınırına uyan benzersiz sekme adı üretir."""
    temiz = "".join(c for c in ad if c not in "\\/*?:[]")[:31] or "Modul"
    if temiz not in wb.sheetnames:
        return temiz
    for n in range(2, 100):
        aday = f"{temiz[:28]}_{n}"
        if aday not in wb.sheetnames:
            return aday
    return temiz


def _modul_sayfasi(wb: Workbook, anahtar: str, result: Any) -> None:
    """Tek modül için girdiler, adımlar, sonuçlar ve standart atıflar sekmesini kurar."""
    ws = wb.create_sheet(_sheet_adi(wb, modul_adi(result, anahtar)))
    satir = _bolum(ws, 1, f"{modul_adi(result, anahtar)} — Hesap Raporu")
    satir = _tablo(ws, satir, ["Alan", "Değer"],
                   [["Senaryo", fmt(val(result, "scenario"))],
                    ["Modül", modul_adi(result, anahtar)]]) + 2
    satir = _bolum(ws, satir, "HESAP ADIMLARI / ARA SONUÇLAR")
    adimlar = [[a["ad"], a["formul"], a["girdiler"], a["ciktilar"], a["not"]]
               for a in adim_listesi(result)] or [["—", "—", "—", "—", "—"]]
    satir = _tablo(ws, satir, ["Adım", "Formül", "Girdiler", "Çıktılar", "Not"], adimlar) + 2
    satir = _bolum(ws, satir, "SONUÇLAR")
    satir = _tablo(ws, satir, SONUC_BASLIKLARI, sonuc_tablosu(result),
                   ["—", "—", "birim", "—", "—"]) + 2
    satir = _bolum(ws, satir, "STANDART ATIFLARI")
    atiflar = sorted({r[3] for r in sonuc_tablosu(result) if r[3]})
    _tablo(ws, satir, ["Standart"], [[a] for a in atiflar] or [["—"]])
    ws.freeze_panes = "A2"


def export(project: "Project", results: dict[str, "CalculationResult"], path: Path) -> Path:
    """Projeyi ve hesap sonuçlarını biçimlendirilmiş Excel dosyasına yazar."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Özet"
    _ozet_sayfasi(ws, project, results)
    for anahtar, result in results.items():
        _modul_sayfasi(wb, anahtar, result)
    bom_ws = wb.create_sheet("BOM")
    _tablo(bom_ws, 1, BOM_BASLIKLARI, bom_listesi(results))
    bom_ws.freeze_panes = "A2"
    uy_ws = wb.create_sheet("Uyarılar")
    satir = _tablo(uy_ws, 1, SORUN_BASLIKLARI, tum_uyarilar(results))
    satir = _bolum(uy_ws, satir + 2, "KONTROL LİSTESİ")
    _tablo(uy_ws, satir, ["Modül", "Kontrol", "Sonuç", "Açıklama"], kontrol_listesi(results))
    uy_ws.freeze_panes = "A2"
    wb.save(str(path))
    return path
