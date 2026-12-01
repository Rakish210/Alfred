"""Teknik eğitim kitapçığı veri modeli.

Katmanlar
---------
* ``base``     : ortak Pydantic tabanı, hash ve yol yardımcıları
* ``ids``      : tüm ID biçimleri (tek merkez)
* ``enums``    : kararlı enum değerleri
* ``source``   : kaynak künyesi, izinler, güven rubriği
* ``citation`` : kaynak atfı
* ``claim``    : teknik iddia, sürüm geçmişi, insan incelemesi
* ``figure``   : şematik/illüstrasyon ayrımı ve şema spesifikasyonu
* ``module``   : modül üst verisi
* ``book``     : kitap künyesi, onaylar, revizyonlar
* ``yaml_io``  : YAML/frontmatter okuma (şema bilmez)
* ``loader``   : okuma + model doğrulama
* ``registry`` : kaynak kaydı ve izlenebilirlik denetimi
"""

from __future__ import annotations

from . import enums
from .base import (
    BosMetin,
    BosTarih,
    GoreliYol,
    TBFrozen,
    TBModel,
    guvenli_goreli_yol,
    metin_hash,
    normalize_metin,
)
from .book import Book, Onay, Onaylar, Revizyon
from .citation import Citation
from .claim import AtifsizIfadeAdayi, ClaimGecmisi, TechnicalClaim, Tespit
from .figure import (
    OLCU_BIRIMLERI,
    IZINLI_KOMBINASYONLAR,
    AIUretim,
    Dugum,
    Figure,
    FigureSpec,
    Kenar,
    Olcu,
)
from .ids import (
    AdayId,
    BookId,
    ClaimId,
    FigureId,
    ModuleId,
    SourceId,
)
from .loader import (
    SemaYuklemeHatasi,
    YukluModul,
    load_book,
    load_book_bundle,
    load_module,
    load_source,
    load_sources,
)
from .module import Module, ModulOnay
from .registry import (
    IzlenebilirlikSorunu,
    KaynakYokHatasi,
    SourceRegistry,
    izlenebilirlik_sorunlari,
)
from .source import GUVEN_RUBRIGI, Dogrulama, Izinler, Source, guven_gerekcesi
from .yaml_io import read_markdown_frontmatter, read_yaml_file

__all__ = [
    "AIUretim",
    "AdayId",
    "AtifsizIfadeAdayi",
    "Book",
    "BookId",
    "BosMetin",
    "BosTarih",
    "Citation",
    "ClaimGecmisi",
    "ClaimId",
    "Dogrulama",
    "Dugum",
    "Figure",
    "FigureId",
    "FigureSpec",
    "GUVEN_RUBRIGI",
    "GoreliYol",
    "IZINLI_KOMBINASYONLAR",
    "IzlenebilirlikSorunu",
    "Izinler",
    "KaynakYokHatasi",
    "Kenar",
    "ModulOnay",
    "Module",
    "ModuleId",
    "OLCU_BIRIMLERI",
    "Olcu",
    "Onay",
    "Onaylar",
    "Revizyon",
    "SemaYuklemeHatasi",
    "Source",
    "SourceId",
    "SourceRegistry",
    "TBFrozen",
    "TBModel",
    "TechnicalClaim",
    "Tespit",
    "YukluModul",
    "enums",
    "guven_gerekcesi",
    "guvenli_goreli_yol",
    "izlenebilirlik_sorunlari",
    "load_book",
    "load_book_bundle",
    "load_module",
    "load_source",
    "load_sources",
    "metin_hash",
    "normalize_metin",
    "read_markdown_frontmatter",
    "read_yaml_file",
]
