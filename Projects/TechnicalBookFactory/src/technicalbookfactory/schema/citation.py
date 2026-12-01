"""Atıf (Citation) modeli.

Bir atıf, iddiayı kaynağa bağlayan **kanıt kaydıdır**. Bu yüzden yalnızca
kaynak ID'si değil, kaynak içindeki konum (sayfa veya bölüm) ve destekleyici
kaynak metni (``alinti``) zorunludur.

``alinti`` birebir (kelimesi kelimesine) olmalıdır; serbest özet kabul
edilmez. Bu alan, sonraki aşamada "alıntı gerçekten kaynakta var mı?"
kontrolünün (QA Q03) girdisidir.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BeforeValidator, Field, ValidationInfo, model_validator

from .base import TBFrozen, BosMetin, sayisal_veya_metin
from .enums import Ilinti
from .ids import SourceId

#: Sayfa numarası: 45, "45", "45-47", "s. 45" gibi biçimler kabul edilir.
SayfaNo = Annotated[str | None, BeforeValidator(sayisal_veya_metin)]


class Citation(TBFrozen):
    """Tek bir kaynak atfı."""

    kaynak_id: SourceId
    sayfa: SayfaNo = None
    bolum: BosMetin = None
    alinti: str = Field(
        min_length=10,
        max_length=500,
        description="Kaynaktaki destekleyici metnin birebir alıntısı.",
    )
    ilinti: Ilinti = Ilinti.DOGRUDAN

    @model_validator(mode="after")
    def _konum_zorunlu(self) -> "Citation":
        if self.sayfa is None and not self.bolum:
            raise ValueError(
                "Atıf en az bir konum bilgisi içermelidir: 'sayfa' veya 'bolum'."
            )
        return self

    @model_validator(mode="after")
    def _kaynak_registry_kontrolu(self, info: ValidationInfo) -> "Citation":
        """Bağlamda kaynak kaydı (registry) varsa ID çözümlenebilir olmalıdır.

        Registry verilmediğinde yalnızca biçim doğrulanır; bu, tek başına
        model testlerini ve ön doğrulamayı mümkün kılar. Yayın hattında
        registry her zaman verilir.
        """
        registry = (info.context or {}).get("kaynaklar")
        if registry is not None and self.kaynak_id not in registry:
            raise ValueError(
                f"Atıftaki kaynak ID'si kaynak kaydında bulunamadı: {self.kaynak_id}."
            )
        return self


__all__ = ["Citation", "SayfaNo"]
