"""Kaynak (Source) modeli ve izin/doğrulama alt modelleri.

Tasarım notları
---------------
* **Telif ≠ atıf yasağı.** Telifli bir esere atıf yapmak serbesttir; ayrı
  tutulan şey *alıntılama* ve *çoğaltma* izinleridir.
* **Kamuya açık ≠ kamu malı.** Erişim durumu (``erisim_durumu``) ile telif
  durumu (``telif_durumu``) ayrı alanlardır. "Kamu malı" iddiası
  ``lisans_dayanagi`` olmadan kabul edilmez.
* **Güven sayı değil, sıralı düzeydir.** Gerekçe: kalibre edilmemiş bir
  oran (ör. 0,87) kesinlik izlenimi verir. Ölçütler aşağıdaki
  ``GUVEN_RUBRIGI`` tablosunda ve ``docs/schema-modeli.md`` içinde yazılıdır.
"""

from __future__ import annotations

from datetime import date

from pydantic import Field, HttpUrl, model_validator

from .base import TBModel, BosMetin, BosTarih, GoreliYol
from .enums import (
    Dil,
    DogrulamaDurumu,
    DogrulamaYontemi,
    ErisimDurumu,
    GuvenDuzeyi,
    KaynakTuru,
    TelifDurumu,
)
from .ids import Sha256, SourceId

#: Güven düzeylerinin ölçütleri. Kod içinde de erişilebilir, dokümanda da
#: aynen yer alır; ikisi çelişirse bu sözlük doğrudur.
GUVEN_RUBRIGI: dict[GuvenDuzeyi, str] = {
    GuvenDuzeyi.COK_DUSUK: (
        "Doğrulanmamış, tek ve zayıf kaynak; yalnızca AI özeti veya ikincil aktarım. "
        "Üretim metninde dayanak olarak kullanılmaz."
    ),
    GuvenDuzeyi.DUSUK: (
        "Tek ikincil kaynak veya inceleme süreci henüz tamamlanmamış kaynak. "
        "Yalnızca insan onayıyla kullanılabilir."
    ),
    GuvenDuzeyi.ORTA: (
        "Doğrulanmış tek birincil kaynak (manuel, datasheet, standart maddesi). "
        "Normal üretim için yeterli."
    ),
    GuvenDuzeyi.YUKSEK: (
        "Doğrulanmış ve çapraz kontrol edilmiş (en az iki bağımsız kaynak). "
        "Güvenlik ve hesap iddiaları için aranan düzey."
    ),
}


class Izinler(TBModel):
    """Atıf, alıntı ve çoğaltma izinleri **ayrı** tutulur.

    `atif=True` varsayılandır: bir esere atıf yapmak için telif sahibinden
    izin gerekmez. Diğer izinler kapalı başlar (güvenli taraf).
    """

    atif: bool = True
    alinti: bool = False
    cogaltma: bool = False
    gorsel_cogaltma: bool = False

    @model_validator(mode="after")
    def _atif_kapatilamaz(self) -> "Izinler":
        if not self.atif:
            raise ValueError(
                "Atıf izni kapatılamaz: bu proje kaynağı göstermek zorundadır. "
                "Atıf yapılamayan kaynak kullanılmamalıdır."
            )
        return self


class Dogrulama(TBModel):
    """Kaynağın doğrulanma durumu ve yöntemi."""

    durum: DogrulamaDurumu = DogrulamaDurumu.DOGRULANMADI
    yontem: DogrulamaYontemi | None = None
    kisi: BosMetin = None
    tarih: BosTarih = None
    notu: BosMetin = Field(default=None, alias="not")

    @model_validator(mode="after")
    def _dogrulandi_ise_kanit(self) -> "Dogrulama":
        if self.durum == DogrulamaDurumu.DOGRULANDI:
            if not self.kisi:
                raise ValueError("'dogrulandi' durumu için doğrulayan kişi ('kisi') zorunludur.")
            if self.tarih is None:
                raise ValueError("'dogrulandi' durumu için doğrulama tarihi zorunludur.")
            if self.yontem is None:
                raise ValueError("'dogrulandi' durumu için doğrulama yöntemi zorunludur.")
        return self


class Source(TBModel):
    """Tek bir teknik kaynağın künyesi ve izin durumu."""

    id: SourceId
    tur: KaynakTuru
    baslik: str = Field(min_length=3, max_length=250)
    yayinci: str = Field(min_length=2, max_length=150)
    yayin_tarihi: BosTarih = None
    surum: BosMetin = None

    url: HttpUrl | None = None
    dosya_yolu: GoreliYol | None = None
    sha256: Sha256 | None = None
    erisim_tarihi: BosTarih = None
    sayfa_araligi: BosMetin = None

    dil: Dil = Dil.TR
    erisim_durumu: ErisimDurumu = ErisimDurumu.KAMUYA_ACIK
    telif_durumu: TelifDurumu = TelifDurumu.BILINMIYOR
    lisans_dayanagi: BosMetin = None
    izinler: Izinler = Field(default_factory=Izinler)
    dogrulama: Dogrulama = Field(default_factory=Dogrulama)
    guven: GuvenDuzeyi = GuvenDuzeyi.COK_DUSUK
    notu: BosMetin = Field(default=None, alias="not")

    # --- Alan bazlı doğrulamalar -------------------------------------------

    @model_validator(mode="after")
    def _standart_surum_zorunlu(self) -> "Source":
        if self.tur == KaynakTuru.STANDART and not self.surum:
            raise ValueError(
                "Standart türündeki kaynaklarda 'surum' zorunludur "
                "(ör. 'TS EN 809:2010')."
            )
        return self

    @model_validator(mode="after")
    def _url_erisim_tarihi(self) -> "Source":
        if self.url is not None and self.erisim_tarihi is None:
            raise ValueError("URL içeren kaynaklarda 'erisim_tarihi' zorunludur.")
        return self

    @model_validator(mode="after")
    def _ai_ozet_siniri(self) -> "Source":
        if self.tur == KaynakTuru.AI_OZET:
            if self.guven == GuvenDuzeyi.YUKSEK:
                raise ValueError(
                    "AI özeti 'yuksek' güven düzeyine sahip olamaz; "
                    "AI çıktısı tek başına teknik kanıt değildir."
                )
            if self.dogrulama.yontem == DogrulamaYontemi.BIRINCIL:
                raise ValueError(
                    "AI özeti 'birincil' doğrulama yöntemiyle işaretlenemez; "
                    "en fazla ikincil aktarım olabilir."
                )
        return self

    @model_validator(mode="after")
    def _guven_rubrigi(self) -> "Source":
        if self.guven == GuvenDuzeyi.YUKSEK:
            if not (
                self.dogrulama.durum == DogrulamaDurumu.DOGRULANDI
                and self.dogrulama.yontem == DogrulamaYontemi.CAPRAZ
            ):
                raise ValueError(
                    "'yuksek' güven için kaynak doğrulanmış ve çapraz kontrol edilmiş "
                    "olmalıdır (GUVEN_RUBRIGI)."
                )
        elif self.guven == GuvenDuzeyi.ORTA:
            if not (
                self.dogrulama.durum == DogrulamaDurumu.DOGRULANDI
                and self.dogrulama.yontem
                in (DogrulamaYontemi.BIRINCIL, DogrulamaYontemi.CAPRAZ)
            ):
                raise ValueError(
                    "'orta' güven için doğrulanmış birincil (veya çapraz) kaynak "
                    "gerekir (GUVEN_RUBRIGI)."
                )
        elif self.guven == GuvenDuzeyi.DUSUK:
            if self.dogrulama.durum not in (
                DogrulamaDurumu.DOGRULANDI,
                DogrulamaDurumu.INCELENIYOR,
            ):
                raise ValueError(
                    "'dusuk' güven için kaynak en az 'inceleniyor' durumunda olmalıdır "
                    "(GUVEN_RUBRIGI)."
                )
        return self

    @model_validator(mode="after")
    def _telif_izin_tutarliligi(self) -> "Source":
        cogaltma_var = self.izinler.cogaltma or self.izinler.gorsel_cogaltma
        if cogaltma_var and not self.lisans_dayanagi:
            raise ValueError(
                "Çoğaltma izni verildiğinde 'lisans_dayanagi' (lisans adı/URL) "
                "zorunludur."
            )
        if cogaltma_var and self.telif_durumu == TelifDurumu.BILINMIYOR:
            raise ValueError(
                "Telif durumu bilinmeyen bir kaynak için çoğaltma izni verilemez; "
                "önce telif durumu belirlenmelidir."
            )
        if self.telif_durumu == TelifDurumu.KAMU_MALI and not self.lisans_dayanagi:
            raise ValueError(
                "'kamu_mali' tespiti için 'lisans_dayanagi' zorunludur. "
                "Kamuya açık erişim, kamu malı anlamına gelmez."
            )
        if self.telif_durumu == TelifDurumu.ACIK_LISANS and not self.lisans_dayanagi:
            raise ValueError("'acik_lisans' için lisans adı/URL ('lisans_dayanagi') zorunludur.")
        return self

    # --- Yardımcılar --------------------------------------------------------

    def kanit_olarak_kullanilabilir_mi(self) -> bool:
        """Kaynağın teknik kanıt olarak kullanılıp kullanılamayacağını söyler.

        AI özetleri ve reddedilmiş kaynaklar kanıt olamaz.
        """
        return (
            self.tur != KaynakTuru.AI_OZET
            and self.dogrulama.durum != DogrulamaDurumu.REDDEDILDI
        )


def guven_gerekcesi(duzey: GuvenDuzeyi) -> str:
    """Bir güven düzeyinin ölçütünü döndürür (dokümantasyon/denetim için)."""
    return GUVEN_RUBRIGI[duzey]


__all__ = [
    "GUVEN_RUBRIGI",
    "Dogrulama",
    "Izinler",
    "Source",
    "guven_gerekcesi",
]
