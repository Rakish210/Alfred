"""Dosyadan yükleme testleri (okuma + doğrulama ayrımı)."""

from __future__ import annotations

import pytest

from technicalbookfactory.schema.loader import (
    SemaYuklemeHatasi,
    load_book_bundle,
    load_module,
    load_sources,
)


def test_mevcut_kitap_sablonu_dogrulanir(proje_koku) -> None:
    kitap, moduller = load_book_bundle(proje_koku / "books" / "_template" / "book.yaml")
    assert kitap.id == "TB-XXX-000"
    assert len(moduller) == 1
    assert moduller[0].modul.id == "TB-XXX-000-M00"


def test_mevcut_modul_sablonu_dogrulanir(proje_koku) -> None:
    yuklu = load_module(proje_koku / "books" / "_template" / "modules" / "00-modul-sablonu.md")
    assert yuklu.modul.baslik == "Modül Başlığı"
    assert yuklu.govde.lstrip().startswith("# Modül Başlığı")
    assert "---" not in yuklu.govde.splitlines()[0]


def test_kurgusal_fixture_kitabi_yuklenir(gecerli_fixture) -> None:
    kitap, moduller = load_book_bundle(gecerli_fixture / "kitap.yaml")
    assert kitap.id == "TB-TST-001"
    assert moduller[0].modul.kaynaklar == ["SRC-901"]


def test_bozuk_yaml_hata_verir(tmp_path) -> None:
    dosya = tmp_path / "bozuk.yaml"
    dosya.write_text("id: [kapatilmamis\n", encoding="utf-8")
    with pytest.raises(SemaYuklemeHatasi):
        load_book_bundle(dosya)


def test_frontmatter_yoksa_hata_verir(tmp_path) -> None:
    dosya = tmp_path / "modul.md"
    dosya.write_text("# Başlık\n\nGövde\n", encoding="utf-8")
    with pytest.raises(SemaYuklemeHatasi, match="ön bilgisi"):
        load_module(dosya)


def test_frontmatter_kapatilmamissa_hata_verir(tmp_path) -> None:
    dosya = tmp_path / "modul.md"
    dosya.write_text("---\nid: TB-TST-001-M00\n", encoding="utf-8")
    with pytest.raises(SemaYuklemeHatasi, match="kapatılmamış"):
        load_module(dosya)


def test_kok_esleme_degilse_hata_verir(tmp_path) -> None:
    dosya = tmp_path / "liste.yaml"
    dosya.write_text("- bir\n- iki\n", encoding="utf-8")
    with pytest.raises(SemaYuklemeHatasi):
        load_book_bundle(dosya)


def test_kaynak_klasoru_yuklenir(gecerli_fixture) -> None:
    registry = load_sources(gecerli_fixture / "sources")
    assert len(registry) == 1
    assert "SRC-901" in registry


def test_yinelenen_kaynak_id_hata_verir(tmp_path) -> None:
    icerik = (tmp_path / "a.yaml").write_text(
        "id: SRC-901\ntur: manuel\nbaslik: 'TEST FIXTURE — A'\nyayinci: 'Kurgusal'\n"
        "dil: tr\n",
        encoding="utf-8",
    )
    assert icerik > 0
    (tmp_path / "b.yaml").write_text(
        "id: SRC-901\ntur: manuel\nbaslik: 'TEST FIXTURE — B'\nyayinci: 'Kurgusal'\n"
        "dil: tr\n",
        encoding="utf-8",
    )
    with pytest.raises(SemaYuklemeHatasi, match="yineleniyor"):
        load_sources(tmp_path)


def test_modul_id_kitaba_uygun_olmali(tmp_path) -> None:
    kitap_dizini = tmp_path / "kitap"
    (kitap_dizini / "modules").mkdir(parents=True)
    (kitap_dizini / "book.yaml").write_text(
        """
id: TB-TST-001
baslik: "TEST FIXTURE — Kurgusal Kitap"
surum: R0
tarih: 2026-01-01
hedef_kitle: [muhendis]
font_govde: "Source Serif 4"
font_baslik: "Inter"
kurum: "Kurgusal"
dokuman_no: "TB-TST-001"
moduller: [00-ornek]
revizyonlar:
  - { rev: R0, tarih: 2026-01-01, aciklama: "Kurgusal", degisen_moduller: [] }
""",
        encoding="utf-8",
    )
    (kitap_dizini / "modules" / "00-ornek.md").write_text(
        """---
id: TB-TST-999-M00
baslik: "TEST FIXTURE — Yanlış Kitap"
sure_dk: 30
ogrenme_hedefleri: ["Kurgusal hedef metni"]
---

# Gövde
""",
        encoding="utf-8",
    )
    with pytest.raises(SemaYuklemeHatasi, match="uyumlu değil"):
        load_book_bundle(kitap_dizini / "book.yaml")
