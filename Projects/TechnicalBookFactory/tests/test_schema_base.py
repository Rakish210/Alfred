"""Ortak taban davranışları: hash normalizasyonu, yol güvenliği, boş metin."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from technicalbookfactory.schema.base import (
    guvenli_goreli_yol,
    metin_hash,
    normalize_metin,
)
from technicalbookfactory.schema.book import Onay


def test_normalize_metin_bosluk_sadelestirir() -> None:
    assert normalize_metin("  kurgusal \n\t metin  ") == "kurgusal metin"


def test_hash_bosluktan_bagimsiz() -> None:
    assert metin_hash("kurgusal  metin") == metin_hash("kurgusal metin")


def test_hash_buyuk_kucuk_harfe_duyarli() -> None:
    # Türkçe I/ı katlaması bağlama duyarlı olduğu için bilinçli olarak katlanmaz.
    assert metin_hash("Pompa") != metin_hash("pompa")


@pytest.mark.parametrize(
    "yol",
    [
        "../../etc/passwd",
        "../gizli.txt",
        "/etc/passwd",
        "C:\\Windows\\win.ini",
        "C:/Windows/win.ini",
        "\\\\sunucu\\paylasim\\x.txt",
        "klasor/../../kacis.txt",
        "veri.txt:gizli_akis",
        "",
    ],
)
def test_guvensiz_yollar_reddedilir(yol: str) -> None:
    with pytest.raises(ValueError):
        guvenli_goreli_yol(yol)


def test_guvenli_yol_posix_bicimine_cevrilir() -> None:
    assert guvenli_goreli_yol("kurgusal\\kilavuz.txt") == "kurgusal/kilavuz.txt"


def test_bos_metin_none_olur() -> None:
    onay = Onay(kisi="", tarih="")
    assert onay.kisi is None
    assert onay.tarih is None
    assert not onay.verildi_mi()


def test_onay_kisi_ve_tarih_birlikte() -> None:
    with pytest.raises(ValidationError):
        Onay(kisi="Kurgusal Kişi", tarih="")


def test_extra_alan_reddedilir() -> None:
    with pytest.raises(ValidationError):
        Onay(kisi="", tarih="", bilinmeyen_alan="x")
