"""Kitap (Book) modeli.

Mevcut ``books/_template/book.yaml`` alanlarıyla **birebir** uyumludur.
Ek kurallar şablonu bozmaz; yalnızca tutarsız künyeleri yakalar:

* ``dokuman_no`` ile ``id`` aynı olmalıdır.
* Modül listesi sıralı ve tekildir (00, 01, 02 …).
* Revizyonlar R0'dan başlar, boşluksuz artar ve ``surum`` son revizyondur.
* Onay sırası atlanamaz: ana hat → teknik → yayın.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated

from pydantic import BeforeValidator, Field, model_validator

from .base import TBModel, BosMetin, BosTarih, yinelenenler
from .enums import Dil, Gizlilik, HedefKitle, SayfaDuzeni
from .ids import BookId, ModulDosyaAdi, RevizyonKodu

_GIZLILIK_ESLEME = {
    "dahili": Gizlilik.DAHILI,
    "müşteri": Gizlilik.MUSTERI,
    "musteri": Gizlilik.MUSTERI,
    "genel": Gizlilik.GENEL,
}


def _gizlilik_normalle(deger: object) -> object:
    """Şablondaki "Dahili" / "Müşteri" yazımını enum değerine çevirir."""
    if isinstance(deger, str):
        anahtar = deger.strip().lower()
        return _GIZLILIK_ESLEME.get(anahtar, anahtar)
    return deger


GizlilikAlani = Annotated[Gizlilik, BeforeValidator(_gizlilik_normalle)]


class Onay(TBModel):
    """Tek bir onay kaydı. Kişi ve tarih birlikte dolu veya birlikte boştur."""

    kisi: BosMetin = None
    tarih: BosTarih = None
    notu: BosMetin = Field(default=None, alias="not")

    @model_validator(mode="after")
    def _kisi_tarih_birlikte(self) -> "Onay":
        if bool(self.kisi) != (self.tarih is not None):
            raise ValueError(
                "Onayda 'kisi' ve 'tarih' birlikte dolu veya birlikte boş olmalıdır."
            )
        return self

    def verildi_mi(self) -> bool:
        return bool(self.kisi) and self.tarih is not None


class Onaylar(TBModel):
    """Kitap düzeyindeki üç onay kapısı."""

    ana_hat: Onay = Field(default_factory=Onay)
    teknik: Onay = Field(default_factory=Onay)
    yayin: Onay = Field(default_factory=Onay)

    @model_validator(mode="after")
    def _sira_atlanamaz(self) -> "Onaylar":
        if self.teknik.verildi_mi() and not self.ana_hat.verildi_mi():
            raise ValueError("Teknik onay verilemez: önce ana hat onayı gerekir.")
        if self.yayin.verildi_mi() and not self.teknik.verildi_mi():
            raise ValueError("Yayın onayı verilemez: önce teknik onay gerekir.")
        return self


class Revizyon(TBModel):
    """Kitabın bir revizyon kaydı."""

    rev: RevizyonKodu
    tarih: date
    aciklama: str = Field(min_length=3, max_length=300)
    degisen_moduller: list[ModulDosyaAdi] = Field(default_factory=list)


class Book(TBModel):
    """Kitap künyesi (`book.yaml`)."""

    id: BookId
    baslik: str = Field(min_length=3, max_length=200)
    alt_baslik: BosMetin = None
    surum: RevizyonKodu
    tarih: date
    dil: Dil = Dil.TR
    hedef_kitle: list[HedefKitle] = Field(min_length=1)
    sayfa_duzeni: SayfaDuzeni = SayfaDuzeni.A4_DIKEY
    font_govde: str = Field(min_length=1, max_length=100)
    font_baslik: str = Field(min_length=1, max_length=100)
    kurum: str = Field(min_length=2, max_length=150)
    dokuman_no: str = Field(min_length=3, max_length=40)
    gizlilik: GizlilikAlani = Gizlilik.DAHILI
    moduller: list[ModulDosyaAdi] = Field(min_length=1)
    onaylar: Onaylar = Field(default_factory=Onaylar)
    revizyonlar: list[Revizyon] = Field(min_length=1)

    @model_validator(mode="after")
    def _dokuman_no_kimlikle_ayni(self) -> "Book":
        if self.dokuman_no != self.id:
            raise ValueError(
                f"'dokuman_no' ({self.dokuman_no}) ile 'id' ({self.id}) aynı olmalıdır."
            )
        return self

    @model_validator(mode="after")
    def _hedef_kitle_tekil(self) -> "Book":
        degerler = [k.value for k in self.hedef_kitle]
        if len(set(degerler)) != len(degerler):
            raise ValueError(f"Hedef kitle yineleniyor: {yinelenenler(degerler)}")
        return self

    @model_validator(mode="after")
    def _modul_listesi_tutarli(self) -> "Book":
        tekrar = yinelenenler(list(self.moduller))
        if tekrar:
            raise ValueError(f"Modül listesinde yinelenen dosya var: {tekrar}")

        numaralar = [int(ad[:2]) for ad in self.moduller]
        if numaralar[0] != 0:
            raise ValueError("Modül listesi '00-' ön ekiyle başlamalıdır.")
        for onceki, mevcut in zip(numaralar, numaralar[1:]):
            if mevcut <= onceki:
                raise ValueError(
                    "Modül sıra numaraları artan olmalıdır "
                    f"(00, 01, 02 …). Sorun: {onceki:02d} → {mevcut:02d}"
                )
        return self

    @model_validator(mode="after")
    def _revizyon_zinciri(self) -> "Book":
        kodlar = [r.rev for r in self.revizyonlar]
        beklenen = [f"R{i}" for i in range(len(kodlar))]
        if kodlar != beklenen:
            raise ValueError(
                f"Revizyonlar R0'dan başlayıp boşluksuz artmalıdır. "
                f"Beklenen: {beklenen}, verilen: {kodlar}"
            )

        tarihler = [r.tarih for r in self.revizyonlar]
        if tarihler != sorted(tarihler):
            raise ValueError("Revizyon tarihleri geriye gitmemelidir.")

        if self.surum != kodlar[-1]:
            raise ValueError(
                f"'surum' ({self.surum}) son revizyon ({kodlar[-1]}) ile aynı olmalıdır."
            )

        modul_kumesi = set(self.moduller)
        for revizyon in self.revizyonlar:
            bilinmeyen = [m for m in revizyon.degisen_moduller if m not in modul_kumesi]
            if bilinmeyen:
                raise ValueError(
                    f"{revizyon.rev} revizyonunda tanımsız modül(ler) var: {bilinmeyen}"
                )
        return self

    @model_validator(mode="after")
    def _yayin_durumu_tutarli(self) -> "Book":
        if self.surum != "R0" and not self.onaylar.yayin.verildi_mi():
            raise ValueError(
                f"'{self.surum}' yayın sürümü için yayın onayı zorunludur "
                "(R0 yalnızca taslaktır)."
            )
        if self.surum == "R0" and self.onaylar.yayin.verildi_mi():
            raise ValueError("Yayın onayı verilmiş kitap R0 (taslak) sürümünde olamaz.")
        return self

    def yayina_hazir_mi(self) -> bool:
        """Yayın kapısının açık olup olmadığını söyler."""
        return (
            self.onaylar.ana_hat.verildi_mi()
            and self.onaylar.teknik.verildi_mi()
            and self.onaylar.yayin.verildi_mi()
            and self.surum != "R0"
        )


__all__ = ["Book", "Onay", "Onaylar", "Revizyon"]
