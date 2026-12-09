"""Ayrıştırılmış birim fiyat JSON'undan biçimlendirilmiş Excel dosyası üretir.

Excel, PDF'ten değil JSON'dan üretilir; JSON zaten koordinat tabanlı ayrıştırma
ile doğrulanmış kayıtları taşır. Dosya tek sayfadan oluşur ve sayfa adı ay ile
yılı taşır. Üretim sonunda dosya openpyxl ile yeniden açılıp sayfa adı ve satır
sayısı doğrulanır; tutmazsa ``ExcelHatasi`` fırlatılır.

Montaj bedeli zaten birim fiyatın içindedir; bu yüzden ayrı ``Toplam`` sütunu
üretilmez.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

SAYFA_ADI_DESENI = "Birim Fiyat {ay_no:02d}-{yil}"
SAYI_BICIMI = "#,##0.00"
BASLIK_DOLGU_RENGI = "1F4E78"
BASLIK_YAZI_RENGI = "FFFFFF"

BASLIKLAR = [
    "Bölüm",
    "Kategori",
    "Alt kategori",
    "Poz",
    "Tanım",
    "Birim",
    "Birim Fiyat",
    "Montaj Bedeli",
]

# Sütun genişlikleri BASLIKLAR sırasıyla aynıdır.
SUTUN_GENISLIKLERI = [24, 36, 52, 16, 60, 8, 16, 16]

# Sayı biçimi uygulanacak sütunlar (1 tabanlı): Birim Fiyat, Montaj Bedeli.
SAYI_SUTUNLARI = (7, 8)

# Ortalanacak sütunlar (1 tabanlı): Birim, Birim Fiyat, Montaj Bedeli.
ORTA_SUTUNLARI = (6, 7, 8)


class ExcelHatasi(Exception):
    """Excel üretimi veya bütünlük doğrulaması başarısız olduğunda fırlatılır."""


def _sayfa_adi(ay_no: int, yil: int) -> str:
    """Ay numarası ve yıldan ``Birim Fiyat MM-YYYY`` biçiminde sayfa adı üretir."""
    return SAYFA_ADI_DESENI.format(ay_no=ay_no, yil=yil)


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
        ws.append(
            [
                kayit.get("bolum", ""),
                kayit.get("kategori", ""),
                kayit.get("altkategori") or "-",
                kayit.get("poz", ""),
                kayit.get("tanim", ""),
                kayit.get("birim", ""),
                kayit.get("birim_fiyat"),
                kayit.get("montaj_bedeli"),
            ]
        )

    for indeks, genislik in enumerate(SUTUN_GENISLIKLERI, start=1):
        ws.column_dimensions[get_column_letter(indeks)].width = genislik

    for satir in ws.iter_rows(min_row=2):
        for sutun in SAYI_SUTUNLARI:
            satir[sutun - 1].number_format = SAYI_BICIMI

    ortali = Alignment(horizontal="center", vertical="center")
    for satir in ws.iter_rows(min_row=1):
        for sutun in ORTA_SUTUNLARI:
            satir[sutun - 1].alignment = ortali

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(BASLIKLAR))}{ws.max_row}"


def _icerik_oku(json_yolu: Path) -> tuple[list[dict[str, Any]], int]:
    """JSON dosyasını okuyup kayıtları ve beklenen kayıt sayısını döndürür."""
    icerik = json.loads(json_yolu.read_text(encoding="utf-8"))
    kayitlar = list(icerik.get("kayitlar") or [])
    kayit_sayisi = int(icerik.get("kayit_sayisi", len(kayitlar)))
    if any(
        "bolum" not in kayit or "kategori" not in kayit or "altkategori" not in kayit
        for kayit in kayitlar
    ):
        raise ExcelHatasi(
            "JSON eski şemada; Bölüm/Kategori/Alt kategori üretimi için PDF yeniden ayrıştırılmalı"
        )
    return kayitlar, kayit_sayisi


def _butunluk_dogrula(
    xlsx_yolu: Path, beklenen_sayfa: str, beklenen_satir: int
) -> None:
    """Yazılan dosyayı read_only açıp başlıkları ve satır sayısını doğrular."""
    kitap = load_workbook(xlsx_yolu, read_only=True)
    try:
        if kitap.sheetnames != [beklenen_sayfa]:
            raise ExcelHatasi(
                f"Beklenen tek sayfa '{beklenen_sayfa}', bulunan {kitap.sheetnames}"
            )
        sayfa = kitap[beklenen_sayfa]
        basliklar = [
            hucre.value for hucre in next(sayfa.iter_rows(min_row=1, max_row=1))
        ]
        toplam = sayfa.max_row
    finally:
        kitap.close()
    if basliklar != BASLIKLAR:
        raise ExcelHatasi(f"Başlık satırı beklenenden farklı: {basliklar}")
    if toplam != beklenen_satir:
        raise ExcelHatasi(
            f"Satır sayısı uyuşmuyor: beklenen {beklenen_satir}, bulunan {toplam}"
        )


def excel_uret(
    json_yolu: Path,
    xlsx_yolu: Path,
    ay_no: int,
    yil: int,
) -> dict[str, Any]:
    """JSON kayıtlarından biçimlendirilmiş, tek sayfalı Excel dosyası üretir.

    Args:
        json_yolu: Kayıtları taşıyan JSON dosyası.
        xlsx_yolu: Üretilecek Excel dosyasının yolu.
        ay_no: Sayfa adında kullanılacak ay numarası (1-12).
        yil: Sayfa adında kullanılacak yıl.

    Returns:
        ``boyut``, ``sha256``, ``satir`` (başlık hariç veri satırı) ve ``sayfa``
        (sayfa adı) anahtarlarını taşıyan sözlük.

    Raises:
        ExcelHatasi: Dosya yazılamazsa veya bütünlük doğrulaması tutmazsa.
    """
    sayfa_adi = _sayfa_adi(ay_no, yil)
    try:
        kayitlar, kayit_sayisi = _icerik_oku(json_yolu)
        kitap = Workbook()
        birim_sayfasi = kitap.active
        birim_sayfasi.title = sayfa_adi
        _birim_fiyat_sayfasi(birim_sayfasi, kayitlar)
        xlsx_yolu.parent.mkdir(parents=True, exist_ok=True)
        kitap.save(xlsx_yolu)
    except ExcelHatasi:
        raise
    except (OSError, ValueError, KeyError, TypeError) as hata:
        raise ExcelHatasi(f"Excel üretilemedi: {hata}") from hata

    _butunluk_dogrula(xlsx_yolu, sayfa_adi, kayit_sayisi + 1)
    icerik = xlsx_yolu.read_bytes()
    return {
        "boyut": len(icerik),
        "sha256": hashlib.sha256(icerik).hexdigest(),
        "satir": len(kayitlar),
        "sayfa": sayfa_adi,
    }
