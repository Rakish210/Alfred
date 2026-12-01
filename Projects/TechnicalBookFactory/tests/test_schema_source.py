"""Source modeli testleri — kurgusal veri (TEST FIXTURE).

Kapsanan iş kuralları:
* standart → sürüm zorunlu
* URL → erişim tarihi zorunlu
* sources/ dışına çıkan yol reddedilir
* SHA-256 biçimi
* telif ≠ atıf yasağı; kamuya açık ≠ kamu malı
* AI özeti tek başına kanıt değildir
* güven düzeyi rubriği
"""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from technicalbookfactory.schema.enums import (
    DogrulamaDurumu,
    ErisimDurumu,
    GuvenDuzeyi,
    KaynakTuru,
    TelifDurumu,
)
from technicalbookfactory.schema.source import Source
from tests.yardimcilar import kaynak_verisi

DOGRULANMADI = {
    "durum": "dogrulanmadi",
    "yontem": None,
    "kisi": None,
    "tarih": None,
}


def test_gecerli_kaynak() -> None:
    kaynak = Source.model_validate(kaynak_verisi())
    assert kaynak.id == "SRC-901"
    assert kaynak.izinler.cogaltma is False


def test_standartta_surum_zorunlu() -> None:
    with pytest.raises(ValidationError, match="surum"):
        Source.model_validate(kaynak_verisi(tur="standart", surum=None))


def test_standart_surumle_gecerli() -> None:
    kaynak = Source.model_validate(kaynak_verisi(tur="standart", surum="TS EN 000:2026"))
    assert kaynak.tur == KaynakTuru.STANDART


def test_url_erisim_tarihi_ister() -> None:
    with pytest.raises(ValidationError, match="erisim_tarihi"):
        Source.model_validate(
            kaynak_verisi(url="https://example.invalid/kurgusal", erisim_tarihi=None)
        )


def test_url_erisim_tarihiyle_gecerli() -> None:
    kaynak = Source.model_validate(
        kaynak_verisi(url="https://example.invalid/kurgusal", erisim_tarihi=date(2026, 2, 1))
    )
    assert str(kaynak.url).startswith("https://example.invalid")


def test_hatali_sha256() -> None:
    with pytest.raises(ValidationError):
        Source.model_validate(kaynak_verisi(sha256="abc"))


def test_sha256_buyuk_harf_kabul_edilir() -> None:
    kaynak = Source.model_validate(kaynak_verisi(sha256="A" * 64))
    assert kaynak.sha256 == "a" * 64


@pytest.mark.parametrize(
    "yol",
    ["../kacis.txt", "/etc/passwd", "C:\\Windows\\win.ini", "a/../../b.txt"],
)
def test_sources_disina_cikan_yol_reddedilir(yol: str) -> None:
    with pytest.raises(ValidationError):
        Source.model_validate(kaynak_verisi(dosya_yolu=yol))


def test_kamu_mali_dayanak_ister() -> None:
    with pytest.raises(ValidationError, match="lisans_dayanagi"):
        Source.model_validate(kaynak_verisi(telif_durumu="kamu_mali", lisans_dayanagi=None))


def test_kamu_mali_dayanakla_gecerli() -> None:
    kaynak = Source.model_validate(
        kaynak_verisi(telif_durumu="kamu_mali", lisans_dayanagi="Kurgusal kamu malı dayanağı")
    )
    assert kaynak.telif_durumu == TelifDurumu.KAMU_MALI


def test_kamuya_acik_kamu_mali_degildir() -> None:
    kaynak = Source.model_validate(
        kaynak_verisi(erisim_durumu="kamuya_acik", telif_durumu="telifli")
    )
    assert kaynak.erisim_durumu == ErisimDurumu.KAMUYA_ACIK
    assert kaynak.telif_durumu == TelifDurumu.TELIFLI
    assert kaynak.izinler.cogaltma is False


def test_telifli_kaynak_atifsiz_birakilmaz() -> None:
    with pytest.raises(ValidationError):
        Source.model_validate(
            kaynak_verisi(izinler={"atif": False, "alinti": False, "cogaltma": False, "gorsel_cogaltma": False})
        )


def test_telifli_kaynak_atif_yapilabilir() -> None:
    # Telifli olmak atfı yasaklamaz; yalnızca çoğaltma izni ayrıdır.
    kaynak = Source.model_validate(kaynak_verisi(izinler={"atif": True}))
    assert kaynak.telif_durumu == TelifDurumu.TELIFLI
    assert kaynak.izinler.atif is True
    assert kaynak.izinler.cogaltma is False


def test_cogaltma_izni_dayanak_ister() -> None:
    with pytest.raises(ValidationError, match="lisans_dayanagi"):
        Source.model_validate(kaynak_verisi(izinler={"atif": True, "cogaltma": True}))


def test_cogaltma_izni_dayanakla_gecerli() -> None:
    kaynak = Source.model_validate(
        kaynak_verisi(
            izinler={"atif": True, "cogaltma": True},
            lisans_dayanagi="Kurgusal lisans sözleşmesi",
        )
    )
    assert kaynak.izinler.cogaltma is True


def test_bilinmeyen_telifte_cogaltma_yasak() -> None:
    with pytest.raises(ValidationError):
        Source.model_validate(
            kaynak_verisi(
                telif_durumu="bilinmiyor",
                izinler={"atif": True, "cogaltma": True},
                lisans_dayanagi="Kurgusal dayanak",
            )
        )


def test_ai_ozeti_yuksek_guven_olamaz() -> None:
    with pytest.raises(ValidationError, match="yuksek"):
        Source.model_validate(
            kaynak_verisi(
                tur="ai_ozet",
                guven="yuksek",
                dogrulama={
                    "durum": "dogrulandi",
                    "yontem": "capraz",
                    "kisi": "Kurgusal Doğrulayıcı",
                    "tarih": date(2026, 2, 2),
                },
            )
        )


def test_ai_ozeti_birincil_olamaz() -> None:
    with pytest.raises(ValidationError, match="birincil"):
        Source.model_validate(
            kaynak_verisi(
                tur="ai_ozet",
                guven="cok_dusuk",
                dogrulama={
                    "durum": "dogrulandi",
                    "yontem": "birincil",
                    "kisi": "Kurgusal Doğrulayıcı",
                    "tarih": date(2026, 2, 2),
                },
            )
        )


def test_ai_ozeti_kanit_degildir() -> None:
    kaynak = Source.model_validate(
        kaynak_verisi(tur="ai_ozet", guven="cok_dusuk", dogrulama=DOGRULANMADI)
    )
    assert kaynak.kanit_olarak_kullanilabilir_mi() is False


def test_yuksek_guven_capraz_dogrulama_ister() -> None:
    with pytest.raises(ValidationError, match="yuksek"):
        Source.model_validate(kaynak_verisi(guven="yuksek"))


def test_yuksek_guven_caprazla_gecerli() -> None:
    kaynak = Source.model_validate(
        kaynak_verisi(
            guven="yuksek",
            dogrulama={
                "durum": "dogrulandi",
                "yontem": "capraz",
                "kisi": "Kurgusal Doğrulayıcı",
                "tarih": date(2026, 2, 2),
            },
        )
    )
    assert kaynak.guven == GuvenDuzeyi.YUKSEK


def test_dogrulandi_kisi_ister() -> None:
    with pytest.raises(ValidationError):
        Source.model_validate(
            kaynak_verisi(dogrulama={"durum": "dogrulandi", "yontem": "birincil"})
        )


def test_dogrulanmamis_kaynak_orta_guven_olamaz() -> None:
    with pytest.raises(ValidationError):
        Source.model_validate(kaynak_verisi(guven="orta", dogrulama=DOGRULANMADI))


def test_reddedilmis_kaynak_kanit_degildir() -> None:
    kaynak = Source.model_validate(
        kaynak_verisi(
            guven="cok_dusuk",
            dogrulama={"durum": "reddedildi"},
        )
    )
    assert kaynak.dogrulama.durum == DogrulamaDurumu.REDDEDILDI
    assert kaynak.kanit_olarak_kullanilabilir_mi() is False
