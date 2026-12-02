"""Ortak Pydantic tabanı ve doğrulama yardımcıları.

Bu modül bilinçli olarak **hiçbir modele** bağımlı değildir; yalnızca
yeniden kullanılabilir tipleri ve normalizasyon kurallarını tanımlar.

Temel kararlar
--------------
* ``extra="forbid"``: YAML'da yazım hatası sessizce yutulmaz.
* ``validate_assignment=True``: atama anında da kurallar çalışır (değişmez
  modeller hariç).
* Boş metin (``""``) isteğe bağlı alanlarda ``None`` sayılır; mevcut
  şablonlardaki ``{ kisi: "", tarih: "" }`` kalıbıyla uyum için.
* İçerik hash'i NFKC normalizasyonu + boşluk sadeleştirmesi üzerinden
  hesaplanır. **Büyük/küçük harf katlanmaz**: Türkçe I/ı katlaması
  bağlama duyarlıdır ve yanlış eşleşmelere yol açar.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import date
from pathlib import PurePosixPath
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict


class TBModel(BaseModel):
    """Yazılabilir (yazar tarafından düzenlenen) model tabanı."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
        populate_by_name=True,
    )


class TBFrozen(BaseModel):
    """Değişmez model tabanı.

    Teknik iddialar ve sürüm geçmişi gibi kayıtlar oluşturulduktan sonra
    yerinde değiştirilemez; değişiklik yeni bir nesne üretir. Böylece
    kimlik ile sürüm geçmişi birbirine karışmaz.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        frozen=True,
        populate_by_name=True,
    )


def _bosu_none_yap(deger: object) -> object:
    """``""`` / boşluk metnini ``None`` yapar; diğer değerlere dokunmaz."""
    if isinstance(deger, str) and not deger.strip():
        return None
    return deger


#: Boş metin ``None`` kabul edilen isteğe bağlı metin alanı.
BosMetin = Annotated[str | None, BeforeValidator(_bosu_none_yap)]

#: Boş metin ``None`` kabul edilen isteğe bağlı tarih alanı.
BosTarih = Annotated[date | None, BeforeValidator(_bosu_none_yap)]


def normalize_metin(metin: str) -> str:
    """Hash öncesi metni kararlı hale getirir.

    * Unicode NFKC (birleşik/ayrık işaret farkını giderir)
    * Tüm boşluk dizileri tek boşluğa indirilir, baş/son boşluk atılır
    * Harf büyüklüğü **değiştirilmez** (Türkçe I/ı sorunu)
    """
    return " ".join(unicodedata.normalize("NFKC", metin).split())


def metin_hash(metin: str) -> str:
    """Bir iddia metninin içerik hash'ini (SHA-256, hex) döndürür."""
    return hashlib.sha256(normalize_metin(metin).encode("utf-8")).hexdigest()


def guvenli_goreli_yol(deger: str) -> str:
    """Göreli dosya yolunu doğrular ve POSIX biçimine çevirir.

    Reddedilen durumlar: mutlak yol, sürücü harfi (``C:``), UNC yolu,
    ``..`` bileşeni, Windows alternatif veri akışı (``:``) ve boş yol.

    Bu kontrol **sözdizimidir**. Dosyanın gerçekten ``sources/`` altında
    kaldığının kanıtı intake aşamasında (``intake.source_files``) yapılır;
    iki katman birlikte çalışır.
    """
    metin = (deger or "").strip().replace("\\", "/")
    if not metin:
        raise ValueError("Dosya yolu boş olamaz.")

    if re.match(r"^[A-Za-z]:", metin):
        raise ValueError("Dosya yolu sürücü harfi içeremez; göreli olmalıdır.")
    if metin.startswith("//"):
        raise ValueError("UNC/ağ yolu kabul edilmez; göreli yol verilmelidir.")
    if ":" in metin:
        raise ValueError("Dosya yolu ':' içeremez (sürücü/akış ayırıcı yasak).")

    yol = PurePosixPath(metin)
    if yol.is_absolute():
        raise ValueError("Dosya yolu mutlak olamaz; göreli olmalıdır.")
    if any(parca in (".", "..") for parca in yol.parts):
        raise ValueError("Dosya yolu '..' içeremez; kök klasör dışına çıkamaz.")

    return yol.as_posix()


#: Sözdizimsel olarak güvenli göreli yol.
GoreliYol = Annotated[str, AfterValidator(guvenli_goreli_yol)]


def sayisal_veya_metin(deger: object) -> Any:
    """Sayfa numarası gibi alanlarda ``45`` → ``"45"`` dönüşümü yapar."""
    if deger is None:
        return None
    if isinstance(deger, bool):  # bool, int alt sınıfıdır; ayır
        raise ValueError("Sayfa numarası mantıksal değer olamaz.")
    if isinstance(deger, int):
        return str(deger)
    if isinstance(deger, str):
        temiz = deger.strip()
        return temiz or None
    return deger


def tekil_mi(degerler: list[str]) -> bool:
    """Listede yinelenen değer olup olmadığını söyler."""
    return len(set(degerler)) == len(degerler)


def yinelenenler(degerler: list[str]) -> list[str]:
    """Yinelenen değerleri (tekilleştirilmiş, sıralı) döndürür."""
    gorulen: set[str] = set()
    tekrar: set[str] = set()
    for deger in degerler:
        if deger in gorulen:
            tekrar.add(deger)
        gorulen.add(deger)
    return sorted(tekrar)
