"""Dosyadan modele yükleme.

Okuma (``yaml_io``) ile doğrulama (``loader``) ayrılmıştır; bu modül
ikisini birleştirir ve hataları dosya bağlamıyla raporlar.

Kullanım::

    kitap = load_book("books/TB-MEK-001/book.yaml")
    modul = load_module("books/TB-MEK-001/modules/01-pompa.md")
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from .book import Book
from .module import Module
from .registry import SourceRegistry
from .source import Source
from .yaml_io import YamlOkumaHatasi, read_markdown_frontmatter, read_yaml_file


class SemaYuklemeHatasi(Exception):
    """Dosya okunamadı veya içerik şemaya uymadı."""

    def __init__(self, yol: str | Path, ayrinti: str) -> None:
        self.yol = Path(yol)
        self.ayrinti = ayrinti
        super().__init__(f"{self.yol}: {ayrinti}")


@dataclass(frozen=True)
class YukluModul:
    """Yüklenmiş modül: üst veri + gövde metni + kaynak dosya."""

    modul: Module
    govde: str
    dosya: Path


def _hatalari_bicimle(hata: ValidationError) -> str:
    satirlar: list[str] = []
    for kayit in hata.errors():
        yer = ".".join(str(parca) for parca in kayit["loc"]) or "(kök)"
        mesaj = str(kayit["msg"]).replace("Value error, ", "")
        satirlar.append(f"  - {yer}: {mesaj}")
    return "şema doğrulaması başarısız:\n" + "\n".join(satirlar)


def _dogrula(
    model_sinifi: type[BaseModel],
    veri: dict[str, Any],
    yol: Path,
    *,
    baglam: dict[str, Any] | None = None,
) -> Any:
    try:
        return model_sinifi.model_validate(veri, context=baglam)
    except ValidationError as hata:
        raise SemaYuklemeHatasi(yol, _hatalari_bicimle(hata)) from hata


def _oku(yol: str | Path) -> Path:
    yol = Path(yol)
    if not yol.is_file():
        raise SemaYuklemeHatasi(yol, "Dosya bulunamadı.")
    return yol


def load_book(yol: str | Path) -> Book:
    """`book.yaml` dosyasını okur ve ``Book`` modeline doğrular."""
    dosya = _oku(yol)
    try:
        veri = read_yaml_file(dosya)
    except YamlOkumaHatasi as hata:
        raise SemaYuklemeHatasi(dosya, str(hata)) from hata
    return _dogrula(Book, veri, dosya)  # type: ignore[return-value]


def load_module(yol: str | Path) -> YukluModul:
    """Modül Markdown dosyasını (ön bilgi + gövde) yükler."""
    dosya = _oku(yol)
    try:
        on_bilgi, govde = read_markdown_frontmatter(dosya)
    except YamlOkumaHatasi as hata:
        raise SemaYuklemeHatasi(dosya, str(hata)) from hata
    modul = _dogrula(Module, on_bilgi, dosya)
    return YukluModul(modul=modul, govde=govde, dosya=dosya)  # type: ignore[arg-type]


def load_source(
    yol: str | Path,
    *,
    baglam: dict[str, Any] | None = None,
) -> Source:
    """Tek bir kaynak kartını (YAML) yükler."""
    dosya = _oku(yol)
    try:
        veri = read_yaml_file(dosya)
    except YamlOkumaHatasi as hata:
        raise SemaYuklemeHatasi(dosya, str(hata)) from hata
    return _dogrula(Source, veri, dosya, baglam=baglam)  # type: ignore[return-value]


def load_sources(dizin: str | Path) -> SourceRegistry:
    """Bir klasördeki tüm ``*.yaml`` kaynak kartlarını yükler."""
    kok = Path(dizin)
    if not kok.is_dir():
        raise SemaYuklemeHatasi(kok, "Kaynak klasörü bulunamadı.")

    registry = SourceRegistry()
    for dosya in sorted(p for p in kok.iterdir() if p.suffix.lower() in {".yaml", ".yml"}):
        kaynak = load_source(dosya)
        try:
            registry.ekle(kaynak)
        except ValueError as hata:
            raise SemaYuklemeHatasi(dosya, str(hata)) from hata
    return registry


def load_book_bundle(yol: str | Path) -> tuple[Book, list[YukluModul]]:
    """Kitabı ve ``book.yaml`` içinde listelenen modülleri birlikte yükler.

    Ayrıca dosya adı, modül ID'si ve kitap ID'si arasındaki bağı doğrular:
    ``TB-MEK-001`` kitabının modülleri ``TB-MEK-001-M01`` biçiminde olmalıdır.
    """
    kitap_yolu = Path(yol)
    kitap = load_book(kitap_yolu)

    modul_klasoru = kitap_yolu.parent / "modules"
    moduller: list[YukluModul] = []

    for ad in kitap.moduller:
        dosya = modul_klasoru / f"{ad}.md"
        yuklu = load_module(dosya)
        beklenen_onek = f"{kitap.id}-M"
        if not yuklu.modul.id.startswith(beklenen_onek):
            raise SemaYuklemeHatasi(
                dosya,
                f"Modül ID'si ({yuklu.modul.id}) kitap ID'siyle uyumlu değil "
                f"(beklenen ön ek: {beklenen_onek}).",
            )
        moduller.append(yuklu)

    return kitap, moduller


__all__ = [
    "SemaYuklemeHatasi",
    "YukluModul",
    "load_book",
    "load_book_bundle",
    "load_module",
    "load_source",
    "load_sources",
]
