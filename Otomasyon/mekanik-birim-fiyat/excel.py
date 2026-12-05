"""Ayrıştırılmış birim fiyat JSON'undan biçimlendirilmiş Excel dosyası üretir.

Excel, PDF'ten değil JSON'dan üretilir; JSON zaten koordinat tabanlı ayrıştırma
ile doğrulanmış kayıtları taşır. Üretim sonunda dosya openpyxl ile yeniden
açılıp satır sayısı doğrulanır; tutmazsa ``ExcelHatasi`` fırlatılır.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ISTANBUL = ZoneInfo("Europe/Istanbul")

SAYFA_ADI = "Birim Fiyat"
BILGI_SAYFA_ADI = "Bilgi"
URETICI = "Alfred / mekanik-birim-fiyat"
SAYI_BICIMI = "#,##0.00"
BASLIK_DOLGU_RENGI = "1F4E78"
BASLIK_YAZI_RENGI = "FFFFFF"

BASLIKLAR = [
    "Bölüm",
    "Poz",
    "Tanım",
    "Birim",
    "Birim Fiyat",
    "Montaj Bedeli",
    "Toplam",
    "Uyarı",
]

# Sütun genişlikleri BASLIKLAR sırasıyla aynıdır.
SUTUN_GENISLIKLERI = [32, 16, 60, 8, 16, 16, 16, 30]

# Sayı biçimi uygulanacak sütunlar (1 tabanlı): Birim Fiyat, Montaj Bedeli, Toplam.
SAYI_SUTUNLARI = (5, 6, 7)


class ExcelHatasi(Exception):
    """Excel üretimi veya bütünlük doğrulaması başarısız olduğunda fırlatılır."""


def _toplam_hesapla(birim_fiyat: float | None, montaj_bedeli: float | None) -> float | None:
    """İki fiyat da varsa toplamı, biri yoksa ``None`` döndürür."""
    if birim_fiyat is None or montaj_bedeli is None:
        return None
    return birim_fiyat + montaj_bedeli


def _uyari_metni(kayit: dict[str, Any]) -> str:
    """Kaydın ``supheli`` listesini tek metne birleştirir; boşsa boş döndürür."""
    return "; ".join(kayit.get("supheli") or [])


def _birim_fiyat_sayfasi(ws: Any, kayitlar: list[dict[str, Any]]) -> None:
    """Birim fiyat sayfasını başlık, satırlar ve biçimlendirmeyle doldurur."""
    ws.append(BASLIKLAR)

    baslik_yazi = Font(bold=True, color=BASLIK_YAZI_RENGI)
    baslik_dolgu = PatternFill(
        start_color=BASLIK_DOLGU_RENGI,
        end_color=BASLIK_DOLGU_RENGI,
        fill_type="solid",
    )
    for hucre in ws[1]:
        hucre.font = baslik_yazi
        hucre.fill = baslik_dolgu

    for kayit in kayitlar:
        birim_fiyat = kayit.get("birim_fiyat")
        montaj_bedeli = kayit.get("montaj_bedeli")
        ws.append(
            [
                kayit.get("bolum", ""),
                kayit.get("poz", ""),
                kayit.get("tanim", ""),
                kayit.get("birim", ""),
                birim_fiyat,
                montaj_bedeli,
                _toplam_hesapla(birim_fiyat, montaj_bedeli),
                _uyari_metni(kayit),
            ]
        )

    for indeks, genislik in enumerate(SUTUN_GENISLIKLERI, start=1):
        ws.column_dimensions[get_column_letter(indeks)].width = genislik

    for satir in ws.iter_rows(min_row=2):
        for sutun in SAYI_SUTUNLARI:
            satir[sutun - 1].number_format = SAYI_BICIMI

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(BASLIKLAR))}{ws.max_row}"


def _bilgi_sayfasi(ws: Any, manifest_bilgi: dict[str, Any], kayit_sayisi: int) -> None:
    """Üretim bilgilerini anahtar/değer biçiminde ikinci sayfaya yazar."""
    satirlar = [
        ("Ay", manifest_bilgi.get("ay", "")),
        ("Yıl", manifest_bilgi.get("yil", "")),
        ("Kaynak URL", manifest_bilgi.get("kaynak_url", "")),
        ("PDF SHA-256", manifest_bilgi.get("pdf_sha256", "")),
        ("Kayıt sayısı", kayit_sayisi),
        ("Üretim zamanı", datetime.now(ISTANBUL).isoformat(timespec="seconds")),
        ("Üretici", URETICI),
    ]
    kalin = Font(bold=True)
    for anahtar, deger in satirlar:
        ws.append([anahtar, deger])
        ws.cell(row=ws.max_row, column=1).font = kalin
    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 70


def _icerik_oku(json_yolu: Path) -> tuple[list[dict[str, Any]], int]:
    """JSON dosyasını okuyup kayıtları ve beklenen kayıt sayısını döndürür."""
    icerik = json.loads(json_yolu.read_text(encoding="utf-8"))
    kayitlar = list(icerik.get("kayitlar") or [])
    kayit_sayisi = int(icerik.get("kayit_sayisi", len(kayitlar)))
    return kayitlar, kayit_sayisi


def _butunluk_dogrula(xlsx_yolu: Path, beklenen_satir: int) -> None:
    """Yazılan dosyayı read_only açıp satır sayısını doğrular."""
    kitap = load_workbook(xlsx_yolu, read_only=True)
    try:
        if SAYFA_ADI not in kitap.sheetnames:
            raise ExcelHatasi(f"'{SAYFA_ADI}' sayfası bulunamadı")
        toplam = kitap[SAYFA_ADI].max_row
    finally:
        kitap.close()
    if toplam != beklenen_satir:
        raise ExcelHatasi(
            f"Satır sayısı uyuşmuyor: beklenen {beklenen_satir}, bulunan {toplam}"
        )


def excel_uret(
    json_yolu: Path,
    xlsx_yolu: Path,
    manifest_bilgi: dict[str, Any],
) -> dict[str, Any]:
    """JSON kayıtlarından biçimlendirilmiş Excel dosyası üretir.

    Args:
        json_yolu: Kayıtları taşıyan JSON dosyası.
        xlsx_yolu: Üretilecek Excel dosyasının yolu.
        manifest_bilgi: ``ay``, ``yil``, ``kaynak_url`` ve ``pdf_sha256`` taşıyan sözlük.

    Returns:
        ``boyut``, ``sha256`` ve ``satir`` (başlık hariç veri satırı) anahtarlarını
        taşıyan sözlük.

    Raises:
        ExcelHatasi: Dosya yazılamazsa veya bütünlük doğrulaması tutmazsa.
    """
    try:
        kayitlar, kayit_sayisi = _icerik_oku(json_yolu)
        kitap = Workbook()
        birim_sayfasi = kitap.active
        birim_sayfasi.title = SAYFA_ADI
        _birim_fiyat_sayfasi(birim_sayfasi, kayitlar)
        _bilgi_sayfasi(kitap.create_sheet(BILGI_SAYFA_ADI), manifest_bilgi, kayit_sayisi)
        xlsx_yolu.parent.mkdir(parents=True, exist_ok=True)
        kitap.save(xlsx_yolu)
    except ExcelHatasi:
        raise
    except (OSError, ValueError, KeyError, TypeError) as hata:
        raise ExcelHatasi(f"Excel üretilemedi: {hata}") from hata

    _butunluk_dogrula(xlsx_yolu, kayit_sayisi + 1)
    icerik = xlsx_yolu.read_bytes()
    return {
        "boyut": len(icerik),
        "sha256": hashlib.sha256(icerik).hexdigest(),
        "satir": len(kayitlar),
    }
