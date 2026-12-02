"""Citation modeli testleri — kurgusal veri (TEST FIXTURE)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from technicalbookfactory.schema.citation import Citation
from technicalbookfactory.schema.source import Source
from technicalbookfactory.schema.registry import SourceRegistry
from tests.yardimcilar import kaynak_verisi

GECERLI_ATIF = {
    "kaynak_id": "SRC-901",
    "sayfa": "12",
    "alinti": "Kurgusal cihaz kurgusal bir ön kontrol gerektirir.",
}


def test_gecerli_atif() -> None:
    atif = Citation.model_validate(GECERLI_ATIF)
    assert atif.kaynak_id == "SRC-901"
    assert atif.sayfa == "12"


def test_sayfa_numarasi_metne_cevrilir() -> None:
    assert Citation.model_validate({**GECERLI_ATIF, "sayfa": 45}).sayfa == "45"


def test_konum_zorunlu() -> None:
    with pytest.raises(ValidationError, match="konum"):
        Citation.model_validate({**GECERLI_ATIF, "sayfa": None, "bolum": None})


def test_bolum_yeterlidir() -> None:
    atif = Citation.model_validate({**GECERLI_ATIF, "sayfa": None, "bolum": "3.2"})
    assert atif.bolum == "3.2"


def test_alinti_cok_kisa() -> None:
    with pytest.raises(ValidationError):
        Citation.model_validate({**GECERLI_ATIF, "alinti": "kısa"})


def test_gecersiz_kaynak_id() -> None:
    with pytest.raises(ValidationError):
        Citation.model_validate({**GECERLI_ATIF, "kaynak_id": "SRC-1"})


def test_registry_baglami_ile_bilinmeyen_kaynak_reddedilir() -> None:
    registry = SourceRegistry([Source.model_validate(kaynak_verisi())])
    with pytest.raises(ValidationError, match="bulunamadı"):
        Citation.model_validate(
            {**GECERLI_ATIF, "kaynak_id": "SRC-999"},
            context=registry.baglam(),
        )


def test_registry_baglami_ile_bilinen_kaynak_gecerli() -> None:
    registry = SourceRegistry([Source.model_validate(kaynak_verisi())])
    atif = Citation.model_validate(GECERLI_ATIF, context=registry.baglam())
    assert atif.kaynak_id in registry


def test_registry_verilmeden_yalnizca_bicim_kontrolu() -> None:
    # Registry yokken atıf biçimi doğrulanır; ID çözümlemesi yapılmaz.
    assert Citation.model_validate(GECERLI_ATIF).kaynak_id == "SRC-901"
