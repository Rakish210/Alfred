#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""``build_translation_docx`` için kabul testleri.

Testler geçici klasörde gerçek .docx üretir ve dosyayı zip/XML düzeyinde
bağımsız olarak denetler: sayfa kırılması sayısı, run'larda Times New Roman
bağlaması, renk/gömülü görsel bulunmaması ve beklenen metinler. Ağ, PDF
dönüşümü veya harici doğrulama betiği kullanılmaz; her test sonunda geçici
klasör silinir.

Çalıştırma:
    python -m unittest discover -s C:\\Alfred\\Otomasyon\\ceviri -p "test_*.py"
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

from docx import Document
from docx.oxml.ns import qn

import build_translation_docx as btd

KOK = Path(__file__).resolve().parent
ORNEK_SPEC = KOK / "ornek_spec.json"
BETIK = KOK / "build_translation_docx.py"

# Test spec'i docstring'deki örnekle aynı kurgudadır: page2'de kalın/italik run.
SPEC = {
    "name": "testbelgesi",
    "page": {"width_mm": 210, "height_mm": 297,
             "margins_mm": {"top": 20, "bottom": 20, "left": 20, "right": 20}},
    "page1": [
        {"type": "centered_title", "text": "ПРИМЕР ДОКУМЕНТ", "size_pt": 16,
         "bold": True},
        {"type": "spacer", "lines": 1},
        {"type": "paragraph", "text": "Подписано в городе Москва.", "size_pt": 12},
    ],
    "page2": [
        {"type": "centered_title", "text": "SAMPLE DOCUMENT", "size_pt": 16,
         "bold": True},
        {"type": "spacer", "lines": 1},
        {"type": "paragraph", "size_pt": 12, "runs": [
            {"text": "If signed in "},
            {"text": "Moscow", "bold": True},
            {"text": " by "},
            {"text": "translator", "italic": True},
            {"text": "."},
        ]},
        {"type": "signature_table", "border": False,
         "rows": [["Signature", "Date"], ["____", "__ / __ / ____"]],
         "size_pt": 11},
    ],
}


def _belge_xml(yol: Path) -> ElementTree.Element:
    """docx paketindeki word/document.xml'i ayrıştırıp kök elemanı döndürür."""
    with zipfile.ZipFile(yol) as zf:
        return ElementTree.fromstring(zf.read("word/document.xml"))


def _kirilma_sayisi(yol: Path) -> int:
    """document.xml'deki w:br[@w:type='page'] sayısını bağımsız olarak sayar."""
    kok = _belge_xml(yol)
    return len(kok.findall(f".//{qn('w:br')}[@{qn('w:type')}='page']"))


def _belge_metni(yol: Path) -> str:
    """Belgedeki tüm w:t metinlerini tek dizgede birleştirir."""
    kok = _belge_xml(yol)
    return "".join(t.text or "" for t in kok.iter(qn("w:t")))


class _TemelTesti(unittest.TestCase):
    """Geçici klasör ve CLI yardımcılarını taşıyan ortak taban."""

    def setUp(self):
        """Her test için boş bir geçici klasör açar."""
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        """Geçici klasörü temizler."""
        self._tmp.cleanup()

    def _uret(self, single_page: bool) -> Path:
        """Spec'ten docx üretir; dosyanın oluştuğunu doğrular."""
        yol = self.tmp / ("tek.docx" if single_page else "iki.docx")
        rapor = btd.build(SPEC, yol, single_page=single_page)
        self.assertTrue(yol.is_file(), "docx üretilmedi")
        self.assertEqual(rapor["output"], str(yol))
        return yol

    def _spec_yaz(self, spec: dict | None = None) -> Path:
        """Spec'i geçici klasöre UTF-8 JSON olarak yazar."""
        yol = self.tmp / "spec.json"
        yol.write_text(json.dumps(spec or SPEC, ensure_ascii=False),
                       encoding="utf-8")
        return yol

    def _cli(self, *args: str, env_ek: dict | None = None):
        """Betiği ayrı süreçte çalıştırır; UTF-8 çözülmüş çıktı döndürür."""
        ortam = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        for anahtar, deger in (env_ek or {}).items():
            if deger is None:
                ortam.pop(anahtar, None)
            else:
                ortam[anahtar] = deger
        return subprocess.run(
            [sys.executable, str(BETIK), *args],
            capture_output=True, text=True, encoding="utf-8", env=ortam,
        )


class BelgeUretimTesti(_TemelTesti):
    """Üretim ve yapısal doğrulama testleri."""

    def test_iki_sayfa_tam_bir_kirilma(self):
        """Varsayılan mod tam olarak bir sayfa kırılması içerir."""
        yol = self._uret(single_page=False)
        self.assertEqual(_kirilma_sayisi(yol), 1)
        self.assertEqual(btd.count_page_breaks(yol), 1)

    def test_tek_sayfa_kirilma_yok_ve_page1_yok(self):
        """--single-page modunda kırılma yok, page1 metni de yazılmaz."""
        yol = self._uret(single_page=True)
        self.assertEqual(_kirilma_sayisi(yol), 0)
        self.assertEqual(btd.count_page_breaks(yol), 0)
        metin = _belge_metni(yol)
        self.assertIn("SAMPLE DOCUMENT", metin)
        self.assertNotIn("ПРИМЕР ДОКУМЕНТ", metin)

    def test_tum_runlarda_times_new_roman(self):
        """Her w:r içindeki rFonts dört öznitelikte de TNR olmalı."""
        for single_page in (False, True):
            with self.subTest(single_page=single_page):
                yol = self._uret(single_page)
                kok = _belge_xml(yol)
                runlar = list(kok.iter(qn("w:r")))
                self.assertTrue(runlar, "belgede run yok")
                for run in runlar:
                    rpr = run.find(qn("w:rPr"))
                    self.assertIsNotNone(rpr, "run rPr'siz")
                    rfonts = rpr.find(qn("w:rFonts"))
                    self.assertIsNotNone(rfonts, "run rFonts'suz")
                    for attr in btd.RFONT_ATTRS:
                        self.assertEqual(rfonts.get(qn("w:" + attr)),
                                         "Times New Roman")

    def test_renk_ve_gorsel_yok(self):
        """document.xml renk ve gömülü görsel/çizim içermez."""
        for single_page in (False, True):
            with self.subTest(single_page=single_page):
                yol = self._uret(single_page)
                kok = _belge_xml(yol)
                self.assertEqual(list(kok.iter(qn("w:color"))), [])
                self.assertEqual(list(kok.iter(qn("w:drawing"))), [])
                self.assertEqual(list(kok.iter(qn("w:pict"))), [])

    def test_beklenen_metinler_ve_run_bicimleri(self):
        """Metinler belgede; kalın/italik run'lar doğru biçimde."""
        yol = self._uret(single_page=False)
        metin = _belge_metni(yol)
        for beklenen in ("SAMPLE DOCUMENT", "Moscow", "translator",
                         "Signature", "Date"):
            self.assertIn(beklenen, metin)

        doc = Document(str(yol))
        paragraflar = [p for p in doc.paragraphs if p.text.startswith("If signed")]
        self.assertEqual(len(paragraflar), 1, "page2 paragrafı bulunamadı")
        runlar = {r.text: r for r in paragraflar[0].runs if r.text}
        self.assertTrue(runlar["Moscow"].bold)
        self.assertTrue(runlar["translator"].italic)
        self.assertFalse(bool(runlar["If signed in "].bold))

    def test_verify_her_iki_modda_basarili(self):
        """Yerel verify() iki modda da ok döndürür."""
        for single_page in (False, True):
            with self.subTest(single_page=single_page):
                yol = self._uret(single_page)
                sonuc = btd.verify(yol, single_page=single_page)
                self.assertTrue(sonuc["ok"], sonuc)

    def test_cikti_adi_ve_arsiv_klasoru(self):
        """ALFRED_KASA varsa çıktı <kasa>/05_Arsiv/Ceviri - <ad> - tarih.docx."""
        kasa = self.tmp / "kasa"
        with mock.patch.dict(os.environ, {"ALFRED_KASA": str(kasa)}):
            yol = btd.cikti_yolu(SPEC, self.tmp / "spec.json")
        self.assertEqual(yol.parent, kasa / "05_Arsiv")
        desen = rf"^Ceviri - testbelgesi - {date.today().isoformat()}\.docx$"
        self.assertRegex(yol.name, desen)

    def test_cikti_adi_spec_dosya_adina_duser(self):
        """Spec'te name yoksa kaynak dosya adı kullanılır; yasak karakter temizlenir."""
        with mock.patch.dict(os.environ, {"ALFRED_KASA": str(self.tmp)}):
            yol = btd.cikti_yolu({}, self.tmp / "rapor<1>?.json")
        self.assertRegex(yol.name, r"^Ceviri - rapor-1 - \d{4}-\d{2}-\d{2}\.docx$")

    def test_alfred_kasa_yoksa_varsayilan(self):
        """Ortam değişkeni boşsa işletim sistemine göre varsayılan arşiv."""
        with mock.patch.dict(os.environ, {"ALFRED_KASA": ""}):
            klasor = btd.arsiv_klasoru()
        self.assertEqual(klasor.name, "05_Arsiv")
        if os.name == "nt":
            self.assertEqual(klasor.parent,
                             Path(r"C:\Alfred\AlfredObsidian"))
        else:
            self.assertEqual(klasor.parent, Path("/srv/alfred/AlfredObsidian"))

    def test_ornek_spec_gecerli(self):
        """Depodaki ornek_spec.json üretilebilir bir spec'tir."""
        spec = json.loads(ORNEK_SPEC.read_text(encoding="utf-8"))
        yol = self.tmp / "ornek.docx"
        btd.build(spec, yol, single_page=False)
        self.assertTrue(yol.is_file())
        self.assertEqual(_kirilma_sayisi(yol), 1)
        self.assertIn("SAMPLE DOCUMENT", _belge_metni(yol))

    def test_kaynakta_yasakli_bagimlilik_yok(self):
        """Modül kaynağı Hermes/ağ/Gotenberg referansı içermez."""
        kaynak = Path(btd.__file__).read_text(encoding="utf-8").lower()
        for yasak in ("/opt/data", "hermes", "telegram", "gotenberg",
                      "subprocess", "import requests", "import urllib",
                      "import socket", "http.client"):
            self.assertNotIn(yasak, kaynak, f"yasaklı referans: {yasak}")


class CliTesti(_TemelTesti):
    """Nota'nın kullandığı bayrakların ve çıkış kodlarının testleri."""

    def test_cli_bayraklar_tek_sayfa(self):
        """--out-dir + --name + --single-page: tam ad, tek sayfa, kod 0."""
        spec_yolu = self._spec_yaz()
        cikti = self.tmp / "cikti"
        s = self._cli(str(spec_yolu), "--out-dir", str(cikti),
                      "--name", "cli denemesi", "--single-page")
        self.assertEqual(s.returncode, 0, s.stderr)
        rapor = json.loads(s.stdout)
        self.assertTrue(rapor["ok"])
        self.assertTrue(rapor["single_page"])
        beklenen = cikti / (f"Ceviri - cli denemesi - "
                            f"{date.today().isoformat()}.docx")
        self.assertTrue(beklenen.is_file(), f"bulunamadı: {beklenen}")
        self.assertEqual(_kirilma_sayisi(beklenen), 0)
        self.assertNotIn("ПРИМЕР ДОКУМЕНТ", _belge_metni(beklenen))

    def test_cli_varsayilan_arsiv_iki_sayfa(self):
        """--out-dir yoksa ALFRED_KASA/05_Arsiv kullanılır; 1 kırılma, kod 0."""
        spec_yolu = self._spec_yaz()
        kasa = self.tmp / "kasa"
        s = self._cli(str(spec_yolu), env_ek={"ALFRED_KASA": str(kasa)})
        self.assertEqual(s.returncode, 0, s.stderr)
        rapor = json.loads(s.stdout)
        self.assertFalse(rapor["single_page"])
        beklenen = (kasa / "05_Arsiv"
                    / f"Ceviri - testbelgesi - {date.today().isoformat()}.docx")
        self.assertTrue(beklenen.is_file(), f"bulunamadı: {beklenen}")
        self.assertEqual(_kirilma_sayisi(beklenen), 1)

    def test_cli_bozuk_spec_kod_1(self):
        """Okunamayan spec JSON'u çıkış kodu 1 verir."""
        bozuk = self.tmp / "bozuk.json"
        bozuk.write_text("{ bu json değil", encoding="utf-8")
        s = self._cli(str(bozuk), "--out-dir", str(self.tmp / "x"))
        self.assertEqual(s.returncode, 1)
        self.assertIn("cannot read spec", s.stderr)

    def test_cli_bilinmeyen_blok_kod_1(self):
        """Bilinmeyen blok türü derleme hatası olarak kod 1 verir."""
        spec_yolu = self._spec_yaz({"page1": [{"type": "yok"}], "page2": []})
        s = self._cli(str(spec_yolu), "--out-dir", str(self.tmp / "x"))
        self.assertEqual(s.returncode, 1)
        self.assertIn("build failed", s.stderr)

    def test_cli_dogrulama_hatasi_kod_2(self):
        """Sayfa kırılması beklenenden farklıysa doğrulama kod 2 verir."""
        spec_yolu = self._spec_yaz()

        def kirilmasiz_build(spec, output, single_page=False):
            doc = Document()
            doc.add_paragraph("dogrulama testi")
            output.parent.mkdir(parents=True, exist_ok=True)
            doc.save(str(output))
            return {"output": str(output), "single_page": single_page,
                    "page1_blocks": 0, "page2_blocks": 0}

        with mock.patch.object(btd, "build", kirilmasiz_build):
            with redirect_stdout(io.StringIO()):
                kod = btd.main([str(spec_yolu),
                                "--out-dir", str(self.tmp / "dogrula")])
        self.assertEqual(kod, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
