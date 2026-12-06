"""Belgeleri (PDF, DOCX, XLSX) Markdown'a çeviren salt-okunur okuyucu.

Kullanım::

    python belge_oku.py DOSYA [--sayfa 1-3,5] [--sheet AD]
                        [--max-karakter 20000] [--ocr auto|her-zaman|asla] [--json]

Hiçbir dosya değiştirilmez; OCR için oluşturulan geçici PNG her durumda silinir.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

PDF_UZANTI = ".pdf"
DOCX_UZANTI = ".docx"
XLSX_UZANTI = ".xlsx"
DESTEKLENEN_UZANTILAR = (PDF_UZANTI, DOCX_UZANTI, XLSX_UZANTI)

# Metin katmanı bu eşikten kısaysa sayfa taranmış kabul edilir ve OCR denenir.
OCR_MIN_METIN = 50
OCR_DPI = 300
OCR_DIL = "tur+eng+rus"
OCR_PSM = "3"

VARSAYILAN_MAKS_KARAKTER = 20000
KISALTMA_NOTU = "(kısaltıldı)"

XLSX_MAKS_SATIR = 200
XLSX_KESME_NOTU = f"(ilk {XLSX_MAKS_SATIR} satır)"


def pymupdf_yukle() -> Any:
    """PyMuPDF modülünü döndürür; yeni ad yoksa eski ``fitz`` adına düşer."""
    try:
        import pymupdf

        return pymupdf
    except ImportError:
        import fitz

        return fitz


def sayfa_secimi_ayristir(deger: str, toplam: int) -> list[int]:
    """``1-3,5`` biçimini 1 tabanlı, sıralı ve tekrarsız sayfa listesine çevirir.

    Belge sınırı dışındaki sayfalar sessizce atlanır. Biçim geçersizse ya da
    seçim boş kalırsa ``ValueError`` yükseltir.
    """
    secim: list[int] = []
    for parca in deger.split(","):
        parca = parca.strip()
        if not parca:
            continue
        if "-" in parca:
            bas, _, son = parca.partition("-")
            try:
                alt, ust = int(bas), int(son)
            except ValueError as hata:
                raise ValueError(f"geçersiz sayfa aralığı: {parca}") from hata
            if alt > ust:
                raise ValueError(f"sayfa aralığı ters: {parca}")
            adaylar = range(alt, ust + 1)
        else:
            try:
                adaylar = [int(parca)]
            except ValueError as hata:
                raise ValueError(f"geçersiz sayfa numarası: {parca}") from hata
        secim.extend(sayi for sayi in adaylar if 1 <= sayi <= toplam)
    if not secim:
        raise ValueError(f"sayfa seçimi belge aralığında değil: {deger}")
    return sorted(set(secim))


def _tesseract_oku(png_yolu: str) -> tuple[str, str | None]:
    """PNG'yi tesseract ile okur; ``(metin, uyarı)`` döndürür. Uyarı yoksa ``None``."""
    komut = ["tesseract", png_yolu, "stdout", "-l", OCR_DIL, "--psm", OCR_PSM]
    try:
        sonuc = subprocess.run(
            komut,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError:
        return "", "tesseract bulunamadı; OCR atlandı"
    if sonuc.returncode != 0:
        return "", f"tesseract hata kodu döndürdü: {sonuc.returncode}"
    return sonuc.stdout.strip(), None


def _sayfa_ocr(sayfa: Any, uyarilar: list[str]) -> tuple[str, bool]:
    """Sayfayı 300 dpi PNG'ye render edip OCR uygular; ``(metin, başarılı)`` döndürür."""
    gecici_yol = ""
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as gecici:
            gecici_yol = gecici.name
        sayfa.get_pixmap(dpi=OCR_DPI).save(gecici_yol)
        metin, uyari = _tesseract_oku(gecici_yol)
        if uyari:
            if uyari not in uyarilar:  # aynı uyarı sayfa başına tekrarlanmasın
                uyarilar.append(uyari)
            return "", False
        return metin, True
    finally:
        if gecici_yol and os.path.exists(gecici_yol):
            os.unlink(gecici_yol)


def _sayfa_metni(sayfa: Any, no: int, ocr_modu: str, uyarilar: list[str]) -> str:
    """Tek PDF sayfasının Markdown bloğunu üretir; OCR gerekiyorsa uygular."""
    metin = sayfa.get_text("text").strip()
    ocr_gerekli = ocr_modu == "her-zaman" or (
        ocr_modu == "auto" and len(metin) < OCR_MIN_METIN
    )
    if not ocr_gerekli:
        return f"## Sayfa {no}\n\n{metin}" if metin else f"## Sayfa {no}"
    ocr_metni, basarili = _sayfa_ocr(sayfa, uyarilar)
    if basarili:
        baslik = f"## Sayfa {no} (OCR)"
        return f"{baslik}\n\n{ocr_metni}" if ocr_metni else baslik
    # OCR yapılamadıysa mevcut metin katmanı korunur.
    return f"## Sayfa {no}\n\n{metin}" if metin else f"## Sayfa {no}"


def pdf_isle(
    yol: Path, sayfa_secimi: str | None, ocr_modu: str, uyarilar: list[str]
) -> tuple[str, int]:
    """PDF'i Markdown gövdesine çevirir; ``(gövde, işlenen sayfa sayısı)`` döndürür."""
    pymupdf = pymupdf_yukle()
    parcalar: list[str] = []
    with pymupdf.open(str(yol)) as belge:
        toplam = belge.page_count
        sayfalar = (
            sayfa_secimi_ayristir(sayfa_secimi, toplam)
            if sayfa_secimi
            else list(range(1, toplam + 1))
        )
        for no in sayfalar:
            parcalar.append(_sayfa_metni(belge[no - 1], no, ocr_modu, uyarilar))
    return "\n\n".join(parcalar), len(sayfalar)


def _hucre_kacis(metin: str) -> str:
    """Markdown tablo hücresi için ``|`` ve satır sonlarını kaçırır."""
    return metin.replace("|", "\\|").replace("\n", " ").strip()


def markdown_tablo(satirlar: list[list[str]]) -> str:
    """Satır listesini Markdown tablosuna çevirir; ilk satır başlık olur."""
    if not satirlar:
        return ""
    genislik = max(len(satir) for satir in satirlar)
    duzenli = [satir + [""] * (genislik - len(satir)) for satir in satirlar]
    satirlar_md = [
        "| " + " | ".join(duzenli[0]) + " |",
        "| " + " | ".join(["---"] * genislik) + " |",
    ]
    satirlar_md.extend("| " + " | ".join(satir) + " |" for satir in duzenli[1:])
    return "\n".join(satirlar_md)


def _docx_tablosu(tablo: Any) -> str:
    """python-docx tablosunu Markdown tablosuna çevirir."""
    satirlar = [
        [_hucre_kacis(hucre.text) for hucre in satir.cells] for satir in tablo.rows
    ]
    return markdown_tablo(satirlar)


def docx_isle(yol: Path) -> str:
    """DOCX gövdesini paragraf ve tablo sırasını koruyarak Markdown'a çevirir."""
    from docx import Document
    from docx.oxml.ns import qn
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    belge = Document(str(yol))
    parcalar: list[str] = []
    for oge in belge.element.body.iterchildren():
        if oge.tag == qn("w:p"):
            metin = Paragraph(oge, belge).text.strip()
            if metin:
                parcalar.append(metin)
        elif oge.tag == qn("w:tbl"):
            tablo_md = _docx_tablosu(Table(oge, belge))
            if tablo_md:
                parcalar.append(tablo_md)
    return "\n\n".join(parcalar)


def _hucre_metni(deger: Any) -> str:
    """Excel hücre değerini Markdown hücresine uygun metne çevirir."""
    if deger is None:
        return ""
    if isinstance(deger, float) and deger.is_integer():
        return str(int(deger))
    if isinstance(deger, datetime):
        return deger.isoformat(sep=" ")
    return _hucre_kacis(str(deger))


def _xlsx_sayfa_govdesi(sayfa: Any) -> tuple[str, bool]:
    """Tek çalışma sayfasını Markdown tablosuna çevirir; ``(gövde, kesildi)`` döndürür."""
    satirlar: list[list[str]] = []
    kesildi = False
    for indeks, satir in enumerate(sayfa.iter_rows(values_only=True)):
        if indeks >= XLSX_MAKS_SATIR:
            kesildi = True
            break
        satirlar.append([_hucre_metni(deger) for deger in satir])
    while satirlar and not any(satirlar[0]):
        satirlar.pop(0)
    while satirlar and not any(satirlar[-1]):
        satirlar.pop()
    return markdown_tablo(satirlar), kesildi


def xlsx_isle(yol: Path, sheet_adi: str | None) -> tuple[str, int]:
    """XLSX sayfalarını Markdown tablolarına çevirir; ``(gövde, sayfa sayısı)`` döndürür."""
    from openpyxl import load_workbook

    kitap = load_workbook(str(yol), read_only=True, data_only=True)
    try:
        adlar = list(kitap.sheetnames)
        if sheet_adi and sheet_adi not in adlar:
            raise ValueError(
                f"sayfa bulunamadı: {sheet_adi} (mevcut: {', '.join(adlar)})"
            )
        secili = [sheet_adi] if sheet_adi else adlar
        parcalar: list[str] = []
        for ad in secili:
            govde, kesildi = _xlsx_sayfa_govdesi(kitap[ad])
            bolum = f"## {ad}"
            if govde:
                bolum += f"\n\n{govde}"
            if kesildi:
                bolum += f"\n\n{XLSX_KESME_NOTU}"
            parcalar.append(bolum)
    finally:
        kitap.close()
    return "\n\n".join(parcalar), len(secili)


def _belgeyi_isle(
    dosya: Path, uzanti: str, ayarlar: argparse.Namespace, uyarilar: list[str]
) -> tuple[str, int]:
    """Uzantıya göre doğru işleyiciyi çağırır; ``(gövde, sayfa sayısı)`` döndürür."""
    if uzanti != XLSX_UZANTI and ayarlar.sheet:
        uyarilar.append("--sheet yalnızca XLSX dosyalarında kullanılır")
    if uzanti != PDF_UZANTI and ayarlar.sayfa:
        uyarilar.append("--sayfa yalnızca PDF dosyalarında kullanılır")
    if uzanti == PDF_UZANTI:
        return pdf_isle(dosya, ayarlar.sayfa, ayarlar.ocr, uyarilar)
    if uzanti == DOCX_UZANTI:
        return docx_isle(dosya), 1
    return xlsx_isle(dosya, ayarlar.sheet)


def _kisalt(metin: str, sinir: int) -> str:
    """Metni karakter sınırına göre keser ve sonuna kısaltma notu ekler."""
    if sinir <= 0 or len(metin) <= sinir:
        return metin
    kesik = metin[: max(0, sinir - len(KISALTMA_NOTU) - 1)].rstrip()
    return f"{kesik} {KISALTMA_NOTU}"


def _hata(mesaj: str) -> int:
    """Hatayı stderr'e yazar ve çıkış kodu 2 döndürür."""
    print(f"hata: {mesaj}", file=sys.stderr)
    return 2


def _argumanlari_ayristir(argv: Sequence[str] | None) -> argparse.Namespace:
    """Komut satırı argümanlarını ayrıştırır."""
    ayristirici = argparse.ArgumentParser(
        description="Belgeleri (PDF, DOCX, XLSX) Markdown'a çevirir."
    )
    ayristirici.add_argument("dosya", help="Okunacak dosya yolu")
    ayristirici.add_argument("--sayfa", help="PDF sayfa seçimi, ör. 1-3,5")
    ayristirici.add_argument("--sheet", help="XLSX çalışma sayfası adı")
    ayristirici.add_argument(
        "--max-karakter",
        dest="max_karakter",
        type=int,
        default=VARSAYILAN_MAKS_KARAKTER,
        help=f"Metin sınırı (varsayılan {VARSAYILAN_MAKS_KARAKTER})",
    )
    ayristirici.add_argument(
        "--ocr", choices=("auto", "her-zaman", "asla"), default="auto"
    )
    ayristirici.add_argument(
        "--json", action="store_true", help="Çıktıyı UTF-8 JSON olarak yaz"
    )
    return ayristirici.parse_args(argv)


def _json_yaz(veri: dict[str, Any]) -> None:
    """Sonucu UTF-8 JSON olarak stdout'a yazar."""
    sys.stdout.write(json.dumps(veri, ensure_ascii=False, indent=2) + "\n")


def main(argv: Sequence[str] | None = None) -> int:
    """Komut satırı girişini işler; çıkış kodunu döndürür."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    ayarlar = _argumanlari_ayristir(argv)
    dosya = Path(ayarlar.dosya)
    if not dosya.is_file():
        return _hata(f"dosya bulunamadı: {dosya}")
    uzanti = dosya.suffix.lower()
    if uzanti not in DESTEKLENEN_UZANTILAR:
        destek = ", ".join(DESTEKLENEN_UZANTILAR)
        tur_adi = uzanti or "(uzantısız)"
        return _hata(f"desteklenmeyen dosya türü: {tur_adi} (desteklenen: {destek})")

    uyarilar: list[str] = []
    try:
        govde, sayfa_sayisi = _belgeyi_isle(dosya, uzanti, ayarlar, uyarilar)
    except (ValueError, ImportError) as hata:
        return _hata(str(hata))
    except Exception as hata:  # bozuk/okunamayan belge
        return _hata(f"belge okunamadı: {hata}")

    metin = _kisalt(f"# {dosya.name}\n\n{govde}".rstrip(), ayarlar.max_karakter)
    for uyari in uyarilar:
        print(f"uyarı: {uyari}", file=sys.stderr)
    if ayarlar.json:
        _json_yaz(
            {
                "dosya": str(dosya),
                "tur": uzanti.lstrip("."),
                "sayfa_sayisi": sayfa_sayisi,
                "metin": metin,
                "uyarilar": uyarilar,
            }
        )
    else:
        print(metin)
    return 0


if __name__ == "__main__":
    sys.exit(main())
