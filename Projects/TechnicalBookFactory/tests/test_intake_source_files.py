"""Intake (kaynak dosyası) testleri — kurgusal dosya içeriği (TEST FIXTURE)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from technicalbookfactory.intake.source_files import (
    KaynakDosyaHatasi,
    kaynak_yolunu_coz,
    sha256_dogrula,
    sha256_hesapla,
    sha256_ile_damgala,
)
from technicalbookfactory.schema.loader import load_source


def test_bilinen_sha256_vektoru(tmp_path) -> None:
    dosya = tmp_path / "abc.txt"
    dosya.write_bytes(b"abc")
    assert sha256_hesapla(dosya) == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )


def test_dosya_ozeti_hesaplanir(gecerli_fixture) -> None:
    kaynak_dosyasi = gecerli_fixture / "sources" / "kurgusal" / "kilavuz.txt"
    beklenen = hashlib.sha256(kaynak_dosyasi.read_bytes()).hexdigest()
    assert sha256_hesapla(kaynak_dosyasi) == beklenen


def test_damgalama_ve_dogrulama(gecerli_fixture) -> None:
    kok = gecerli_fixture / "sources"
    kaynak = load_source(kok / "SRC-901.yaml")
    assert kaynak.sha256 is None

    damgali = sha256_ile_damgala(kaynak, kok)
    assert damgali.sha256 is not None
    assert sha256_dogrula(damgali, kok) is True


def test_bozulmus_dosya_tespit_edilir(gecerli_fixture, tmp_path) -> None:
    kok = tmp_path / "sources"
    (kok / "kurgusal").mkdir(parents=True)
    (kok / "kurgusal" / "kilavuz.txt").write_text("TEST FIXTURE — değişmiş içerik\n", encoding="utf-8")

    kaynak = load_source(gecerli_fixture / "sources" / "SRC-901.yaml")
    damgali = sha256_ile_damgala(kaynak, kok)
    # Dosya damgalamadan sonra değişti.
    (kok / "kurgusal" / "kilavuz.txt").write_text("TEST FIXTURE — kurcalanmış\n", encoding="utf-8")

    assert sha256_dogrula(damgali, kok) is False


def test_kok_disina_cikan_yol_cozulmez(gecerli_fixture, tmp_path) -> None:
    kok = gecerli_fixture / "sources"
    kaynak = load_source(kok / "SRC-901.yaml")
    # Model doğrulaması atlanarak kurcalanmış kayıt benzetilir.
    kurcalanmis = kaynak.model_copy(update={"dosya_yolu": "../kacis.txt"})
    with pytest.raises(KaynakDosyaHatasi, match="dışına"):
        kaynak_yolunu_coz(kurcalanmis, kok)


def test_olmayan_dosya_hata_verir(gecerli_fixture, tmp_path) -> None:
    kaynak = load_source(gecerli_fixture / "sources" / "SRC-901.yaml")
    # Boş bir kök verilir: göreli yol çözülür ama dosya yoktur.
    with pytest.raises(KaynakDosyaHatasi, match="bulunamadı"):
        kaynak_yolunu_coz(kaynak, tmp_path)


def test_dosya_yolu_tanimsizsa_hata_verir(gecerli_fixture) -> None:
    kok = gecerli_fixture / "sources"
    kaynak = load_source(kok / "SRC-901.yaml")
    yolsuz = kaynak.model_copy(update={"dosya_yolu": None})
    with pytest.raises(KaynakDosyaHatasi):
        kaynak_yolunu_coz(yolsuz, kok)


def test_sha256_yoksa_dogrulama_hata_verir(gecerli_fixture) -> None:
    kok = gecerli_fixture / "sources"
    kaynak = load_source(kok / "SRC-901.yaml")
    with pytest.raises(KaynakDosyaHatasi):
        sha256_dogrula(kaynak, kok)
