"""Modül 7 testleri — dokümanların varlığı, bağlantıları ve kaynak alanları.

Dosya yazıldı demek kanıt değildir: her belge gerçekten okunur, formül
tablosunun her veri satırında kaynak alanı olduğu doğrulanır, bağlantıların
hedefi diskte kontrol edilir.
"""

import re
from pathlib import Path

_DOQ = Path(__file__).resolve().parent
_KOK = _DOQ.parents[1]
_DOSYALAR = ("README.md", "formul_kaynak_tablosu.md", "bilinmeyenler.md")

_BAGLANTI = re.compile(r"\[[^\]]+\]\(([^)]+)\)|\[\[([^\]]+)\]\]")


def _oku(ad: str) -> str:
    return (_DOQ / ad).read_text(encoding="utf-8")


def _formul_satirlari():
    metin = _oku("formul_kaynak_tablosu.md")
    bolum = metin.split("## Formül → kaynak tablosu", 1)[1].split("\n## ", 1)[0]
    satirlar = []
    for ham in bolum.splitlines():
        s = ham.strip()
        if not s.startswith("|"):
            continue
        hucreler = [c.strip() for c in s.strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in hucreler):  # ayırıcı satır
            continue
        if hucreler[0] in ("Modül", "modul"):  # başlık satırı
            continue
        satirlar.append(hucreler)
    return satirlar


def _baglantilar(metin: str):
    return [a or b for a, b in _BAGLANTI.findall(metin)]


class TestDosyaVarligi:
    def test_uc_belge_de_var_ve_dolu(self):
        for ad in _DOSYALAR:
            yol = _DOQ / ad
            assert yol.exists(), ad
            assert yol.stat().st_size > 200, ad

    def test_kaynak_dosyalari_var(self):
        for dizin in ("01_psikrometri", "02_karisim", "03_yuk",
                      "04_irtifa_datum", "05_rapor", "06_arayuz"):
            yol = _KOK / "moduller" / dizin / "KAYNAKLAR.md"
            assert yol.exists(), str(yol)


class TestREADME:
    def test_kurulum_test_cli_bolumleri(self):
        metin = _oku("README.md").lower()
        for anahtar in ("kurulum", "test", "cli", "python3 -m pytest", "mvp.py"):
            assert anahtar in metin, anahtar

    def test_cli_komutlari_listeleniyor(self):
        metin = _oku("README.md")
        for anahtar in ("--selftest", "--ornek", "--serve", "--help"):
            assert anahtar in metin, anahtar

    def test_goreceli_baglantilarin_hedefi_var(self):
        metin = _oku("README.md")
        for baglanti in _baglantilar(metin):
            if baglanti.startswith(("http://", "https://", "#")):
                continue
            hedef = (_DOQ / baglanti.split("#", 1)[0]).resolve()
            assert hedef.exists(), f"kırık bağlantı: {baglanti} → {hedef}"


class TestFormulKaynakTablosu:
    def test_en_az_8_formul_satiri(self):
        satirlar = _formul_satirlari()
        assert len(satirlar) >= 8, len(satirlar)

    def test_her_satirda_kaynak_alani_dolu(self):
        satirlar = _formul_satirlari()
        for satir in satirlar:
            assert len(satir) >= 4, satir
            assert satir[3].strip(), f"kaynak alanı boş: {satir}"

    def test_moduller_tam_kapsaniyor(self):
        satirlar = _formul_satirlari()
        moduller = {s[0] for s in satirlar}
        assert {"01", "02", "03", "04", "05", "06"} <= moduller, moduller

    def test_tablo_basliginda_kaynak_var(self):
        metin = _oku("formul_kaynak_tablosu.md")
        satir = next(s for s in metin.splitlines() if s.startswith("| Modül |"))
        assert "Kaynak" in satir


class TestBilinmeyenler:
    def test_dogrulanamadi_listesi_var(self):
        metin = _oku("bilinmeyenler.md")
        assert metin.count("doğrulanamadı") >= 5

    def test_kritik_bilinmeyenler_iceriliyor(self):
        metin = _oku("bilinmeyenler.md")
        for anahtar in ("EGM", "jeopotansiyel", "IAC", "kişi", "band"):
            assert anahtar.lower() in metin.lower(), anahtar

    def test_sayi_uretilmedigi_belge_yazi(self):
        metin = _oku("bilinmeyenler.md")
        assert "sayı üretilmez" in metin
        assert "sentetik girdi" in metin


class TestBaglantilar:
    def test_en_az_iki_baglanti_ve_her_belgede_bir(self):
        toplam = 0
        for ad in _DOSYALAR:
            sayi = len(_baglantilar(_oku(ad)))
            assert sayi >= 1, f"{ad} hiç bağlantı içermiyor"
            toplam += sayi
        assert toplam >= 2, toplam

    def test_wikilink_veya_markdown_baglanti_bicimi(self):
        for ad in _DOSYALAR:
            metin = _oku(ad)
            assert _BAGLANTI.search(metin), ad
