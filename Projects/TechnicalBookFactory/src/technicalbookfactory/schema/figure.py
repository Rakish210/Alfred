"""Teknik görsel (Figure) modeli ve şema spesifikasyonu.

İki sınıf kesin olarak ayrılır
------------------------------
* **Şematik** (``sema``): bağlantı, akış ve ölçü taşır; **kanıttır**.
  Yalnızca kod veya CAD çıktısı olabilir (``kod`` / ``cad``). AI üretimi
  kabul edilmez.
* **İllüstrasyon** (``illustrasyon``): kavramı görselleştirir; **kanıt
  değildir**. Yalnızca AI üretimi olabilir; ölçü ve teknik iddia taşıyamaz,
  üretim kaydı (model, prompt, seed) zorunludur.

Böylece "AI'nın çizdiği diyagram yanlış bağlantı gösteriyor" riski yapısal
olarak ortadan kalkar: AI çıktısı hiçbir zaman bağlantı/ölçü kaynağı olamaz.
"""

from __future__ import annotations

from datetime import date

from pydantic import Field, field_validator, model_validator

from .base import TBModel, BosMetin, yinelenenler
from .enums import AkisYonu, DugumTuru, FigureTipi, FigureUretimi, KenarTuru
from .ids import DugumEtiketi, FigureId, ModuleId, SourceId

#: Ölçülerde kullanılabilecek birimler. `glossary/units.yaml` ile hizalıdır;
#: bu liste onun şema tarafındaki aynasıdır (bkz. docs/schema-modeli.md).
OLCU_BIRIMLERI: frozenset[str] = frozenset(
    {
        "mm", "cm", "m", "inç", "µm",
        "bar", "mbar", "Pa", "kPa", "MPa",
        "m3/h", "m3/s", "L/s", "L/dk",
        "kg", "g", "t",
        "N", "N·m", "kW", "W",
        "V", "A", "Hz", "rpm",
        "°C", "K", "%", "dB",
    }
)

#: Geçerli (tür, üretim) çiftleri. Bu matrisin dışındaki her kombinasyon reddedilir.
IZINLI_KOMBINASYONLAR: frozenset[tuple[FigureTipi, FigureUretimi]] = frozenset(
    {
        (FigureTipi.SEMA, FigureUretimi.KOD),
        (FigureTipi.SEMA, FigureUretimi.CAD),
        (FigureTipi.ILLUSTRASYON, FigureUretimi.AI),
        (FigureTipi.FOTOGRAF, FigureUretimi.SAHA),
        (FigureTipi.GRAFIK, FigureUretimi.VERI),
        (FigureTipi.GRAFIK, FigureUretimi.KOD),
        (FigureTipi.TABLO, FigureUretimi.KOD),
        (FigureTipi.TABLO, FigureUretimi.VERI),
    }
)


class Dugum(TBModel):
    """Şema üzerindeki bir bileşen (pompa, vana, tank...)."""

    id: DugumEtiketi
    etiket: str = Field(min_length=2, max_length=60)
    tur: DugumTuru = DugumTuru.DIGER
    konum: tuple[float, float] | None = None


class Kenar(TBModel):
    """İki düğüm arasındaki bağlantı ve akış yönü."""

    kaynak: DugumEtiketi
    hedef: DugumEtiketi
    yon: AkisYonu = AkisYonu.ILERI
    tur: KenarTuru = KenarTuru.BORU
    geri_donus: bool = False


class Olcu(TBModel):
    """Şema üzerindeki ölçü. Birim zorunludur ve sözlükte olmalıdır."""

    deger: float
    birim: str = Field(min_length=1, max_length=12)
    hedef: BosMetin = None
    tolerans: BosMetin = None

    @field_validator("birim")
    @classmethod
    def _birim_sozlukte_mi(cls, deger: str) -> str:
        if deger not in OLCU_BIRIMLERI:
            raise ValueError(
                f"'{deger}' birimi kabul edilen birimler arasında değil. "
                f"İzinli birimler: {', '.join(sorted(OLCU_BIRIMLERI))}"
            )
        return deger


class FigureSpec(TBModel):
    """Şematik görselin makine-okunur tanımı (tek doğruluk kaynağı)."""

    dugumler: list[Dugum] = Field(min_length=1)
    kenarlar: list[Kenar] = Field(default_factory=list)
    olculer: list[Olcu] = Field(default_factory=list)

    @model_validator(mode="after")
    def _yapisal_tutarlilik(self) -> "FigureSpec":
        dugum_idleri = [d.id for d in self.dugumler]
        if len(set(dugum_idleri)) != len(dugum_idleri):
            raise ValueError(f"Düğüm ID'leri tekil olmalıdır: {yinelenenler(dugum_idleri)}")

        etiketler = [d.etiket for d in self.dugumler]
        if len(set(etiketler)) != len(etiketler):
            raise ValueError(f"Düğüm etiketleri tekil olmalıdır: {yinelenenler(etiketler)}")

        idset = set(dugum_idleri)
        for kenar in self.kenarlar:
            if kenar.kaynak not in idset:
                raise ValueError(f"Kenar başlangıcı tanımsız düğüm: {kenar.kaynak}")
            if kenar.hedef not in idset:
                raise ValueError(f"Kenar hedefi tanımsız düğüm: {kenar.hedef}")
            if kenar.kaynak == kenar.hedef:
                raise ValueError(f"Düğüm kendisine bağlanamaz: {kenar.kaynak}")

        dongu = self._dongu_bul()
        if dongu:
            raise ValueError(
                "Akış yönünde döngü tespit edildi: "
                + " → ".join(dongu)
                + ". Meşru geri dönüşler için kenarı 'geri_donus: true' yapın."
            )
        return self

    def _dongu_bul(self) -> list[str]:
        """İleri yönlü kenarlarda döngü varsa döngüye katılan düğümleri döndürür."""
        dugumler = [d.id for d in self.dugumler]
        komsu: dict[str, list[str]] = {d: [] for d in dugumler}
        derece: dict[str, int] = {d: 0 for d in dugumler}

        for kenar in self.kenarlar:
            if kenar.geri_donus or kenar.yon == AkisYonu.GERI:
                continue
            komsu[kenar.kaynak].append(kenar.hedef)
            derece[kenar.hedef] += 1

        kuyruk = [d for d in dugumler if derece[d] == 0]
        islenen = 0
        while kuyruk:
            dugum = kuyruk.pop()
            islenen += 1
            for hedef in komsu[dugum]:
                derece[hedef] -= 1
                if derece[hedef] == 0:
                    kuyruk.append(hedef)

        if islenen == len(dugumler):
            return []
        return [d for d in dugumler if derece[d] > 0]


class AIUretim(TBModel):
    """AI ile üretilmiş görselin köken kaydı (yeniden üretilebilirlik için)."""

    model: str = Field(min_length=2, max_length=100)
    prompt: str = Field(min_length=10, max_length=2000)
    seed: int | None = None
    tarih: date
    arac: BosMetin = None


class Figure(TBModel):
    """Kitap içindeki tek bir görsel öğe."""

    id: FigureId
    modul_id: ModuleId
    tip: FigureTipi
    uretim: FigureUretimi
    dosya: str = Field(min_length=3, max_length=200, description="Göreli dosya yolu.")
    aciklama: str = Field(
        min_length=5,
        max_length=300,
        description="Şekil altı yazısı. Boş bırakılamaz (QA Q04).",
    )
    kaynaklar: list[SourceId] = Field(default_factory=list)
    teknik_iddia_tasir: bool = False
    olcu_var: bool = False
    spec: FigureSpec | None = None
    ai_uretim: AIUretim | None = None
    en_mm: float | None = Field(default=None, gt=0, le=210)
    boy_mm: float | None = Field(default=None, gt=0, le=297)
    dpi: int | None = Field(default=None, ge=72, le=1200)
    vektor: bool | None = None

    @field_validator("dosya")
    @classmethod
    def _guvenli_yol(cls, deger: str) -> str:
        from .base import guvenli_goreli_yol

        return guvenli_goreli_yol(deger)

    @model_validator(mode="after")
    def _kombinasyon_gecerli(self) -> "Figure":
        if (self.tip, self.uretim) not in IZINLI_KOMBINASYONLAR:
            izinli = sorted(
                f"{tip.value}+{uretim.value}"
                for tip, uretim in IZINLI_KOMBINASYONLAR
                if tip == self.tip
            )
            raise ValueError(
                f"'{self.tip.value}' türü '{self.uretim.value}' üretimiyle kullanılamaz. "
                f"Bu tür için izinli üretimler: {', '.join(izinli) or 'yok'}"
            )
        return self

    @model_validator(mode="after")
    def _tip_kurallari(self) -> "Figure":
        if self.tip == FigureTipi.ILLUSTRASYON:
            if self.teknik_iddia_tasir:
                raise ValueError(
                    "İllüstrasyon teknik iddia taşıyamaz; kanıt gerekiyorsa şematik "
                    "(sema) kullanılmalıdır."
                )
            if self.olcu_var:
                raise ValueError("İllüstrasyon ölçü taşıyamaz; ölçü için şematik kullanılmalıdır.")
            if self.ai_uretim is None:
                raise ValueError("İllüstrasyonlar için 'ai_uretim' köken kaydı zorunludur.")

        if self.tip == FigureTipi.SEMA:
            if self.spec is None:
                raise ValueError("Şematik görsellerde makine-okunur 'spec' zorunludur.")
            if self.ai_uretim is not None:
                raise ValueError("Şematik görseller AI ile üretilemez.")
            if self.olcu_var and not self.spec.olculer:
                raise ValueError(
                    "'olcu_var' işaretli şemada en az bir ölçü tanımlanmalıdır."
                )

        if self.uretim == FigureUretimi.AI and self.ai_uretim is None:
            raise ValueError("AI üretiminde 'ai_uretim' köken kaydı zorunludur.")

        if self.tip == FigureTipi.FOTOGRAF and self.teknik_iddia_tasir and not self.kaynaklar:
            raise ValueError(
                "Kanıt olarak kullanılan fotoğrafta en az bir kaynak belirtilmelidir."
            )
        return self

    @model_validator(mode="after")
    def _baski_cozunurlugu(self) -> "Figure":
        if self.dpi is not None and self.vektor is False and self.dpi < 300:
            raise ValueError(
                f"Raster görsellerde baskı çözünürlüğü en az 300 dpi olmalıdır "
                f"(verilen: {self.dpi})."
            )
        return self


__all__ = [
    "AIUretim",
    "Dugum",
    "Figure",
    "FigureSpec",
    "IZINLI_KOMBINASYONLAR",
    "Kenar",
    "OLCU_BIRIMLERI",
    "Olcu",
]
