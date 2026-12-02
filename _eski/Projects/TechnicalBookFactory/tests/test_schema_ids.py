"""Kimlik (ID) biçimlerinin merkezî doğrulaması — TEST FIXTURE değerleri."""

from __future__ import annotations

import pytest
from pydantic import TypeAdapter, ValidationError

from technicalbookfactory.schema import ids

ADAPTORLER = {
    "BookId": TypeAdapter(ids.BookId),
    "ModuleId": TypeAdapter(ids.ModuleId),
    "SourceId": TypeAdapter(ids.SourceId),
    "ClaimId": TypeAdapter(ids.ClaimId),
    "FigureId": TypeAdapter(ids.FigureId),
    "AdayId": TypeAdapter(ids.AdayId),
    "RevizyonKodu": TypeAdapter(ids.RevizyonKodu),
}

GECERLI = [
    ("BookId", "TB-TST-001"),
    ("BookId", "TB-MEK-001"),
    ("ModuleId", "TB-TST-001-M00"),
    ("SourceId", "SRC-901"),
    ("SourceId", "SRC-1000"),
    ("ClaimId", "CLM-M00-001"),
    ("FigureId", "FIG-M00-001"),
    ("AdayId", "ADY-0001"),
    ("RevizyonKodu", "R0"),
    ("RevizyonKodu", "R12"),
]

GECERSIZ = [
    ("BookId", "TB-x-001"),
    ("BookId", "TB-TOOLONG-001"),
    ("BookId", "TB-MEK-1"),
    ("BookId", "XX-MEK-001"),
    ("ModuleId", "TB-MEK-001"),
    ("ModuleId", "TB-MEK-001-M1"),
    ("SourceId", "SRC-1"),
    ("SourceId", "SRC-12345"),
    ("SourceId", "SRC-ABC"),
    ("ClaimId", "CLM-01-001"),
    ("ClaimId", "CLM-M1-001"),
    ("FigureId", "FIG-M00-1"),
    ("AdayId", "ADY-1"),
    ("RevizyonKodu", "V1"),
]


@pytest.mark.parametrize(("ad", "deger"), GECERLI)
def test_gecerli_kimlikler(ad: str, deger: str) -> None:
    assert ADAPTORLER[ad].validate_python(deger) == deger


@pytest.mark.parametrize(("ad", "deger"), GECERSIZ)
def test_gecersiz_kimlikler(ad: str, deger: str) -> None:
    with pytest.raises(ValidationError):
        ADAPTORLER[ad].validate_python(deger)


def test_sha256_buyuk_harf_kucuge_cevrilir() -> None:
    ozet = "A" * 64
    dogrulanmis = TypeAdapter(ids.Sha256).validate_python(ozet)
    assert dogrulanmis == "a" * 64


def test_sha256_yanlis_uzunluk() -> None:
    with pytest.raises(ValidationError):
        TypeAdapter(ids.Sha256).validate_python("abc")


def test_sha256_yardimcisi() -> None:
    assert ids.sha256_gecerli_mi("a" * 64)
    assert not ids.sha256_gecerli_mi("a" * 63)
