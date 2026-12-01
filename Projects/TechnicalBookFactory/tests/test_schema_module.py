"""Module modeli testleri — tüm veriler kurgusaldır (TEST FIXTURE)."""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from technicalbookfactory.schema.enums import ModulOnayDurumu
from technicalbookfactory.schema.module import Module
from tests.yardimcilar import modul_verisi


def test_gecerli_modul() -> None:
    modul = Module.model_validate(modul_verisi())
    assert modul.id == "TB-TST-001-M00"
    assert modul.onay.durum == ModulOnayDurumu.TASLAK


def test_gecersiz_id() -> None:
    with pytest.raises(ValidationError):
        Module.model_validate(modul_verisi(id="TB-TST-001"))


def test_eksik_zorunlu_alan() -> None:
    veri = modul_verisi()
    del veri["baslik"]
    with pytest.raises(ValidationError):
        Module.model_validate(veri)


def test_ogrenme_hedefi_zorunlu() -> None:
    with pytest.raises(ValidationError):
        Module.model_validate(modul_verisi(ogrenme_hedefleri=[]))


def test_sure_araligi() -> None:
    with pytest.raises(ValidationError):
        Module.model_validate(modul_verisi(sure_dk=2))
    with pytest.raises(ValidationError):
        Module.model_validate(modul_verisi(sure_dk=500))


def test_taslak_degilse_kaynak_zorunlu() -> None:
    veri = modul_verisi(
        kaynaklar=[],
        onay={"durum": "incelemede", "dogrulayan": "", "tarih": ""},
    )
    with pytest.raises(ValidationError):
        Module.model_validate(veri)


def test_taslak_kaynaksiz_olabilir() -> None:
    modul = Module.model_validate(modul_verisi(kaynaklar=[]))
    assert modul.kaynaklar == []


def test_teknik_onay_dogrulayan_ister() -> None:
    veri = modul_verisi(onay={"durum": "teknik_onayli", "dogrulayan": "", "tarih": ""})
    with pytest.raises(ValidationError):
        Module.model_validate(veri)


def test_teknik_onay_gecerli() -> None:
    veri = modul_verisi(
        onay={
            "durum": "teknik_onayli",
            "dogrulayan": "Kurgusal Mühendis",
            "tarih": date(2026, 2, 1),
        }
    )
    assert Module.model_validate(veri).onay.dogrulayan == "Kurgusal Mühendis"


def test_hatali_tarih() -> None:
    veri = modul_verisi(onay={"durum": "incelemede", "dogrulayan": "", "tarih": "2026-13-45"})
    with pytest.raises(ValidationError):
        Module.model_validate(veri)


def test_yinelenen_kaynak() -> None:
    with pytest.raises(ValidationError):
        Module.model_validate(modul_verisi(kaynaklar=["SRC-901", "SRC-901"]))


def test_extra_alan_reddedilir() -> None:
    with pytest.raises(ValidationError):
        Module.model_validate(modul_verisi(bilinmeyen="x"))
