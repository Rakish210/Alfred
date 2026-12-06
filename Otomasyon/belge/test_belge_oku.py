"""``belge_oku`` betiğinin uçtan uca testleri.

Testler betiği alt süreçte çalıştırır; geçici dosyalar ``TemporaryDirectory``
içinde üretilip otomatik silinir. Ağ kullanılmaz.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BETIK = Path(__file__).with_name("belge_oku.py")


def betigi_calistir(*argumanlar: str) -> subprocess.CompletedProcess[str]:
    """Betiği alt süreçte çalıştırıp sonucu döndürür."""
    return subprocess.run(
        [sys.executable, str(BETIK), *argumanlar],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


class BelgeOkuTestleri(unittest.TestCase):
    """Betiğin biçim bazlı çıktı ve hata davranışını doğrular."""

    def setUp(self) -> None:
        """Her test için boş geçici dizin açar."""
        self._dizin = tempfile.TemporaryDirectory()
        self.kok = Path(self._dizin.name)

    def tearDown(self) -> None:
        """Geçici dizini siler."""
        self._dizin.cleanup()

    def _pdf_olustur(self, ad: str, sayfalar: list[str]) -> Path:
        """Verilen metinlerle çok sayfalı, metin katmanlı PDF üretir."""
        import pymupdf

        yol = self.kok / ad
        belge = pymupdf.open()
        try:
            for metin in sayfalar:
                sayfa = belge.new_page()
                sayfa.insert_text((72, 100), metin, fontsize=12)
            belge.save(str(yol))
        finally:
            belge.close()
        return yol

    def _docx_olustur(self, ad: str) -> Path:
        """Paragraf ve tablo içeren DOCX üretir."""
        from docx import Document

        yol = self.kok / ad
        belge = Document()
        belge.add_paragraph("Paragraf metni")
        tablo = belge.add_table(rows=2, cols=2)
        tablo.cell(0, 0).text = "Ad"
        tablo.cell(0, 1).text = "Deger"
        tablo.cell(1, 0).text = "Satir"
        tablo.cell(1, 1).text = "42"
        belge.save(str(yol))
        return yol

    def _xlsx_olustur(self, ad: str) -> Path:
        """İki çalışma sayfalı XLSX üretir."""
        from openpyxl import Workbook

        yol = self.kok / ad
        kitap = Workbook()
        sayfa = kitap.active
        sayfa.title = "Birinci"
        sayfa.append(["Ad", "Sayi"])
        sayfa.append(["a", 1])
        ikinci = kitap.create_sheet("Ikinci")
        ikinci.append(["X", "Y"])
        ikinci.append(["b", 2])
        kitap.save(str(yol))
        return yol

    def _goruntulu_pdf_olustur(self, ad: str) -> Path:
        """Metin katmanı olmayan, yalnızca görüntü içeren PDF üretir."""
        import pymupdf

        kaynak = pymupdf.open()
        try:
            sayfa = kaynak.new_page()
            sayfa.insert_text((72, 120), "OCR TEST 123", fontsize=24)
            resim = sayfa.get_pixmap(dpi=150).tobytes("png")
        finally:
            kaynak.close()
        yol = self.kok / ad
        belge = pymupdf.open()
        try:
            hedef = belge.new_page()
            hedef.insert_image(hedef.rect, stream=resim)
            belge.save(str(yol))
        finally:
            belge.close()
        return yol

    def test_pdf_tum_sayfalar(self) -> None:
        """--sayfa verilmezse tüm sayfalar sırayla çıkar."""
        pdf = self._pdf_olustur("ornek.pdf", ["Alpha page text", "Beta page text"])
        sonuc = betigi_calistir(str(pdf))
        self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
        self.assertIn("# ornek.pdf", sonuc.stdout)
        self.assertIn("## Sayfa 1", sonuc.stdout)
        self.assertIn("Alpha page text", sonuc.stdout)
        self.assertIn("## Sayfa 2", sonuc.stdout)
        self.assertIn("Beta page text", sonuc.stdout)
        self.assertLess(sonuc.stdout.index("Sayfa 1"), sonuc.stdout.index("Sayfa 2"))

    def test_pdf_sayfa_secimi(self) -> None:
        """--sayfa tek sayfa seçimini uygular."""
        pdf = self._pdf_olustur("secim.pdf", ["Alpha page text", "Beta page text"])
        sonuc = betigi_calistir(str(pdf), "--sayfa", "2")
        self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
        self.assertIn("## Sayfa 2", sonuc.stdout)
        self.assertIn("Beta page text", sonuc.stdout)
        self.assertNotIn("## Sayfa 1", sonuc.stdout)
        self.assertNotIn("Alpha page text", sonuc.stdout)

    def test_pdf_sayfa_araligi(self) -> None:
        """--sayfa aralık gösterimini (1-2) destekler."""
        pdf = self._pdf_olustur("aralik.pdf", ["Alpha page text", "Beta page text"])
        sonuc = betigi_calistir(str(pdf), "--sayfa", "1-2")
        self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
        self.assertIn("## Sayfa 1", sonuc.stdout)
        self.assertIn("## Sayfa 2", sonuc.stdout)

    def test_pdf_json(self) -> None:
        """--json beklenen anahtarları ve sayfa sayısını verir."""
        pdf = self._pdf_olustur("json.pdf", ["Alpha page text", "Beta page text"])
        sonuc = betigi_calistir(str(pdf), "--json")
        self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
        veri = json.loads(sonuc.stdout)
        self.assertEqual(
            set(veri), {"dosya", "tur", "sayfa_sayisi", "metin", "uyarilar"}
        )
        self.assertEqual(veri["tur"], "pdf")
        self.assertEqual(veri["sayfa_sayisi"], 2)
        self.assertIn("Alpha page text", veri["metin"])
        self.assertIsInstance(veri["uyarilar"], list)

    def test_max_karakter(self) -> None:
        """--max-karakter aşılınca metin kesilir ve not eklenir."""
        pdf = self._pdf_olustur("uzun.pdf", ["Alpha page text"])
        sonuc = betigi_calistir(str(pdf), "--max-karakter", "30")
        self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
        self.assertIn("(kısaltıldı)", sonuc.stdout)
        self.assertLessEqual(len(sonuc.stdout.strip()), 30)

    def test_docx_paragraf_ve_tablo(self) -> None:
        """DOCX paragrafları ve tabloları Markdown olarak çıkar."""
        docx_yolu = self._docx_olustur("ornek.docx")
        sonuc = betigi_calistir(str(docx_yolu))
        self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
        self.assertIn("Paragraf metni", sonuc.stdout)
        self.assertIn("| Ad | Deger |", sonuc.stdout)
        self.assertIn("| --- | --- |", sonuc.stdout)
        self.assertIn("| Satir | 42 |", sonuc.stdout)

    def test_xlsx_tum_sayfalar(self) -> None:
        """--sheet verilmezse bütün çalışma sayfaları çıkar."""
        xlsx = self._xlsx_olustur("ornek.xlsx")
        sonuc = betigi_calistir(str(xlsx))
        self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
        self.assertIn("## Birinci", sonuc.stdout)
        self.assertIn("## Ikinci", sonuc.stdout)
        self.assertIn("| Ad | Sayi |", sonuc.stdout)

    def test_xlsx_sheet_filtresi(self) -> None:
        """--sheet yalnızca istenen sayfayı çıkarır."""
        xlsx = self._xlsx_olustur("filtre.xlsx")
        sonuc = betigi_calistir(str(xlsx), "--sheet", "Ikinci")
        self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
        self.assertIn("## Ikinci", sonuc.stdout)
        self.assertIn("| X | Y |", sonuc.stdout)
        self.assertNotIn("## Birinci", sonuc.stdout)
        self.assertNotIn("| Ad | Sayi |", sonuc.stdout)

    def test_xlsx_olmayan_sheet(self) -> None:
        """Var olmayan çalışma sayfası çıkış kodu 2 verir."""
        xlsx = self._xlsx_olustur("eksik.xlsx")
        sonuc = betigi_calistir(str(xlsx), "--sheet", "Yok")
        self.assertEqual(sonuc.returncode, 2)
        self.assertIn("sayfa bulunamadı", sonuc.stderr)

    def test_olmayan_dosya(self) -> None:
        """Olmayan dosya için çıkış kodu 2 döner."""
        sonuc = betigi_calistir(str(self.kok / "yok.pdf"))
        self.assertEqual(sonuc.returncode, 2)
        self.assertIn("bulunamadı", sonuc.stderr)

    def test_desteklenmeyen_tur(self) -> None:
        """Desteklenmeyen uzantı için çıkış kodu 2 döner."""
        yol = self.kok / "not.txt"
        yol.write_text("metin", encoding="utf-8")
        sonuc = betigi_calistir(str(yol))
        self.assertEqual(sonuc.returncode, 2)
        self.assertIn("desteklenmeyen dosya türü", sonuc.stderr)

    def test_ocr(self) -> None:
        """Taranmış (görüntü) PDF tesseract ile okunur; yoksa test atlanır."""
        if shutil.which("tesseract") is None:
            self.skipTest("tesseract sistemde yok")
        pdf = self._goruntulu_pdf_olustur("taranmis.pdf")
        sonuc = betigi_calistir(str(pdf), "--ocr", "auto")
        self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
        self.assertIn("## Sayfa 1 (OCR)", sonuc.stdout)


if __name__ == "__main__":
    unittest.main()
