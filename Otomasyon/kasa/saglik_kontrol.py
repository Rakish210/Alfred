"""Obsidian kasası için salt okunur sağlık kontrolü.

Kasa özyinelemeli taranır; frontmatter, günlük not kuralları, bağlantılar,
yinelenen dosya adları ve beklenmeyen konumlar denetlenir. Betik hiçbir
dosyayı değiştirmez, silmez veya oluşturmaz. Bulgular insan okunur özet ya da
``--json`` bayrağıyla UTF-8 JSON olarak yazılır.

Bağlantısız not, çözümlenmiş gelen ve giden bağlantısı olmayan nottur; kendi
kendine bağlantı sayılmaz. Yalnız `00_Gelen`, `01_Gunluk`, `02_Notlar` ve
`05_Arsiv` notları bağlantı grafiğine girer; `90_Sistem` notları yalnız
frontmatter açısından denetlenir. `90_Sistem/Sablonlar` ağacı tamamen atlanır.
Kırık bağlantılar sorun olarak raporlanır, ancak bağlantısızlık ayrı bir
listede sunulur ve sorun sayısına dahil edilmez.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterator

import yaml

IZINLI_UST_KLASORLER = frozenset(
    {"00_Gelen", "01_Gunluk", "02_Notlar", "05_Arsiv", "90_Sistem"}
)
ATLANAN_KLASORLER = frozenset({".obsidian", ".trash", "_yedek"})
BAGLANTI_IZLENEN_KLASORLER = frozenset(
    {"00_Gelen", "01_Gunluk", "02_Notlar", "05_Arsiv"}
)
SISTEM_UST_KLASOR = "90_Sistem"
SABLON_KLASOR = "Sablonlar"
SABLON_YOLU = (SISTEM_UST_KLASOR, SABLON_KLASOR)
GECERLI_TUR = frozenset(
    {"kisisel", "is", "ogrenme", "proje", "gunluk", "kaynak", "sistem"}
)
GECERLI_DURUM = frozenset({"taslak", "aktif", "tamam", "arsiv"})

BAGLANTI_DESENI = re.compile(r"\[\[([^\[\]\n]+?)\]\]")
KOD_DESENI = re.compile(r"(`+)(.+?)\1")
FENCE_DESENI = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
TARIH_DESENI = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ALAN_DESENI = r"^\s*{0}\s*:"

VARSAYILAN_KASA_WINDOWS = Path(r"C:\Alfred\AlfredObsidian")
VARSAYILAN_KASA_LINUX = Path("/srv/alfred/AlfredObsidian")

CIKIS_TEMIZ = 0
CIKIS_SORUN = 1
CIKIS_HATA = 2


class KasaHatasi(Exception):
    """Kasa yolu geçersiz olduğunda fırlatılır."""


@dataclass(frozen=True)
class Sorun:
    """Tek bir denetim bulgusunu taşır."""

    tur: str
    dosya: str
    satir: int
    mesaj: str


@dataclass
class Not:
    """Taranan bir notun frontmatter, bağlantı ve çözüm bilgisini taşır."""

    yol: Path
    goreli: str
    frontmatter: dict[str, Any] | None
    blok_satirlari: list[str]
    baglantilar: list[tuple[int, str]]
    baslik: str | None = None
    cozulen: set[str] = field(default_factory=set)


@dataclass
class DenetimSonucu:
    """Bir kasa taramasının tüm bulgularını taşır."""

    kasa: str
    not_sayisi: int
    sorunlar: list[Sorun]
    baglantisiz: list[str]

    @property
    def ozet(self) -> str:
        """Tek satırlık özet metnini döndürür."""
        return f"{self.not_sayisi} not tarandı, {len(self.sorunlar)} sorun"

    def sozluk(self) -> dict[str, Any]:
        """JSON çıktısı için sözlük üretir."""
        return {
            "kasa": self.kasa,
            "not_sayisi": self.not_sayisi,
            "sorun_sayisi": len(self.sorunlar),
            "sorunlar": [
                {
                    "tur": sorun.tur,
                    "dosya": sorun.dosya,
                    "satir": sorun.satir,
                    "mesaj": sorun.mesaj,
                }
                for sorun in self.sorunlar
            ],
            "baglantisiz": list(self.baglantisiz),
            "ozet": self.ozet,
        }


def varsayilan_kasa() -> Path:
    """Platforma göre varsayılan kasa yolunu döndürür."""
    if platform.system() == "Windows":
        return VARSAYILAN_KASA_WINDOWS
    return VARSAYILAN_KASA_LINUX


def kasa_yolu(kasa: str | Path | None) -> Path:
    """Kasa yolunu sırayla CLI, ALFRED_KASA ve platform varsayılanından seçer."""
    if kasa:
        return Path(kasa).expanduser()
    ortam = os.environ.get("ALFRED_KASA", "").strip()
    if ortam:
        return Path(ortam).expanduser()
    return varsayilan_kasa()


def _atla_klasor(parcalar: tuple[str, ...]) -> bool:
    """Göreli yol parçalarına göre klasörün atlanacağını belirtir."""
    ad = parcalar[-1]
    if ad in ATLANAN_KLASORLER or ad.startswith("."):
        return True
    return parcalar == SABLON_YOLU


def kasa_yuruyus(kasa: Path) -> Iterator[Path]:
    """Kasadaki taranacak .md dosyalarını sıralı biçimde üretir.

    ``90_Sistem/Sablonlar`` ağacı yoluna göre tamamen atlanır; şablonlar
    ``{{date}}`` gibi yer tutucular taşıdığı için frontmatter denetimine
    sokulmaz ve sayıma dahil edilmez.
    """
    for kok, klasorler, dosyalar in os.walk(kasa):
        kok_yolu = Path(kok)
        goreli = kok_yolu.relative_to(kasa).parts
        klasorler[:] = sorted(
            ad for ad in klasorler if not _atla_klasor(goreli + (ad,))
        )
        for dosya in sorted(dosyalar):
            if dosya.startswith(".") or not dosya.lower().endswith(".md"):
                continue
            yield kok_yolu / dosya


def frontmatter_ayir(
    metin: str,
) -> tuple[dict[str, Any] | None, str | None, str | None, list[str]]:
    """Dosya başındaki frontmatter bloğunu ayrıştırır.

    Dönen dörtlü: (veri, hata_turu, hata_mesaji, blok_satirlari). Blok yoksa
    ``hata_turu`` "frontmatter_yok", YAML çözümlenemezse "frontmatter_bozuk"
    olur. ``blok_satirlari`` satır numarası hesabı için tutulur.
    """
    satirlar = metin.splitlines()
    if not satirlar or satirlar[0].strip() != "---":
        return None, "frontmatter_yok", "Dosya frontmatter bloğuyla başlamıyor", []
    for indeks in range(1, len(satirlar)):
        if satirlar[indeks].strip() != "---":
            continue
        blok = satirlar[1:indeks]
        try:
            veri = yaml.safe_load("\n".join(blok))
        except yaml.YAMLError as hata:
            mesaj = f"Frontmatter çözümlenemedi: {_tek_satir(str(hata))}"
            return None, "frontmatter_bozuk", mesaj, blok
        if veri is None:
            veri = {}
        if not isinstance(veri, dict):
            return None, "frontmatter_bozuk", "Frontmatter bir sözlük olmalı", blok
        return veri, None, None, blok
    mesaj = "Frontmatter kapanışı (---) bulunamadı"
    return None, "frontmatter_bozuk", mesaj, satirlar[1:]


def _tek_satir(metin: str) -> str:
    """Çok satırlı hata metnini ilk satıra indirger."""
    return metin.splitlines()[0].strip() if metin.splitlines() else metin.strip()


def baslik_metni(deger: Any) -> str | None:
    """Başlık değerini boş olmayan metne çevirir; geçersizse None döndürür."""
    if isinstance(deger, datetime):
        return deger.date().isoformat()
    if isinstance(deger, date):
        return deger.isoformat()
    if isinstance(deger, str) and deger.strip():
        return deger.strip()
    return None


def tarih_metni(deger: Any) -> str | None:
    """Değeri YYYY-MM-DD metnine çevirir; geçersizse None döndürür."""
    if isinstance(deger, datetime):
        deger = deger.date()
    if isinstance(deger, date):
        return deger.isoformat()
    if not isinstance(deger, str):
        return None
    metin = deger.strip()
    if not TARIH_DESENI.fullmatch(metin):
        return None
    try:
        date.fromisoformat(metin)
    except ValueError:
        return None
    return metin


def _baglanti_satirlari(metin: str) -> list[str]:
    """Bağlantı araması için kod bloklarını ve satır içi kodu boşaltır."""
    satirlar = metin.splitlines()
    sonuc: list[str] = []
    fence: str | None = None
    for satir in satirlar:
        eslesme = FENCE_DESENI.match(satir)
        if fence is None and eslesme:
            fence = eslesme.group(1)[0]
            sonuc.append("")
            continue
        if fence is not None:
            if eslesme and eslesme.group(1)[0] == fence:
                fence = None
            sonuc.append("")
            continue
        sonuc.append(KOD_DESENI.sub("", satir))
    return sonuc


def baglantilari_ayikla(metin: str) -> list[tuple[int, str]]:
    """Metindeki [[...]] bağlantılarını satır numarasıyla birlikte döndürür.

    Fenced kod blokları ve satır içi kod içindeki örnek bağlantılar sayılmaz;
    Obsidian bunları bağlantı olarak yorumlamaz.
    """
    baglantilar: list[tuple[int, str]] = []
    for satir_no, satir in enumerate(_baglanti_satirlari(metin), start=1):
        for eslesme in BAGLANTI_DESENI.finditer(satir):
            baglantilar.append((satir_no, eslesme.group(1).strip()))
    return baglantilar


def _alan_satiri(not_: Not, anahtar: str | None) -> int:
    """Frontmatter alanının dosyadaki satır numarasını döndürür."""
    if anahtar is None:
        return 1
    desen = re.compile(ALAN_DESENI.format(re.escape(anahtar)))
    for indeks, satir in enumerate(not_.blok_satirlari, start=2):
        if desen.match(satir):
            return indeks
    return 1


def _sorun(tur: str, not_: Not, anahtar: str | None, mesaj: str) -> Sorun:
    """Bir nota bağlı sorun kaydı üretir."""
    satir = _alan_satiri(not_, anahtar)
    return Sorun(tur=tur, dosya=not_.goreli, satir=satir, mesaj=mesaj)


def _ust_klasor(goreli: str) -> str:
    """Göreli yolun üst klasör adını döndürür."""
    return goreli.split("/", 1)[0]


def baglanti_izlenir(goreli: str) -> bool:
    """Notun bağlantı grafiğine dahil edilip edilmeyeceğini belirtir.

    ``90_Sistem`` notları yalnız frontmatter açısından denetlenir; bağlantı
    kaynağı, bağlantısız adayı veya yinelenen ad adayı olarak sayılmaz.
    """
    return _ust_klasor(goreli) in BAGLANTI_IZLENEN_KLASORLER


def _deger_sorunu(
    not_: Not, anahtar: str, deger: Any, gecerli: frozenset[str]
) -> Sorun | None:
    """Zorunlu alanın varlığını ve izinli değerini denetler."""
    if deger is None or (isinstance(deger, str) and not deger.strip()):
        mesaj = f"Zorunlu alan eksik veya boş: {anahtar}"
        return _sorun("zorunlu_alan", not_, anahtar, mesaj)
    if not isinstance(deger, str) or deger not in gecerli:
        return _sorun("gecersiz_deger", not_, anahtar, f"Geçersiz {anahtar}: {deger!r}")
    return None


def alan_sorunlari(not_: Not) -> list[Sorun]:
    """Zorunlu frontmatter alanlarını ve değerlerini denetler."""
    veri = not_.frontmatter or {}
    sorunlar: list[Sorun] = []

    if not_.baslik is None:
        mesaj = "Zorunlu alan eksik veya boş: baslik"
        sorunlar.append(_sorun("zorunlu_alan", not_, "baslik", mesaj))

    olusturma = veri.get("olusturma")
    if olusturma is None or (isinstance(olusturma, str) and not olusturma.strip()):
        mesaj = "Zorunlu alan eksik veya boş: olusturma"
        sorunlar.append(_sorun("zorunlu_alan", not_, "olusturma", mesaj))
    elif tarih_metni(olusturma) is None:
        mesaj = "olusturma YYYY-MM-DD biçiminde olmalı"
        sorunlar.append(_sorun("gecersiz_deger", not_, "olusturma", mesaj))

    for anahtar, gecerli in (("tur", GECERLI_TUR), ("durum", GECERLI_DURUM)):
        sorun = _deger_sorunu(not_, anahtar, veri.get(anahtar), gecerli)
        if sorun is not None:
            sorunlar.append(sorun)

    etiketler = veri.get("etiketler")
    if etiketler is None:
        mesaj = "Zorunlu alan eksik veya boş: etiketler"
        sorunlar.append(_sorun("zorunlu_alan", not_, "etiketler", mesaj))
    elif not isinstance(etiketler, list):
        mesaj = "etiketler bir liste olmalı"
        sorunlar.append(_sorun("gecersiz_deger", not_, "etiketler", mesaj))

    return sorunlar


def gunluk_sorunlari(not_: Not) -> list[Sorun]:
    """01_Gunluk altındaki notlarda ad, tur ve başlık uyumunu denetler."""
    if not_.goreli.split("/", 1)[0] != "01_Gunluk":
        return []
    sorunlar: list[Sorun] = []
    gunluk_tarih = tarih_metni(not_.yol.stem)
    if gunluk_tarih is None:
        mesaj = f"Günlük dosya adı YYYY-MM-DD.md olmalı: {not_.yol.name}"
        sorunlar.append(_sorun("gunluk_uyusmazligi", not_, None, mesaj))
    if not_.frontmatter is None:
        return sorunlar
    if not_.frontmatter.get("tur") != "gunluk":
        mesaj = "Günlük notta tur=gunluk olmalı"
        sorunlar.append(_sorun("gunluk_uyusmazligi", not_, "tur", mesaj))
    if gunluk_tarih is not None and not_.baslik != gunluk_tarih:
        mesaj = f"Günlük başlığı dosya adıyla aynı olmalı: {gunluk_tarih}"
        sorunlar.append(_sorun("gunluk_uyusmazligi", not_, "baslik", mesaj))
    return sorunlar


def konum_sorunlari(not_: Not) -> list[Sorun]:
    """Notun izin verilen üst klasörlerden birinde olup olmadığını denetler."""
    parcalar = Path(not_.goreli).parts
    if parcalar and parcalar[0] in IZINLI_UST_KLASORLER:
        return []
    mesaj = f"Not izin verilen üst klasörün dışında: {not_.goreli}"
    return [_sorun("beklenmeyen_konum", not_, None, mesaj)]


def not_olustur(yol: Path, kasa: Path, sorunlar: list[Sorun]) -> Not | None:
    """Bir dosyayı okuyup Not nesnesine dönüştürür; okunamazsa None döndürür."""
    goreli = yol.relative_to(kasa).as_posix()
    try:
        metin = yol.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as hata:
        mesaj = f"Dosya okunamadı: {_tek_satir(str(hata))}"
        sorunlar.append(Sorun("okuma_hatasi", goreli, 1, mesaj))
        return None

    veri, hata_turu, hata_mesaji, blok = frontmatter_ayir(metin)
    izlenir = baglanti_izlenir(goreli)
    not_ = Not(
        yol=yol,
        goreli=goreli,
        frontmatter=veri,
        blok_satirlari=blok,
        baglantilar=baglantilari_ayikla(metin) if izlenir else [],
        baslik=baslik_metni((veri or {}).get("baslik")),
    )
    sorunlar.extend(konum_sorunlari(not_))
    if hata_turu is not None:
        sorunlar.append(Sorun(hata_turu, goreli, 1, hata_mesaji or hata_turu))
    else:
        sorunlar.extend(alan_sorunlari(not_))
    sorunlar.extend(gunluk_sorunlari(not_))
    return not_


def baglanti_hedefi(ham: str) -> str | None:
    """[[hedef|takma ad#başlık]] metninden çözülecek hedefi çıkarır."""
    parca = ham.replace("\\|", "|").split("|", 1)[0].strip()
    hedef = parca.split("#", 1)[0].strip()
    if not hedef:
        return None
    if hedef.casefold().endswith(".md"):
        hedef = hedef[:-3].strip()
    return hedef or None


def _cozum_adaylari(hedef: str) -> set[str]:
    """Hedefin dosya adı eşleşmesi için olası anahtarlarını döndürür."""
    return {hedef.casefold(), hedef.rsplit("/", 1)[-1].casefold()}


def cozumle(
    hedef: str, ad_index: dict[str, set[str]], baslik_index: dict[str, set[str]]
) -> set[str]:
    """Bağlantı hedefini dosya adı veya başlık üzerinden çözer."""
    sonuc: set[str] = set()
    for aday in _cozum_adaylari(hedef):
        sonuc |= ad_index.get(aday, set())
    sonuc |= baslik_index.get(hedef.casefold(), set())
    return sonuc


def indeksleri_kur(
    notlar: list[Not],
) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Dosya adı ve başlık çözüm indekslerini kurar."""
    ad_index: dict[str, set[str]] = {}
    baslik_index: dict[str, set[str]] = {}
    for not_ in notlar:
        ad_index.setdefault(not_.yol.stem.casefold(), set()).add(not_.goreli)
        if not_.baslik:
            baslik_index.setdefault(not_.baslik.casefold(), set()).add(not_.goreli)
    return ad_index, baslik_index


def baglanti_sorunlari(
    not_: Not, ad_index: dict[str, set[str]], baslik_index: dict[str, set[str]]
) -> list[Sorun]:
    """Bir notun bağlantılarını çözer, kırık olanları döndürür."""
    sorunlar: list[Sorun] = []
    for satir, ham in not_.baglantilar:
        hedef = baglanti_hedefi(ham)
        if hedef is None:
            continue
        hedefler = cozumle(hedef, ad_index, baslik_index)
        if not hedefler:
            mesaj = f"Kırık bağlantı: [[{ham}]]"
            sorunlar.append(Sorun("kirik_baglanti", not_.goreli, satir, mesaj))
            continue
        not_.cozulen.update(
            hedef_yol for hedef_yol in hedefler if hedef_yol != not_.goreli
        )
    return sorunlar


def yinelenen_sorunlari(notlar: list[Not]) -> list[Sorun]:
    """Aynı dosya adını (casefold) taşıyan izlenen notları sorun olarak döndürür."""
    gruplar: dict[str, list[Not]] = {}
    for not_ in notlar:
        if baglanti_izlenir(not_.goreli):
            gruplar.setdefault(not_.yol.name.casefold(), []).append(not_)
    sorunlar: list[Sorun] = []
    for grup in gruplar.values():
        if len(grup) < 2:
            continue
        yerler = ", ".join(sorted(not_.goreli for not_ in grup))
        for not_ in grup:
            mesaj = f"Yinelenen dosya adı '{not_.yol.name}' ({len(grup)} yer: {yerler})"
            sorunlar.append(Sorun("yinelenen_ad", not_.goreli, 1, mesaj))
    return sorunlar


def baglantisizlari_bul(notlar: list[Not]) -> list[str]:
    """İzlenen klasörlerde gelen ve giden bağlantısı olmayan notları döndürür."""
    izlenen = [not_ for not_ in notlar if baglanti_izlenir(not_.goreli)]
    gelen: set[str] = set()
    for not_ in izlenen:
        gelen |= not_.cozulen
    return sorted(
        not_.goreli
        for not_ in izlenen
        if not not_.cozulen and not_.goreli not in gelen
    )


def denetle(kasa: Path) -> DenetimSonucu:
    """Kasayı salt okunur biçimde tarar ve tüm bulguları döndürür."""
    if not kasa.is_dir():
        raise KasaHatasi(f"Kasa bulunamadı veya klasör değil: {kasa}")

    notlar: list[Not] = []
    sorunlar: list[Sorun] = []
    for yol in kasa_yuruyus(kasa):
        not_ = not_olustur(yol, kasa, sorunlar)
        if not_ is not None:
            notlar.append(not_)

    sorunlar.extend(yinelenen_sorunlari(notlar))
    ad_index, baslik_index = indeksleri_kur(notlar)
    for not_ in notlar:
        if not baglanti_izlenir(not_.goreli):
            continue
        sorunlar.extend(baglanti_sorunlari(not_, ad_index, baslik_index))
    sorunlar.sort(key=lambda sorun: (sorun.tur, sorun.dosya, sorun.satir, sorun.mesaj))
    return DenetimSonucu(
        kasa=str(kasa),
        not_sayisi=len(notlar),
        sorunlar=sorunlar,
        baglantisiz=baglantisizlari_bul(notlar),
    )


def _tur_gruplari(sorunlar: list[Sorun]) -> dict[str, list[Sorun]]:
    """Sorunları tür adına göre gruplar."""
    gruplar: dict[str, list[Sorun]] = {}
    for sorun in sorunlar:
        gruplar.setdefault(sorun.tur, []).append(sorun)
    return gruplar


def rapor_metni(sonuc: DenetimSonucu) -> str:
    """İnsan okunur rapor metnini üretir; özet her zaman son satırdır."""
    satirlar = [f"Kasa: {sonuc.kasa}", f"Not: {sonuc.not_sayisi}", ""]
    if sonuc.sorunlar:
        satirlar.append(f"Sorunlar ({len(sonuc.sorunlar)}):")
        for tur, grup in _tur_gruplari(sonuc.sorunlar).items():
            satirlar.append(f"  {tur} ({len(grup)})")
            for sorun in grup:
                satirlar.append(f"    {sorun.dosya}:{sorun.satir}: {sorun.mesaj}")
    else:
        satirlar.append("Sorun bulunmadı.")
    if sonuc.baglantisiz:
        satirlar.extend(["", f"Bağlantısız notlar ({len(sonuc.baglantisiz)}):"])
        satirlar.extend(f"  {goreli}" for goreli in sonuc.baglantisiz)
    satirlar.extend(["", sonuc.ozet])
    return "\n".join(satirlar)


def json_metni(sonuc: DenetimSonucu) -> str:
    """Denetim sonucunu UTF-8 JSON metnine çevirir."""
    return json.dumps(sonuc.sozluk(), ensure_ascii=False, indent=2)


def argumanlari_ayristir(argv: list[str] | None = None) -> argparse.Namespace:
    """Komut satırı argümanlarını okur."""
    ayristirici = argparse.ArgumentParser(
        description="Read-only health check for an Obsidian vault."
    )
    ayristirici.add_argument(
        "--kasa",
        metavar="PATH",
        default=None,
        help="Vault root (overrides ALFRED_KASA and the platform default).",
    )
    ayristirici.add_argument(
        "--json",
        action="store_true",
        help="Print the report as UTF-8 JSON.",
    )
    return ayristirici.parse_args(argv)


def _stdout_utf8() -> None:
    """Standart çıktıyı UTF-8'e ayarlar."""
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass


def main(argv: list[str] | None = None) -> int:
    """Betiği çalıştırır; 0 temiz, 1 sorunlu, 2 çalıştırma hatası döndürür."""
    _stdout_utf8()
    argumanlar = argumanlari_ayristir(argv)
    kasa = kasa_yolu(argumanlar.kasa)
    try:
        sonuc = denetle(kasa)
    except KasaHatasi as hata:
        print(f"Hata: {hata}", file=sys.stderr)
        return CIKIS_HATA
    except Exception as hata:  # Beklenmeyen hata da çalıştırma hatası sayılır.
        print(f"Hata: {hata}", file=sys.stderr)
        return CIKIS_HATA
    print(json_metni(sonuc) if argumanlar.json else rapor_metni(sonuc))
    return CIKIS_SORUN if sonuc.sorunlar else CIKIS_TEMIZ


if __name__ == "__main__":
    sys.exit(main())
