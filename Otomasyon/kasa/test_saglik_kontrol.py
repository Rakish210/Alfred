"""saglik_kontrol için geçici kasa üzerinde çalışan birim testleri.

Testler ağ kullanmaz; her test kendi geçici klasörünü kurar ve tearDown'da
temizler. CLI testleri betiği alt süreç olarak çalıştırıp çıkış kodunu ve
çıktı biçimini doğrular.
"""

from __future__ import annotations

import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import yaml

import saglik_kontrol as sk

BETIK = Path(__file__).with_name("saglik_kontrol.py")


class KasaTestTemeli(unittest.TestCase):
    """Her test için boş bir geçici kasa kurar."""

    def setUp(self) -> None:
        self._gecici = tempfile.TemporaryDirectory()
        self.kok = Path(self._gecici.name)

    def tearDown(self) -> None:
        self._gecici.cleanup()

    def not_yaz(self, goreli: str, govde: str = "", **alanlar: Any) -> Path:
        """Geçerli varsayılan frontmatter ile bir not yazar."""
        veri: dict[str, Any] = {
            "baslik": Path(goreli).stem,
            "olusturma": "2026-12-02",
            "tur": "kisisel",
            "durum": "aktif",
            "etiketler": [],
        }
        veri.update(alanlar)
        yol = self.kok / goreli
        yol.parent.mkdir(parents=True, exist_ok=True)
        yaml_metni = yaml.safe_dump(veri, allow_unicode=True, sort_keys=False)
        yol.write_text(f"---\n{yaml_metni}---\n\n{govde}", encoding="utf-8")
        return yol

    def ham_yaz(self, goreli: str, metin: str) -> Path:
        """Frontmatter denetimi yapılmadan ham metin yazar."""
        yol = self.kok / goreli
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(metin, encoding="utf-8")
        return yol

    def tara(self) -> sk.DenetimSonucu:
        """Geçici kasayı tarar."""
        return sk.denetle(self.kok)

    def turler(self, sonuc: sk.DenetimSonucu) -> list[str]:
        """Bulguların tür adlarını sırayla döndürür."""
        return [sorun.tur for sorun in sonuc.sorunlar]

    def temiz_kasa(self) -> None:
        """Birbirine bağlı üç temiz nottan oluşan kasa kurar."""
        self.not_yaz("02_Notlar/A.md", "[[B]]")
        self.not_yaz("02_Notlar/B.md", "[[A]]")
        self.not_yaz(
            "01_Gunluk/2026-12-02.md",
            "[[A]]",
            baslik="2026-12-02",
            tur="gunluk",
        )


class FrontmatterTestleri(KasaTestTemeli):
    """Frontmatter ve zorunlu alan denetimleri."""

    def test_temiz_kasa_sorunsuz(self) -> None:
        self.temiz_kasa()
        sonuc = self.tara()
        self.assertEqual(3, sonuc.not_sayisi)
        self.assertEqual([], sonuc.sorunlar)
        self.assertEqual([], sonuc.baglantisiz)

    def test_frontmattersiz_not(self) -> None:
        self.ham_yaz("02_Notlar/X.md", "# X\n")
        sonuc = self.tara()
        self.assertEqual(["frontmatter_yok"], self.turler(sonuc))

    def test_gecersiz_tur(self) -> None:
        self.not_yaz("02_Notlar/X.md", tur="yanlis")
        sonuc = self.tara()
        sorunlar = [s for s in sonuc.sorunlar if s.tur == "gecersiz_deger"]
        self.assertEqual(1, len(sorunlar))
        self.assertIn("tur", sorunlar[0].mesaj)

    def test_bozuk_olusturma(self) -> None:
        self.not_yaz("02_Notlar/X.md", olusturma="2026/12/02")
        sonuc = self.tara()
        sorunlar = [s for s in sonuc.sorunlar if s.tur == "gecersiz_deger"]
        self.assertEqual(1, len(sorunlar))
        self.assertIn("olusturma", sorunlar[0].mesaj)

    def test_bozuk_yaml(self) -> None:
        self.ham_yaz("02_Notlar/X.md", "---\nbaslik: [bozuk\n---\n")
        sonuc = self.tara()
        self.assertIn("frontmatter_bozuk", self.turler(sonuc))


class BaglantiTestleri(KasaTestTemeli):
    """Bağlantı çözümü ve bağlantısızlık denetimleri."""

    def test_kirik_baglanti_satiri(self) -> None:
        yol = self.not_yaz("02_Notlar/A.md", "Satır\n[[Yok]]\n")
        beklenen = yol.read_text(encoding="utf-8").splitlines().index("[[Yok]]") + 1
        sonuc = self.tara()
        sorunlar = [s for s in sonuc.sorunlar if s.tur == "kirik_baglanti"]
        self.assertEqual(1, len(sorunlar))
        self.assertEqual(beklenen, sorunlar[0].satir)

    def test_baglantisiz_notlar(self) -> None:
        self.not_yaz("02_Notlar/A.md", "[[B]]")
        self.not_yaz("02_Notlar/B.md", "")
        self.not_yaz("02_Notlar/C.md", "")
        self.not_yaz("02_Notlar/D.md", "[[D]]")
        sonuc = self.tara()
        self.assertEqual(
            ["02_Notlar/C.md", "02_Notlar/D.md"], sonuc.baglantisiz
        )
        self.assertEqual([], sonuc.sorunlar)

    def test_baglanti_bicimleri(self) -> None:
        self.not_yaz("02_Notlar/Hedef Not.md", "")
        self.not_yaz("02_Notlar/Cagri.md", "", baslik="Çağrı Notu")
        self.not_yaz(
            "02_Notlar/Kaynak.md",
            "\n".join(
                [
                    "[[Hedef Not|kısa]]",
                    "[[Hedef Not#Bölüm]]",
                    "[[hedef not.md]]",
                    "[[Çağrı Notu]]",
                    "[[#Bölüm]]",
                ]
            ),
        )
        sonuc = self.tara()
        self.assertEqual([], sonuc.sorunlar)
        self.assertEqual([], sonuc.baglantisiz)

    def test_kod_icindeki_baglantilar_sayilmaz(self) -> None:
        self.not_yaz(
            "02_Notlar/A.md",
            "`[[Yok]]`\n\n```\n[[Yok2]]\n```\n\n[[B]]",
        )
        self.not_yaz("02_Notlar/B.md", "[[A]]")
        sonuc = self.tara()
        self.assertEqual([], sonuc.sorunlar)
        self.assertEqual([], sonuc.baglantisiz)

    def test_tabloda_kacisli_baglanti(self) -> None:
        self.not_yaz("02_Notlar/Hedef.md", "")
        self.not_yaz("02_Notlar/Kaynak.md", "| [[Hedef\\|takma]] |")
        sonuc = self.tara()
        self.assertEqual([], sonuc.sorunlar)
        self.assertEqual([], sonuc.baglantisiz)


class KapsamTestleri(KasaTestTemeli):
    """90_Sistem kapsam daraltması ve bağlantısızlık kapsamı."""

    def test_sablonlar_tamamen_atlanir(self) -> None:
        self.not_yaz("02_Notlar/A.md", "")
        self.ham_yaz(
            "90_Sistem/Sablonlar/Gunluk.md",
            "---\nbaslik: {{date:YYYY-MM-DD}}\n"
            "olusturma: {{date:YYYY-MM-DD}}\n---\n",
        )
        self.ham_yaz(
            "90_Sistem/Sablonlar/Alt/Not.md",
            "---\nbaslik: {{date:YYYY-MM-DD}}\n---\n",
        )
        sonuc = self.tara()
        self.assertEqual(1, sonuc.not_sayisi)
        self.assertEqual([], sonuc.sorunlar)

    def test_sistem_kokunde_yalniz_frontmatter(self) -> None:
        self.ham_yaz(
            "90_Sistem/Eksik.md",
            "---\nbaslik: Eksik\n---\n\n[[Yok]]\n",
        )
        sonuc = self.tara()
        self.assertIn("zorunlu_alan", self.turler(sonuc))
        self.assertNotIn("kirik_baglanti", self.turler(sonuc))
        self.assertEqual([], sonuc.baglantisiz)

    def test_sistem_baglantisi_baglantisizligi_etkilemez(self) -> None:
        self.not_yaz("02_Notlar/A.md", "")
        self.not_yaz("90_Sistem/Kural.md", "[[A]]")
        sonuc = self.tara()
        self.assertEqual(["02_Notlar/A.md"], sonuc.baglantisiz)

    def test_dort_klasorde_baglantisiz_raporlanir(self) -> None:
        self.not_yaz("00_Gelen/Yeni.md", "")
        self.not_yaz("01_Gunluk/2026-12-02.md", "", tur="gunluk")
        self.not_yaz("02_Notlar/Baglantisiz.md", "")
        self.not_yaz("05_Arsiv/Eski.md", "")
        sonuc = self.tara()
        self.assertEqual(
            [
                "00_Gelen/Yeni.md",
                "01_Gunluk/2026-12-02.md",
                "02_Notlar/Baglantisiz.md",
                "05_Arsiv/Eski.md",
            ],
            sonuc.baglantisiz,
        )
        self.assertEqual([], sonuc.sorunlar)


class AdVeGunlukTestleri(KasaTestTemeli):
    """Yinelenen ad, günlük kuralları ve konum denetimleri."""

    def test_yinelenen_dosya_adi(self) -> None:
        self.not_yaz("02_Notlar/A.md", "[[B]]")
        self.not_yaz("00_Gelen/A.md", "")
        self.not_yaz("02_Notlar/B.md", "[[A]]")
        sonuc = self.tara()
        yinelenen = [s for s in sonuc.sorunlar if s.tur == "yinelenen_ad"]
        self.assertEqual(2, len(yinelenen))
        self.assertIn("A.md", yinelenen[0].mesaj)

    def test_gunluk_baslik_uyusmazligi(self) -> None:
        self.not_yaz(
            "01_Gunluk/2026-12-02.md",
            baslik="2026-12-03",
            tur="gunluk",
        )
        sonuc = self.tara()
        self.assertEqual(["gunluk_uyusmazligi"], self.turler(sonuc))
        self.assertIn("2026-12-02", sonuc.sorunlar[0].mesaj)

    def test_gunluk_dosya_adi_uyusmazligi(self) -> None:
        self.not_yaz("01_Gunluk/notlar.md", baslik="notlar", tur="gunluk")
        sonuc = self.tara()
        self.assertEqual(["gunluk_uyusmazligi"], self.turler(sonuc))
        self.assertIn("YYYY-MM-DD", sonuc.sorunlar[0].mesaj)

    def test_izin_verilmeyen_konum(self) -> None:
        self.not_yaz("02_Notlar/A.md", "[[koke]]")
        self.not_yaz("koke.md", "[[A]]")
        sonuc = self.tara()
        self.assertEqual(["beklenmeyen_konum"], self.turler(sonuc))

    def test_atlanan_klasorler_ve_gizli_dosyalar(self) -> None:
        self.not_yaz("02_Notlar/A.md", "")
        self.not_yaz(".obsidian/gizli.md", "")
        self.not_yaz("_yedek/eski.md", "")
        self.ham_yaz("02_Notlar/.gizli.md", "---\n---\n")
        sonuc = self.tara()
        self.assertEqual(1, sonuc.not_sayisi)


class CliTestleri(KasaTestTemeli):
    """Komut satırı çıkış kodları, JSON ve yol önceliği."""

    def calistir(
        self, *argumanlar: str, ortam: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        """Betiği alt süreç olarak çalıştırır."""
        ortam_son = os.environ.copy()
        ortam_son["PYTHONIOENCODING"] = "utf-8"
        if ortam:
            ortam_son.update(ortam)
        return subprocess.run(
            [sys.executable, str(BETIK), *argumanlar],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=ortam_son,
            cwd=str(BETIK.parent),
            check=False,
        )

    def test_json_cikis_kodu_0(self) -> None:
        self.temiz_kasa()
        sonuc = self.calistir("--kasa", str(self.kok), "--json")
        self.assertEqual(0, sonuc.returncode, sonuc.stderr)
        veri = json.loads(sonuc.stdout)
        self.assertEqual(3, veri["not_sayisi"])
        self.assertEqual(0, veri["sorun_sayisi"])
        self.assertRegex(veri["ozet"], r"^\d+ not tarandı, \d+ sorun$")

    def test_sorunlu_cikis_kodu_1_ve_ozet(self) -> None:
        self.ham_yaz("02_Notlar/X.md", "# X\n")
        sonuc = self.calistir("--kasa", str(self.kok))
        self.assertEqual(1, sonuc.returncode, sonuc.stderr)
        son_satir = sonuc.stdout.strip().splitlines()[-1]
        self.assertRegex(son_satir, r"^\d+ not tarandı, \d+ sorun$")
        self.assertIn("frontmatter_yok", sonuc.stdout)

    def test_olmayan_kasa_cikis_kodu_2(self) -> None:
        sonuc = self.calistir("--kasa", str(self.kok / "yok"))
        self.assertEqual(2, sonuc.returncode)
        self.assertIn("Hata", sonuc.stderr)

    def test_cli_env_degiskeninden_once_gelir(self) -> None:
        self.temiz_kasa()
        sonuc = self.calistir(
            "--kasa",
            str(self.kok),
            "--json",
            ortam={"ALFRED_KASA": str(self.kok / "yok")},
        )
        self.assertEqual(0, sonuc.returncode, sonuc.stderr)
        self.assertEqual(3, json.loads(sonuc.stdout)["not_sayisi"])

    def test_env_degiskeni_kasa_yolunu_ezer(self) -> None:
        with mock.patch.dict(
            os.environ, {"ALFRED_KASA": str(self.kok)}, clear=True
        ):
            self.assertEqual(self.kok, sk.kasa_yolu(None))

    def test_platform_varsayilani(self) -> None:
        beklenen = (
            sk.VARSAYILAN_KASA_WINDOWS
            if platform.system() == "Windows"
            else sk.VARSAYILAN_KASA_LINUX
        )
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(beklenen, sk.kasa_yolu(None))


class RaporTestleri(KasaTestTemeli):
    """Rapor ve JSON biçimi."""

    def test_ozet_son_satirda(self) -> None:
        self.temiz_kasa()
        metin = sk.rapor_metni(self.tara())
        self.assertRegex(metin.splitlines()[-1], r"^\d+ not tarandı, \d+ sorun$")

    def test_json_alanlari(self) -> None:
        self.ham_yaz("02_Notlar/X.md", "# X\n")
        veri = json.loads(sk.json_metni(self.tara()))
        self.assertEqual(1, veri["sorun_sayisi"])
        self.assertEqual(
            {"tur", "dosya", "satir", "mesaj"}, set(veri["sorunlar"][0])
        )
        self.assertIn("02_Notlar/X.md", veri["baglantisiz"])
        self.assertIsInstance(veri["ozet"], str)


if __name__ == "__main__":
    unittest.main()
