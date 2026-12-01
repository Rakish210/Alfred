"""Modül (Module) modeli.

Mevcut modül şablonundaki YAML ön bilgisi (frontmatter) ile birebir
uyumludur: ``id, baslik, seviye, sure_dk, on_kosullar,
ogrenme_hedefleri, guvenlik, kaynaklar, onay``.

Kurallar
--------
* Taslak dışındaki bir modülün en az bir kaynağı olmalıdır.
* ``teknik_onayli`` / ``yayin`` için doğrulayan kişi ve tarih zorunludur.
* Öğrenme hedefleri boş olamaz (en fazla 8).
"""

from __future__ import annotations

from typing import Annotated

from pydantic import Field, StringConstraints, model_validator

from .base import TBModel, BosMetin, BosTarih, yinelenenler
from .enums import GuvenlikSeviyesi, ModulOnayDurumu, Seviye
from .ids import ModuleId, SourceId

OgrenmeHedefi = Annotated[str, StringConstraints(min_length=5, max_length=300)]
OnKosul = Annotated[str, StringConstraints(min_length=3, max_length=300)]


class ModulOnay(TBModel):
    """Modülün yayın akışındaki durumu."""

    durum: ModulOnayDurumu = ModulOnayDurumu.TASLAK
    dogrulayan: BosMetin = None
    tarih: BosTarih = None
    notu: BosMetin = Field(default=None, alias="not")

    @model_validator(mode="after")
    def _onay_kaniti(self) -> "ModulOnay":
        if self.durum in (ModulOnayDurumu.TEKNIK_ONAYLI, ModulOnayDurumu.YAYIN):
            if not self.dogrulayan:
                raise ValueError(
                    f"'{self.durum.value}' durumu için doğrulayan kişi zorunludur."
                )
            if self.tarih is None:
                raise ValueError(f"'{self.durum.value}' durumu için onay tarihi zorunludur.")
        if self.dogrulayan and self.tarih is None:
            raise ValueError("'dogrulayan' verilmişse 'tarih' de verilmelidir.")
        return self


class Module(TBModel):
    """Tek bir eğitim modülünün üst verisi."""

    id: ModuleId
    baslik: str = Field(min_length=3, max_length=200)
    seviye: Seviye = Seviye.IKISI
    sure_dk: int = Field(ge=5, le=480)
    on_kosullar: list[OnKosul] = Field(default_factory=list)
    ogrenme_hedefleri: list[OgrenmeHedefi] = Field(min_length=1, max_length=8)
    guvenlik: list[GuvenlikSeviyesi] = Field(default_factory=list)
    kaynaklar: list[SourceId] = Field(default_factory=list)
    onay: ModulOnay = Field(default_factory=ModulOnay)

    @model_validator(mode="after")
    def _kaynaklar_tekil(self) -> "Module":
        degerler = list(self.kaynaklar)
        if len(set(degerler)) != len(degerler):
            raise ValueError(f"Modülde yinelenen kaynak ID'si var: {yinelenenler(degerler)}")
        return self

    @model_validator(mode="after")
    def _taslak_degilse_kaynak_zorunlu(self) -> "Module":
        if self.onay.durum != ModulOnayDurumu.TASLAK and not self.kaynaklar:
            raise ValueError(
                "Taslak dışındaki modüllerde en az bir kaynak ('kaynaklar') zorunludur."
            )
        return self

    @model_validator(mode="after")
    def _guvenlik_tekrari(self) -> "Module":
        degerler = [g.value for g in self.guvenlik]
        if len(set(degerler)) != len(degerler):
            raise ValueError(f"Güvenlik seviyeleri yineleniyor: {yinelenenler(degerler)}")
        return self


__all__ = ["Module", "ModulOnay"]
