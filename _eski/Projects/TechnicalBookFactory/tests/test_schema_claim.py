"""TechnicalClaim ve insan incelemesi testleri — kurgusal veri (TEST FIXTURE)."""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from technicalbookfactory.schema.base import metin_hash
from technicalbookfactory.schema.claim import AtifsizIfadeAdayi, TechnicalClaim
from technicalbookfactory.schema.enums import ClaimDurumu, IsaretTuru
from technicalbookfactory.schema.registry import SourceRegistry
from technicalbookfactory.schema.source import Source
from technicalbookfactory.schema.yaml_io import read_yaml_file
from tests.yardimcilar import iddia_verisi, kaynak_verisi


def _registry(*kaynaklar: dict) -> SourceRegistry:
    return SourceRegistry([Source.model_validate(k) for k in kaynaklar])


AI_KAYNAK = kaynak_verisi(
    id="SRC-902",
    tur="ai_ozet",
    guven="cok_dusuk",
    dogrulama={"durum": "dogrulanmadi", "yontem": None, "kisi": None, "tarih": None},
)


def test_gecerli_iddia() -> None:
    iddia = TechnicalClaim.model_validate(iddia_verisi())
    assert iddia.surum == 1
    assert iddia.gecmis == []
    assert iddia.icerik_hash == metin_hash(iddia.metin)


def test_fixture_dosyasindan_iddia(gecerli_fixture) -> None:
    registry = _registry(kaynak_verisi())
    veri = read_yaml_file(gecerli_fixture / "iddia.yaml")
    iddia = TechnicalClaim.model_validate(veri, context=registry.baglam())
    assert iddia.id == "CLM-M00-001"
    assert len(iddia.atiflar) == 1


def test_atifsiz_iddia_reddedilir() -> None:
    with pytest.raises(ValidationError):
        TechnicalClaim.model_validate(iddia_verisi(atiflar=[]))


def test_yanlis_icerik_hash_reddedilir() -> None:
    with pytest.raises(ValidationError, match="icerik_hash"):
        TechnicalClaim.model_validate(iddia_verisi(icerik_hash="0" * 64))


def test_hash_otomatik_hesaplanir() -> None:
    iddia = TechnicalClaim.model_validate(iddia_verisi())
    assert iddia.icerik_hash is not None


def test_revize_metin_kimligi_korur_surumu_artirir() -> None:
    eski = TechnicalClaim.model_validate(iddia_verisi())
    yeni = eski.revize_metin(
        "TEST FIXTURE: Kurgusal cihaz, revize edilmiş kurgusal bir kontrol gerektirir.",
        aciklama="Kurgusal metin düzeltmesi",
        tarih=date(2026, 4, 1),
    )

    assert yeni.id == eski.id
    assert yeni.surum == 2
    assert len(yeni.gecmis) == 1
    assert yeni.gecmis[0].surum == 1
    assert yeni.gecmis[0].icerik_hash == eski.icerik_hash
    assert yeni.icerik_hash == metin_hash(yeni.metin)
    assert yeni.durum == ClaimDurumu.TASLAK
    assert yeni.tespit.insan_inceledi is False
    # Eski kayıt değişmez (frozen).
    assert eski.surum == 1
    assert eski.metin != yeni.metin


def test_revize_ayni_metin_reddedilir() -> None:
    iddia = TechnicalClaim.model_validate(iddia_verisi())
    with pytest.raises(ValueError):
        iddia.revize_metin(iddia.metin, aciklama="Anlamsız revizyon")


def test_dogrulandi_insan_incelemesi_ister() -> None:
    veri = iddia_verisi(durum="dogrulandi", guven="orta")
    with pytest.raises(ValidationError, match="insan incelemesi"):
        TechnicalClaim.model_validate(veri)


def test_dogrulandi_insan_incelemesiyle_gecerli() -> None:
    veri = iddia_verisi(
        durum="dogrulandi",
        guven="orta",
        tespit={"yontem": "insan", "insan_inceledi": True, "isaretler": []},
    )
    assert TechnicalClaim.model_validate(veri).durum == ClaimDurumu.DOGRULANDI


def test_dogrulandi_dusuk_guvenle_olamaz() -> None:
    veri = iddia_verisi(
        durum="dogrulandi",
        guven="dusuk",
        tespit={"yontem": "insan", "insan_inceledi": True, "isaretler": []},
    )
    with pytest.raises(ValidationError):
        TechnicalClaim.model_validate(veri)


def test_guvenlik_iddiasi_zayif_guvenle_olamaz() -> None:
    with pytest.raises(ValidationError, match="Güvenlik"):
        TechnicalClaim.model_validate(iddia_verisi(tur="guvenlik", guven="cok_dusuk"))


def test_ai_ozeti_tek_kanit_olamaz() -> None:
    registry = _registry(AI_KAYNAK)
    veri = iddia_verisi(
        atiflar=[
            {
                "kaynak_id": "SRC-902",
                "sayfa": "3",
                "alinti": "Kurgusal AI özeti: cihaz kurgusal kontrol gerektirir.",
            }
        ]
    )
    with pytest.raises(ValidationError, match="AI"):
        TechnicalClaim.model_validate(veri, context=registry.baglam())


def test_ai_ozeti_yaninda_gercek_kaynak_gecerli() -> None:
    registry = _registry(kaynak_verisi(), AI_KAYNAK)
    veri = iddia_verisi(
        atiflar=[
            {
                "kaynak_id": "SRC-901",
                "sayfa": "12",
                "alinti": "Kurgusal cihaz kurgusal bir ön kontrol gerektirir.",
            },
            {
                "kaynak_id": "SRC-902",
                "sayfa": "3",
                "alinti": "Kurgusal AI özeti: cihaz kurgusal kontrol gerektirir.",
            },
        ]
    )
    iddia = TechnicalClaim.model_validate(veri, context=registry.baglam())
    assert len(iddia.atiflar) == 2


def test_bilinmeyen_kaynak_reddedilir() -> None:
    registry = _registry(kaynak_verisi())
    veri = iddia_verisi(
        atiflar=[
            {
                "kaynak_id": "SRC-999",
                "sayfa": "1",
                "alinti": "Kurgusal kaynak metni burada yer alır.",
            }
        ]
    )
    with pytest.raises(ValidationError, match="bulunamadı"):
        TechnicalClaim.model_validate(veri, context=registry.baglam())


def test_surum_gecmissiz_olamaz() -> None:
    with pytest.raises(ValidationError, match="geçmiş"):
        TechnicalClaim.model_validate(iddia_verisi(surum=2))


def test_otomatik_tespit_isareti_tasinabilir() -> None:
    veri = iddia_verisi(
        tespit={
            "yontem": "otomatik",
            "insan_inceledi": False,
            "isaretler": ["kaynaksiz_aday"],
        }
    )
    iddia = TechnicalClaim.model_validate(veri)
    assert IsaretTuru.KAYNAKSIZ_ADAY in iddia.tespit.isaretler


def test_aday_beklemede_gecerli() -> None:
    aday = AtifsizIfadeAdayi.model_validate(
        {
            "id": "ADY-0001",
            "modul_id": "TB-TST-001-M00",
            "metin": "TEST FIXTURE: Kurgusal atıfsız ifade adayı.",
            "satir": 12,
            "neden": "atif_yok",
        }
    )
    assert aday.durum.value == "beklemede"


def test_aday_karar_inceleyen_ister() -> None:
    with pytest.raises(ValidationError):
        AtifsizIfadeAdayi.model_validate(
            {
                "id": "ADY-0002",
                "modul_id": "TB-TST-001-M00",
                "metin": "TEST FIXTURE: Kurgusal atıfsız ifade adayı.",
                "durum": "iddia_oldu",
            }
        )
