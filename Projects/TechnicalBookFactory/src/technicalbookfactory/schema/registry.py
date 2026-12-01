"""Kaynak kaydı (registry) ve izlenebilirlik kontrolleri.

Kaynak ID'lerinin çözümlenmesi Pydantic modelinin tek başına
yapamayacağı bir iştir: kaynaklar ayrı dosyalarda tutulur. Bu modül
"ID → Source" eşlemesini ve iddia düzeyindeki izlenebilirlik
kontrollerini sağlar.

Model doğrulamasına bağlam (context) olarak verilir::

    registry = SourceRegistry([k1, k2])
    iddia = TechnicalClaim.model_validate(veri, context=registry.baglam())

Böylece atıf ID'si çözümlenemiyorsa model doğrulaması durur; registry
verilmediğinde yalnızca biçim kontrolü yapılır.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Iterator

from .claim import TechnicalClaim
from .enums import ClaimTuru, DogrulamaDurumu, GuvenDuzeyi, KaynakTuru
from .source import Source


class KaynakYokHatasi(KeyError):
    """İstenen kaynak ID'si registry'de yok."""


class SourceRegistry:
    """Kaynak ID'lerinden ``Source`` nesnelerine erişim."""

    def __init__(self, kaynaklar: Iterable[Source] = ()) -> None:
        self._kayitlar: dict[str, Source] = {}
        for kaynak in kaynaklar:
            self.ekle(kaynak)

    def ekle(self, kaynak: Source) -> None:
        if kaynak.id in self._kayitlar:
            raise ValueError(f"Kaynak ID'si yineleniyor: {kaynak.id}")
        self._kayitlar[kaynak.id] = kaynak

    def icerir(self, kaynak_id: str) -> bool:
        return kaynak_id in self._kayitlar

    def kaynak(self, kaynak_id: str) -> Source:
        try:
            return self._kayitlar[kaynak_id]
        except KeyError as hata:
            raise KaynakYokHatasi(f"Kaynak bulunamadı: {kaynak_id}") from hata

    def hepsi(self) -> tuple[Source, ...]:
        return tuple(self._kayitlar.values())

    def baglam(self) -> dict[str, Any]:
        """Pydantic `context` parametresi için sözlük."""
        return {"kaynaklar": self}

    def __contains__(self, kaynak_id: object) -> bool:
        return isinstance(kaynak_id, str) and kaynak_id in self._kayitlar

    def __len__(self) -> int:
        return len(self._kayitlar)

    def __iter__(self) -> Iterator[Source]:
        return iter(self._kayitlar.values())


@dataclass(frozen=True)
class IzlenebilirlikSorunu:
    """İzlenebilirlik denetiminde bulunan tek bir sorun."""

    kod: str
    mesaj: str
    kaynak_id: str | None = None


def izlenebilirlik_sorunlari(
    iddia: TechnicalClaim,
    registry: SourceRegistry,
) -> list[IzlenebilirlikSorunu]:
    """Bir iddianın kaynak bağlarını denetler.

    Model doğrulaması biçimi ve varlığı kontrol eder; bu fonksiyon ise
    **kanıt niteliğini** denetler:

    * ``KAYNAK_YOK``        — atıftaki kaynak registry'de yok.
    * ``KANIT_DISI``        — kaynak kanıt olarak kullanılamaz (AI özeti/reddedilmiş).
    * ``AI_TEK_KANIT``      — tüm atıflar AI özeti.
    * ``GUVENLIK_ZAYIF``    — güvenlik iddiası düşük güvenli kaynaklara dayanıyor.
    """
    sorunlar: list[IzlenebilirlikSorunu] = []
    cozulen: list[Source] = []

    for atif in iddia.atiflar:
        if atif.kaynak_id not in registry:
            sorunlar.append(
                IzlenebilirlikSorunu(
                    kod="KAYNAK_YOK",
                    mesaj=f"Atıftaki kaynak kayıtta yok: {atif.kaynak_id}",
                    kaynak_id=atif.kaynak_id,
                )
            )
            continue
        kaynak = registry.kaynak(atif.kaynak_id)
        cozulen.append(kaynak)
        if not kaynak.kanit_olarak_kullanilabilir_mi():
            sorunlar.append(
                IzlenebilirlikSorunu(
                    kod="KANIT_DISI",
                    mesaj=(
                        f"{kaynak.id} kanıt olarak kullanılamaz "
                        f"(tür: {kaynak.tur.value}, doğrulama: {kaynak.dogrulama.durum.value})."
                    ),
                    kaynak_id=kaynak.id,
                )
            )

    if cozulen and all(k.tur == KaynakTuru.AI_OZET for k in cozulen):
        sorunlar.append(
            IzlenebilirlikSorunu(
                kod="AI_TEK_KANIT",
                mesaj="İddia yalnızca AI özetlerine dayanıyor; doğrulanabilir kaynak gerekir.",
            )
        )

    if iddia.tur == ClaimTuru.GUVENLIK and cozulen:
        zayif = [
            k.id
            for k in cozulen
            if k.guven in (GuvenDuzeyi.COK_DUSUK, GuvenDuzeyi.DUSUK)
            or k.dogrulama.durum != DogrulamaDurumu.DOGRULANDI
        ]
        if zayif:
            sorunlar.append(
                IzlenebilirlikSorunu(
                    kod="GUVENLIK_ZAYIF",
                    mesaj=f"Güvenlik iddiası zayıf/doğrulanmamış kaynaklara dayanıyor: {zayif}",
                )
            )
    return sorunlar


__all__ = [
    "IzlenebilirlikSorunu",
    "KaynakYokHatasi",
    "SourceRegistry",
    "izlenebilirlik_sorunlari",
]
