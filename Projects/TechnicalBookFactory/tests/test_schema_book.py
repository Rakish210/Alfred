"""Book modeli testleri — tüm veriler kurgusaldır (TEST FIXTURE)."""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from technicalbookfactory.schema.book import Book
from technicalbookfactory.schema.enums import Gizlilik
from tests.yardimcilar import kitap_verisi

TAM_ONAYLAR = {
    "ana_hat": {"kisi": "Kurgusal Onaylayıcı", "tarih": date(2026, 1, 2)},
    "teknik": {"kisi": "Kurgusal Mühendis", "tarih": date(2026, 1, 3)},
    "yayin": {"kisi": "Kurgusal Yayıncı", "tarih": date(2026, 1, 4)},
}


def test_gecerli_kitap() -> None:
    kitap = Book.model_validate(kitap_verisi())
    assert kitap.id == "TB-TST-001"
    assert kitap.surum == "R0"
    assert not kitap.yayina_hazir_mi()


def test_gizlilik_yazimi_normallestirilir() -> None:
    assert Book.model_validate(kitap_verisi(gizlilik="Dahili")).gizlilik == Gizlilik.DAHILI
    assert Book.model_validate(kitap_verisi(gizlilik="Müşteri")).gizlilik == Gizlilik.MUSTERI


def test_gecersiz_id() -> None:
    with pytest.raises(ValidationError):
        Book.model_validate(kitap_verisi(id="TB-tst-001", dokuman_no="TB-tst-001"))


def test_eksik_zorunlu_alan() -> None:
    veri = kitap_verisi()
    del veri["baslik"]
    with pytest.raises(ValidationError):
        Book.model_validate(veri)


def test_hatali_tarih() -> None:
    with pytest.raises(ValidationError):
        Book.model_validate(kitap_verisi(tarih="2026-13-45"))


def test_dokuman_no_id_ile_ayni_olmali() -> None:
    with pytest.raises(ValidationError):
        Book.model_validate(kitap_verisi(dokuman_no="TB-TST-999"))


def test_yinelenen_modul() -> None:
    with pytest.raises(ValidationError):
        Book.model_validate(kitap_verisi(moduller=["00-a", "00-b"]))


def test_modul_sirasi_artan_olmali() -> None:
    with pytest.raises(ValidationError):
        Book.model_validate(kitap_verisi(moduller=["01-a", "00-b"]))


def test_ilk_modul_00_ile_baslamali() -> None:
    with pytest.raises(ValidationError):
        Book.model_validate(kitap_verisi(moduller=["01-a"]))


def test_revizyon_boslugu() -> None:
    veri = kitap_verisi(
        surum="R2",
        revizyonlar=[
            {"rev": "R0", "tarih": date(2026, 1, 1), "aciklama": "Kurgusal", "degisen_moduller": []},
            {"rev": "R2", "tarih": date(2026, 1, 2), "aciklama": "Kurgusal", "degisen_moduller": []},
        ],
    )
    with pytest.raises(ValidationError):
        Book.model_validate(veri)


def test_surum_son_revizyon_olmali() -> None:
    veri = kitap_verisi(
        surum="R1",
        onaylar=TAM_ONAYLAR,
        revizyonlar=[
            {"rev": "R0", "tarih": date(2026, 1, 1), "aciklama": "Kurgusal", "degisen_moduller": []},
        ],
    )
    with pytest.raises(ValidationError):
        Book.model_validate(veri)


def test_revizyon_tarihi_geriye_gitmez() -> None:
    veri = kitap_verisi(
        surum="R1",
        onaylar=TAM_ONAYLAR,
        revizyonlar=[
            {"rev": "R0", "tarih": date(2026, 2, 1), "aciklama": "Kurgusal", "degisen_moduller": []},
            {"rev": "R1", "tarih": date(2026, 1, 1), "aciklama": "Kurgusal", "degisen_moduller": []},
        ],
    )
    with pytest.raises(ValidationError):
        Book.model_validate(veri)


def test_onay_sirasi_atlanamaz() -> None:
    veri = kitap_verisi(
        onaylar={
            "ana_hat": {"kisi": "", "tarih": ""},
            "teknik": {"kisi": "Kurgusal Mühendis", "tarih": date(2026, 1, 3)},
            "yayin": {"kisi": "", "tarih": ""},
        }
    )
    with pytest.raises(ValidationError):
        Book.model_validate(veri)


def test_r1_yayin_onayi_ister() -> None:
    veri = kitap_verisi(
        surum="R1",
        revizyonlar=[
            {"rev": "R0", "tarih": date(2026, 1, 1), "aciklama": "Kurgusal", "degisen_moduller": []},
            {"rev": "R1", "tarih": date(2026, 1, 2), "aciklama": "Kurgusal", "degisen_moduller": []},
        ],
    )
    with pytest.raises(ValidationError):
        Book.model_validate(veri)


def test_onayli_r1_gecerli() -> None:
    veri = kitap_verisi(
        surum="R1",
        onaylar=TAM_ONAYLAR,
        revizyonlar=[
            {"rev": "R0", "tarih": date(2026, 1, 1), "aciklama": "Kurgusal", "degisen_moduller": []},
            {
                "rev": "R1",
                "tarih": date(2026, 1, 2),
                "aciklama": "Kurgusal yayın",
                "degisen_moduller": ["00-ornek-modul"],
            },
        ],
    )
    kitap = Book.model_validate(veri)
    assert kitap.yayina_hazir_mi()


def test_tanimsiz_degisen_modul() -> None:
    veri = kitap_verisi(
        surum="R1",
        onaylar=TAM_ONAYLAR,
        revizyonlar=[
            {"rev": "R0", "tarih": date(2026, 1, 1), "aciklama": "Kurgusal", "degisen_moduller": []},
            {
                "rev": "R1",
                "tarih": date(2026, 1, 2),
                "aciklama": "Kurgusal",
                "degisen_moduller": ["99-yok"],
            },
        ],
    )
    with pytest.raises(ValidationError):
        Book.model_validate(veri)


def test_extra_alan_reddedilir() -> None:
    with pytest.raises(ValidationError):
        Book.model_validate(kitap_verisi(bilinmeyen="x"))
