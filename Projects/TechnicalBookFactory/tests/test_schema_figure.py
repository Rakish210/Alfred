"""Figure modeli testleri — kurgusal şema verisi (TEST FIXTURE)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from technicalbookfactory.schema.figure import Figure
from tests.yardimcilar import illustrasyon_verisi, sema_verisi


def _spec_degistir(veri: dict, **degisiklikler: object) -> dict:
    veri["spec"] = {**veri["spec"], **degisiklikler}
    return veri


def test_gecerli_sema() -> None:
    sekil = Figure.model_validate(sema_verisi())
    assert sekil.spec is not None
    assert len(sekil.spec.dugumler) == 2


def test_gecerli_illustrasyon() -> None:
    sekil = Figure.model_validate(illustrasyon_verisi())
    assert sekil.teknik_iddia_tasir is False
    assert sekil.ai_uretim is not None


def test_sema_ai_ile_uretemez() -> None:
    with pytest.raises(ValidationError):
        Figure.model_validate(sema_verisi(uretim="ai"))


def test_illustrasyon_kodla_uretemez() -> None:
    with pytest.raises(ValidationError):
        Figure.model_validate(illustrasyon_verisi(uretim="kod"))


def test_illustrasyon_iddia_tasiyamaz() -> None:
    with pytest.raises(ValidationError, match="iddia"):
        Figure.model_validate(illustrasyon_verisi(teknik_iddia_tasir=True))


def test_illustrasyon_olcu_tasiyamaz() -> None:
    with pytest.raises(ValidationError, match="ölçü"):
        Figure.model_validate(illustrasyon_verisi(olcu_var=True))


def test_illustrasyon_koken_kaydi_ister() -> None:
    with pytest.raises(ValidationError, match="ai_uretim"):
        Figure.model_validate(illustrasyon_verisi(ai_uretim=None))


def test_sema_spec_ister() -> None:
    with pytest.raises(ValidationError, match="spec"):
        Figure.model_validate(sema_verisi(spec=None))


def test_olcu_var_olcusuz_olamaz() -> None:
    veri = sema_verisi()
    veri["spec"]["olculer"] = []
    with pytest.raises(ValidationError, match="ölçü"):
        Figure.model_validate(veri)


def test_sarkan_kenar_reddedilir() -> None:
    veri = sema_verisi()
    veri["spec"]["kenarlar"] = [{"kaynak": "P-101", "hedef": "X-999"}]
    with pytest.raises(ValidationError, match="tanımsız"):
        Figure.model_validate(veri)


def test_yinelenen_dugum_reddedilir() -> None:
    veri = sema_verisi()
    veri["spec"]["dugumler"].append(
        {"id": "P-101", "etiket": "Kurgusal Yedek Pompa", "tur": "pompa"}
    )
    with pytest.raises(ValidationError, match="tekil"):
        Figure.model_validate(veri)


def test_yinelenen_etiket_reddedilir() -> None:
    veri = sema_verisi()
    veri["spec"]["dugumler"].append(
        {"id": "P-102", "etiket": "Kurgusal Pompa", "tur": "pompa"}
    )
    with pytest.raises(ValidationError, match="etiket"):
        Figure.model_validate(veri)


def test_akis_dongusu_reddedilir() -> None:
    veri = sema_verisi()
    veri["spec"]["kenarlar"] = [
        {"kaynak": "P-101", "hedef": "V-201"},
        {"kaynak": "V-201", "hedef": "P-101"},
    ]
    with pytest.raises(ValidationError, match="döngü"):
        Figure.model_validate(veri)


def test_geri_donus_kenari_donguye_izin_verir() -> None:
    veri = sema_verisi()
    veri["spec"]["kenarlar"] = [
        {"kaynak": "P-101", "hedef": "V-201"},
        {"kaynak": "V-201", "hedef": "P-101", "geri_donus": True},
    ]
    assert Figure.model_validate(veri).spec is not None


def test_birimsiz_veya_tanimsiz_birim_reddedilir() -> None:
    veri = sema_verisi()
    veri["spec"]["olculer"] = [{"deger": 50, "birim": "furlong"}]
    with pytest.raises(ValidationError, match="birim"):
        Figure.model_validate(veri)


def test_aciklama_zorunlu() -> None:
    with pytest.raises(ValidationError):
        Figure.model_validate(sema_verisi(aciklama="kısa"))


def test_dusuk_dpi_reddedilir() -> None:
    with pytest.raises(ValidationError, match="300"):
        Figure.model_validate(illustrasyon_verisi(dpi=150))


def test_dosya_yolu_kacis_reddedilir() -> None:
    with pytest.raises(ValidationError):
        Figure.model_validate(sema_verisi(dosya="../../kacis.svg"))


def test_fotograf_kanit_ise_kaynak_ister() -> None:
    with pytest.raises(ValidationError, match="kaynak"):
        Figure.model_validate(
            {
                "id": "FIG-M00-003",
                "modul_id": "TB-TST-001-M00",
                "tip": "fotograf",
                "uretim": "saha",
                "dosya": "figures/kurgusal-foto.jpg",
                "aciklama": "TEST FIXTURE — Kurgusal saha fotoğrafı",
                "teknik_iddia_tasir": True,
            }
        )


def test_extra_alan_reddedilir() -> None:
    with pytest.raises(ValidationError):
        Figure.model_validate(sema_verisi(bilinmeyen="x"))
