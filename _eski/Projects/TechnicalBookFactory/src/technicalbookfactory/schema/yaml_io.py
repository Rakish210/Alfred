"""YAML ve Markdown ön bilgisi (frontmatter) **okuma** katmanı.

Bu modül bilinçli olarak Pydantic'i import etmez. Okuma ile model
doğrulama ayrı sorumluluklardır:

* ``yaml_io``  → dosyayı oku, YAML'ı çöz, sözlük döndür (şema bilmez).
* ``loader``   → okunan sözlüğü ilgili modele doğrula.

Böylece YAML sözdizimi hataları ile şema ihlalleri karışmaz; ikisi ayrı
mesajlarla raporlanır.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

FRONTMATTER_AYIRICI = "---"


class YamlOkumaHatasi(Exception):
    """Dosya okunamadı, YAML çözümlenemedi veya beklenen yapı yok."""


def _dosyayi_oku(yol: Path) -> str:
    try:
        # utf-8-sig: BOM'lu dosyalar Windows'ta sık görülür.
        return yol.read_text(encoding="utf-8-sig")
    except FileNotFoundError as hata:
        raise YamlOkumaHatasi(f"Dosya bulunamadı: {yol}") from hata
    except OSError as hata:
        raise YamlOkumaHatasi(f"Dosya okunamadı: {yol} ({hata})") from hata


def _yaml_coz(metin: str, kaynak: str) -> Any:
    try:
        return yaml.safe_load(metin)
    except yaml.YAMLError as hata:
        raise YamlOkumaHatasi(f"{kaynak}: YAML çözümlenemedi: {hata}") from hata


def read_yaml_file(yol: str | Path) -> dict[str, Any]:
    """Bir YAML dosyasını sözlük olarak okur.

    Boş dosya ``{}`` döndürür; kök bir eşleme (mapping) değilse hata verir.
    """
    yol = Path(yol)
    veri = _yaml_coz(_dosyayi_oku(yol), str(yol))
    if veri is None:
        return {}
    if not isinstance(veri, dict):
        raise YamlOkumaHatasi(f"{yol}: YAML kökü eşleme (mapping) olmalıdır.")
    return veri


def read_markdown_frontmatter(yol: str | Path) -> tuple[dict[str, Any], str]:
    """Markdown dosyasının YAML ön bilgisini ve gövdesini ayrı döndürür.

    Dönen ikinci değer gövdedir (ön bilgi çıkarılmış, satır sonları korunmuş).
    """
    yol = Path(yol)
    metin = _dosyayi_oku(yol)
    satirlar = metin.splitlines(keepends=True)

    if not satirlar or satirlar[0].strip() != FRONTMATTER_AYIRICI:
        raise YamlOkumaHatasi(
            f"{yol}: Dosya '---' ile başlayan YAML ön bilgisi içermiyor."
        )

    bitis = None
    for indeks in range(1, len(satirlar)):
        if satirlar[indeks].strip() == FRONTMATTER_AYIRICI:
            bitis = indeks
            break

    if bitis is None:
        raise YamlOkumaHatasi(f"{yol}: YAML ön bilgisi kapatılmamış ('---' eksik).")

    on_bilgi = _yaml_coz("".join(satirlar[1:bitis]), str(yol))
    if on_bilgi is None:
        on_bilgi = {}
    if not isinstance(on_bilgi, dict):
        raise YamlOkumaHatasi(f"{yol}: Ön bilgi kökü eşleme (mapping) olmalıdır.")

    govde = "".join(satirlar[bitis + 1 :])
    return on_bilgi, govde


__all__ = [
    "FRONTMATTER_AYIRICI",
    "YamlOkumaHatasi",
    "read_markdown_frontmatter",
    "read_yaml_file",
]
