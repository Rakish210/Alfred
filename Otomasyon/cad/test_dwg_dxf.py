#!/usr/bin/env python3
"""dwg_dxf modulu icin birim testleri (AutoCAD kurulu olmadan calisir)."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Iterator
from unittest import mock

import dwg_dxf as mod

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Gercek accoreconsole yerine gecen sahte calistirici. Betikteki DXFOUT
# hedefini bulur ve istenen surumde kucuk ama gecerli bir DXF yazar.
SAHTE_CEVIRICI = r'''
import re, sys
from pathlib import Path
args = sys.argv[1:]
betik = Path(args[args.index("/s") + 1])
satirlar = betik.read_text(encoding="ascii").splitlines()
hedef = satirlar[satirlar.index("_.DXFOUT") + 1].strip('"')
surum = satirlar[satirlar.index("V") + 1]
harita = {"2018": "AC1032", "2010": "AC1024", "2000": "AC1015"}
kod = harita.get(surum, "AC1032")
Path(hedef).write_text(
    "0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\n" + kod +
    "\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n0\nENDSEC\n0\nEOF\n",
    encoding="ascii",
)
'''

SAHTE_SESSIZ = "import sys\nsys.exit(0)\n"

SAHTE_YANLIS_SURUM = r'''
import sys
from pathlib import Path
args = sys.argv[1:]
betik = Path(args[args.index("/s") + 1])
satirlar = betik.read_text(encoding="ascii").splitlines()
hedef = satirlar[satirlar.index("_.DXFOUT") + 1].strip('"')
Path(hedef).write_text(
    "0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1024\n0\nENDSEC\n0\nSECTION\n"
    "2\nENTITIES\n0\nENDSEC\n0\nEOF\n", encoding="ascii")
'''


@contextlib.contextmanager
def gecici_kok() -> Iterator[Path]:
    """Test icin gecici klasor."""
    with tempfile.TemporaryDirectory() as ad:
        yield Path(ad)


def dwg_olustur(kok: Path, ad: str = "ornek.dwg", icerik: bytes = b"AC1024 sahte") -> Path:
    """Uzerinde calisilacak sahte DWG dosyasi uretir."""
    yol = kok / ad
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_bytes(icerik)
    return yol


class SurumTestleri(unittest.TestCase):
    """Surum kodu eslemesi."""

    def test_surum_kodlari(self) -> None:
        self.assertEqual(mod.surum_kodu("R2018"), "AC1032")
        self.assertEqual(mod.surum_kodu("2018"), "AC1032")
        self.assertEqual(mod.surum_kodu("r2010"), "AC1024")
        self.assertEqual(mod.surum_kodu("R12"), "AC1009")

    def test_gecersiz_surum(self) -> None:
        with self.assertRaises(mod.DonusumHatasi):
            mod.surum_kodu("2019")


class AccoreconsoleBulmaTestleri(unittest.TestCase):
    """Yol bulma sirasi."""

    def test_acik_yol_yoksa_hata(self) -> None:
        with self.assertRaises(mod.DonusumHatasi):
            mod.accoreconsole_bul(r"C:\yok\accoreconsole.exe")

    def test_ortam_degiskeni_gecersizse_hata(self) -> None:
        with mock.patch.dict(os.environ, {mod.ACCORECONSOLE_ENV: r"C:\yok\acc.exe"}):
            with self.assertRaises(mod.DonusumHatasi):
                mod.accoreconsole_bul()

    def test_ortam_degiskeni_gecerliyse_doner(self) -> None:
        with gecici_kok() as kok:
            sahte = kok / "accoreconsole.exe"
            sahte.write_text("x", encoding="utf-8")
            with mock.patch.dict(os.environ, {mod.ACCORECONSOLE_ENV: str(sahte)}):
                self.assertEqual(mod.accoreconsole_bul(), sahte)


class BetikTestleri(unittest.TestCase):
    """Uretilen komut betigi."""

    def test_betik_sirasi(self) -> None:
        metin = mod.betik_metni(Path(r"C:\cikti\a.dxf"), "R2018", 16)
        satirlar = metin.splitlines()
        self.assertEqual(satirlar[0:3], ["_.FILEDIA", "0", "_.DXFOUT"])
        self.assertEqual(satirlar[3], "C:/cikti/a.dxf")
        self.assertEqual(satirlar[4:7], ["V", "2018", "16"])
        self.assertEqual(satirlar[7:9], ["_.QUIT", "Y"])

    def test_bosluklu_yol_koselenir(self) -> None:
        metin = mod.betik_metni(Path(r"C:\iki kelime\a.dxf"), "2010", 16)
        self.assertIn('"C:/iki kelime/a.dxf"', metin)


class CevirmeTestleri(unittest.TestCase):
    """cevir() uctan uca, sahte calistirici ile."""

    def _kur(self, kok: Path, betik: str = SAHTE_CEVIRICI) -> list[str]:
        sahte = kok / "sahte_accore.py"
        sahte.write_text(betik, encoding="utf-8")
        return [sys.executable, str(sahte)]

    def test_basarili_donusum(self) -> None:
        with gecici_kok() as kok:
            dwg = dwg_olustur(kok)
            hedef = kok / "cikti" / "ornek.dxf"
            once = hashlib.sha256(dwg.read_bytes()).hexdigest()
            sonuc = mod.cevir(
                dwg, hedef, calistirici=self._kur(kok), denetle=False
            )
            self.assertTrue(sonuc["basarili"])
            self.assertEqual(sonuc["acadver"], "AC1032")
            self.assertEqual(sonuc["insunits"], 4)
            self.assertGreater(sonuc["bayt"], 0)
            self.assertTrue(hedef.is_file())
            self.assertEqual(hashlib.sha256(dwg.read_bytes()).hexdigest(), once)

    def test_var_olan_cikti_uzerine_yazilmaz(self) -> None:
        with gecici_kok() as kok:
            dwg = dwg_olustur(kok)
            hedef = kok / "ornek.dxf"
            hedef.write_text("eski", encoding="utf-8")
            with self.assertRaises(mod.DonusumHatasi):
                mod.cevir(dwg, hedef, calistirici=self._kur(kok), denetle=False)

    def test_uzerine_yazma_secenegi(self) -> None:
        with gecici_kok() as kok:
            dwg = dwg_olustur(kok)
            hedef = kok / "ornek.dxf"
            hedef.write_text("eski", encoding="utf-8")
            sonuc = mod.cevir(
                dwg, hedef, calistirici=self._kur(kok), denetle=False,
                uzerine_yaz=True,
            )
            self.assertTrue(sonuc["basarili"])
            self.assertIn("$ACADVER", hedef.read_text(encoding="utf-8"))

    def test_cikti_olusmazsa_hata(self) -> None:
        with gecici_kok() as kok:
            dwg = dwg_olustur(kok)
            with self.assertRaises(mod.DonusumHatasi):
                mod.cevir(
                    dwg, kok / "yok.dxf", calistirici=self._kur(kok, SAHTE_SESSIZ),
                    denetle=False,
                )

    def test_yanlis_surum_yazilirsa_hata(self) -> None:
        with gecici_kok() as kok:
            dwg = dwg_olustur(kok)
            with self.assertRaises(mod.DonusumHatasi):
                mod.cevir(
                    dwg, kok / "a.dxf",
                    calistirici=self._kur(kok, SAHTE_YANLIS_SURUM), denetle=False,
                )

    def test_turkce_karakterli_yol(self) -> None:
        """Turkce karakterli dosya ve klasor adlari betigi bozmamali."""
        with gecici_kok() as kok:
            dwg = dwg_olustur(kok, "DOĞALGAZ TESİSATI  A-F -26.01.2023.dwg")
            hedef = kok / "çıktı klasörü" / "DOĞALGAZ TESİSATI.dxf"
            sonuc = mod.cevir(
                dwg, hedef, calistirici=self._kur(kok), denetle=False
            )
            self.assertTrue(sonuc["basarili"])
            self.assertTrue(hedef.is_file())
            self.assertIn("$ACADVER", hedef.read_text(encoding="utf-8"))

    def test_dwg_olmayan_girdi_reddedilir(self) -> None:
        with gecici_kok() as kok:
            dosya = kok / "a.txt"
            dosya.write_text("x", encoding="utf-8")
            with self.assertRaises(mod.DonusumHatasi):
                mod.cevir(dosya, kok / "a.dxf", calistirici=[sys.executable])

    def test_hassasiyet_siniri(self) -> None:
        with gecici_kok() as kok:
            dwg = dwg_olustur(kok)
            with self.assertRaises(mod.DonusumHatasi):
                mod.cevir(dwg, kok / "a.dxf", hassasiyet=20, calistirici=[sys.executable])


class GirdiToplamaTestleri(unittest.TestCase):
    """Dosya/klasor girdisi."""

    def test_klasorden_dwg_toplar(self) -> None:
        with gecici_kok() as kok:
            dwg_olustur(kok, "a.dwg")
            dwg_olustur(kok, "b.dwg")
            dwg_olustur(kok, "alt/c.dwg")
            (kok / "not.txt").write_text("x", encoding="utf-8")
            yalniz = mod._girdileri_topla([str(kok)])
            altli = mod._girdileri_topla([str(kok)], alt_klasor=True)
            self.assertEqual([p.name for p in yalniz], ["a.dwg", "b.dwg"])
            self.assertEqual([p.name for p in altli], ["a.dwg", "b.dwg", "c.dwg"])

    def test_bos_klasor_hata(self) -> None:
        with gecici_kok() as kok:
            with self.assertRaises(mod.DonusumHatasi):
                mod._girdileri_topla([str(kok)])

    def test_olmayan_girdi_hata(self) -> None:
        with self.assertRaises(mod.DonusumHatasi):
            mod._girdileri_topla([r"C:\yok\boyle-bir-yol"])


class KomutSatiriTestleri(unittest.TestCase):
    """main(): cikti klasoru, json ve cikis kodu."""

    def _cevir_sarmal(self, kok: Path):
        sahte = kok / "sahte_accore.py"
        sahte.write_text(SAHTE_CEVIRICI, encoding="utf-8")
        gercek = mod.cevir

        def sarmal(dwg, hedef, **kw):
            kw["calistirici"] = [sys.executable, str(sahte)]
            kw.setdefault("denetle", False)
            return gercek(dwg, hedef, **kw)

        return sarmal

    def test_json_ciktisi_ve_cikis_kodu(self) -> None:
        with gecici_kok() as kok:
            dwg_olustur(kok, "a.dwg")
            cikti = kok / "out"
            tampon = io.StringIO()
            with mock.patch.object(mod, "cevir", self._cevir_sarmal(kok)), \
                    mock.patch.object(mod, "accoreconsole_bul", return_value=kok / "x"), \
                    contextlib.redirect_stdout(tampon):
                kod = mod.main([str(kok), "-o", str(cikti), "--json"])
            veri = json.loads(tampon.getvalue())
            self.assertEqual(kod, 0)
            self.assertEqual(len(veri), 1)
            self.assertTrue(veri[0]["basarili"])
            self.assertTrue((cikti / "a.dxf").is_file())

    def test_hatali_dosyada_cikis_kodu_1(self) -> None:
        with gecici_kok() as kok:
            dwg_olustur(kok, "a.dwg")
            (kok / "a.dxf").write_text("var", encoding="utf-8")
            with mock.patch.object(mod, "cevir", self._cevir_sarmal(kok)), \
                    mock.patch.object(mod, "accoreconsole_bul", return_value=kok / "x"), \
                    contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                kod = mod.main([str(kok)])
            self.assertEqual(kod, 1)

    def test_accoreconsole_yoksa_cikis_kodu_2(self) -> None:
        with gecici_kok() as kok:
            dwg_olustur(kok, "a.dwg")
            with mock.patch.object(
                mod, "accoreconsole_bul", side_effect=mod.DonusumHatasi("yok")
            ), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(mod.main([str(kok)]), 2)


if __name__ == "__main__":
    unittest.main()
