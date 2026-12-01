"""Teknik iddia (TechnicalClaim) ve insan incelemesi modelleri.

Kimlik ile sürüm geçmişi ayrımı
-------------------------------
Bir iddianın ``id`` alanı **sabittir**: metin değişse de aynı iddiadır.
Metin değiştiğinde ``surum`` artar, eski sürüm ``gecmis`` listesine yazılır
ve ``icerik_hash`` yeniden hesaplanır. Böylece "hangi metin hangi sürümde
söylendi?" sorusu her zaman yanıtlanabilir.

İnsan incelemesi
----------------
Otomatik cümle ayrıştırıcı tek başına karar mercii değildir. Sistem
``AtifsizIfadeAdayi`` kayıtlarıyla olası atıfsız ifadeleri işaretler; bir
iddia ``dogrulandi`` durumuna ancak ``tespit.insan_inceledi == True`` ise
geçebilir.
"""

from __future__ import annotations

from datetime import date

from pydantic import Field, ValidationInfo, model_validator

from .base import TBFrozen, TBModel, BosMetin, BosTarih, metin_hash, normalize_metin
from .citation import Citation
from .enums import (
    AdayDurumu,
    AdayNedeni,
    ClaimDurumu,
    ClaimTuru,
    GuvenDuzeyi,
    IsaretTuru,
    KaynakTuru,
    TespitYontemi,
)
from .ids import AdayId, ClaimId, ModuleId, Sha256


class ClaimGecmisi(TBFrozen):
    """Bir iddianın önceki sürümünün dondurulmuş kaydı."""

    surum: int = Field(ge=1)
    icerik_hash: Sha256
    tarih: BosTarih = None
    aciklama: str = Field(min_length=3, max_length=300)


class Tespit(TBFrozen):
    """İddianın nasıl tespit edildiği ve insan incelemesi durumu."""

    yontem: TespitYontemi = TespitYontemi.HIBRIT
    insan_inceledi: bool = False
    isaretler: list[IsaretTuru] = Field(default_factory=list)
    notu: BosMetin = Field(default=None, alias="not")


class TechnicalClaim(TBFrozen):
    """Kaynağa bağlanmış tek bir teknik iddia."""

    id: ClaimId
    modul_id: ModuleId
    metin: str = Field(min_length=10, max_length=2000)
    tur: ClaimTuru = ClaimTuru.OLGU
    atiflar: list[Citation] = Field(
        min_length=1,
        description="İddiayı destekleyen en az bir atıf zorunludur.",
    )
    durum: ClaimDurumu = ClaimDurumu.TASLAK
    guven: GuvenDuzeyi = GuvenDuzeyi.COK_DUSUK
    tespit: Tespit = Field(default_factory=Tespit)
    icerik_hash: Sha256 | None = None
    surum: int = Field(default=1, ge=1)
    gecmis: list[ClaimGecmisi] = Field(default_factory=list)
    tarih: BosTarih = None

    # --- Hash yönetimi ------------------------------------------------------

    @model_validator(mode="before")
    @classmethod
    def _hash_otomatik_hesapla(cls, veri: object) -> object:
        """`icerik_hash` verilmemişse metinden hesaplanır."""
        if isinstance(veri, dict):
            metin = veri.get("metin")
            if isinstance(metin, str) and metin.strip() and not veri.get("icerik_hash"):
                return {**veri, "icerik_hash": metin_hash(metin)}
        return veri

    @model_validator(mode="after")
    def _hash_metinle_tutarli(self) -> "TechnicalClaim":
        beklenen = metin_hash(self.metin)
        if self.icerik_hash != beklenen:
            raise ValueError(
                "icerik_hash metinle uyuşmuyor. Metni elle değiştirmeyin; "
                "'revize_metin()' kullanın."
            )
        return self

    # --- Kanıt ve inceleme kuralları ---------------------------------------

    @model_validator(mode="after")
    def _insan_incelemesi_zorunlu(self) -> "TechnicalClaim":
        if self.durum == ClaimDurumu.DOGRULANDI:
            if not self.tespit.insan_inceledi:
                raise ValueError(
                    "Bir iddia 'dogrulandi' olamaz: insan incelemesi "
                    "(tespit.insan_inceledi) tamamlanmamış."
                )
            if self.guven in (GuvenDuzeyi.COK_DUSUK, GuvenDuzeyi.DUSUK):
                raise ValueError(
                    "'dogrulandi' durumu için güven en az 'orta' olmalıdır "
                    "(GUVEN_RUBRIGI)."
                )
        return self

    @model_validator(mode="after")
    def _guvenlik_iddiasi_zayif_olamaz(self) -> "TechnicalClaim":
        if self.tur == ClaimTuru.GUVENLIK and self.guven == GuvenDuzeyi.COK_DUSUK:
            raise ValueError(
                "Güvenlik iddiaları 'cok_dusuk' güvenle kaydedilemez; "
                "doğrulanmış kaynak gerekir."
            )
        return self

    @model_validator(mode="after")
    def _ai_ozet_tek_kanit_olamaz(self, info: ValidationInfo) -> "TechnicalClaim":
        registry = (info.context or {}).get("kaynaklar")
        if registry is None:
            return self

        cozulen = [registry.kaynak(c.kaynak_id) for c in self.atiflar if c.kaynak_id in registry]
        if len(cozulen) == len(self.atiflar) and all(
            k.tur == KaynakTuru.AI_OZET for k in cozulen
        ):
            raise ValueError(
                "Yalnızca AI özetlerine dayanan iddia teknik kanıt sayılmaz; "
                "en az bir doğrulanabilir kaynak gerekir."
            )
        return self

    @model_validator(mode="after")
    def _surum_gecmis_tutarliligi(self) -> "TechnicalClaim":
        if self.surum == 1 and self.gecmis:
            raise ValueError("Sürüm 1 olan iddianın geçmişi boş olmalıdır.")
        if self.surum > 1:
            if not self.gecmis:
                raise ValueError(
                    f"Sürüm {self.surum} için geçmiş kaydı zorunludur; "
                    "revizyon 'revize_metin()' ile yapılmalıdır."
                )
            onceki = self.gecmis[-1].surum
            if onceki != self.surum - 1:
                raise ValueError(
                    "Geçmiş kaydı süreklilik göstermiyor: "
                    f"son kayıt sürüm {onceki}, beklenen {self.surum - 1}."
                )
        return self

    # --- Revizyon -----------------------------------------------------------

    def revize_metin(
        self,
        yeni_metin: str,
        *,
        aciklama: str,
        tarih: date | None = None,
    ) -> "TechnicalClaim":
        """Metni revize eder; **kimliği korur**, sürümü artırır.

        İnsan incelemesi sıfırlanır ve iddia yeniden ``taslak`` olur: metni
        değişen bir iddia, önceki onayı taşıyamaz.
        """
        if normalize_metin(yeni_metin) == normalize_metin(self.metin):
            raise ValueError("Yeni metin mevcut metinle aynı; revizyon oluşturulmadı.")

        gecmis = [kayit.model_dump() for kayit in self.gecmis]
        gecmis.append(
            {
                "surum": self.surum,
                "icerik_hash": self.icerik_hash,
                "tarih": self.tarih,
                "aciklama": aciklama or f"Sürüm {self.surum} revizyonu",
            }
        )

        veri = self.model_dump()
        veri.update(
            {
                "metin": yeni_metin,
                "icerik_hash": metin_hash(yeni_metin),
                "surum": self.surum + 1,
                "gecmis": gecmis,
                "durum": ClaimDurumu.TASLAK,
                "tespit": {
                    "yontem": TespitYontemi.HIBRIT,
                    "insan_inceledi": False,
                    "isaretler": [isaret.value for isaret in self.tespit.isaretler],
                    "not": "Metin revizyonu sonrası insan incelemesi gerekir.",
                },
                "tarih": tarih or self.tarih,
            }
        )
        return type(self).model_validate(veri)


class AtifsizIfadeAdayi(TBModel):
    """Otomatik tespitin insan incelemesine bıraktığı ifade adayı.

    Sistem bu kayıtları üretir; insan ``iddia_oldu`` veya ``yok_sayildi``
    kararını verir. Böylece "iddia mı değil mi?" kararı yalnızca cümle
    ayrıştırıcıya bırakılmaz.
    """

    id: AdayId
    modul_id: ModuleId
    metin: str = Field(min_length=10, max_length=2000)
    satir: int | None = Field(default=None, ge=1)
    neden: AdayNedeni = AdayNedeni.ATIF_YOK
    durum: AdayDurumu = AdayDurumu.BEKLEMEDE
    inceleyen: BosMetin = None
    tarih: BosTarih = None
    notu: BosMetin = Field(default=None, alias="not")

    @model_validator(mode="after")
    def _karar_tamamlanmali(self) -> "AtifsizIfadeAdayi":
        if self.durum != AdayDurumu.BEKLEMEDE:
            if not self.inceleyen:
                raise ValueError("İncelenmiş adaylarda 'inceleyen' zorunludur.")
            if self.tarih is None:
                raise ValueError("İncelenmiş adaylarda 'tarih' zorunludur.")
        return self


__all__ = [
    "AtifsizIfadeAdayi",
    "ClaimGecmisi",
    "TechnicalClaim",
    "Tespit",
]
