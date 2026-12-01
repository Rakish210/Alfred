"""Kaynak dosyalarının intake (kabul) işlemleri.

Sorumluluklar
-------------
* SHA-256 özetini **hesaplamak** (kaynak kartına elle yazılmaz).
* Kaynak dosyasının gerçekten ``sources/`` kökü altında kaldığını
  **çözümleyerek** doğrulamak (sembolik bağ/`..` kaçışları dahil).

Şema katmanı yalnızca sözdizimsel yol güvenliğini doğrular; gerçek dosya
sistemi kontrolü burada yapılır. İki katman birlikte "sources/ dışına
çıkılamaz" kuralını sağlar.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from ..schema.source import Source


class KaynakDosyaHatasi(Exception):
    """Kaynak dosyası bulunamadı, kök dışında veya bütünlüğü bozuk."""


def sha256_hesapla(yol: str | Path, *, parca_boyu: int = 1024 * 1024) -> str:
    """Bir dosyanın SHA-256 özetini (hex) hesaplar."""
    dosya = Path(yol)
    try:
        with dosya.open("rb") as akis:
            ozet = hashlib.sha256()
            while parca := akis.read(parca_boyu):
                ozet.update(parca)
    except FileNotFoundError as hata:
        raise KaynakDosyaHatasi(f"Dosya bulunamadı: {dosya}") from hata
    except OSError as hata:
        raise KaynakDosyaHatasi(f"Dosya okunamadı: {dosya} ({hata})") from hata
    return ozet.hexdigest()


def kaynak_yolunu_coz(kaynak: Source, sources_koku: str | Path) -> Path:
    """Kaynak kartındaki göreli yolu ``sources/`` köküne göre çözer.

    Kök dışına çıkan her yol (``..``, mutlak yol, sembolik bağ) reddedilir.
    """
    if not kaynak.dosya_yolu:
        raise KaynakDosyaHatasi(f"{kaynak.id}: 'dosya_yolu' tanımlı değil.")

    kok = Path(sources_koku).resolve()
    yol = (kok / kaynak.dosya_yolu).resolve()

    if not yol.is_relative_to(kok):
        raise KaynakDosyaHatasi(
            f"{kaynak.id}: dosya yolu sources/ kökü dışına çıkıyor: {yol}"
        )
    if not yol.is_file():
        raise KaynakDosyaHatasi(f"{kaynak.id}: kaynak dosyası bulunamadı: {yol}")
    return yol


def sha256_dogrula(kaynak: Source, sources_koku: str | Path) -> bool:
    """Kaynak kartındaki ``sha256`` ile dosyanın özeti eşleşiyor mu?"""
    if not kaynak.sha256:
        raise KaynakDosyaHatasi(f"{kaynak.id}: 'sha256' tanımlı değil.")
    return sha256_hesapla(kaynak_yolunu_coz(kaynak, sources_koku)) == kaynak.sha256


def sha256_ile_damgala(kaynak: Source, sources_koku: str | Path) -> Source:
    """Dosyanın SHA-256 özetini hesaplayıp kaynak kartına işler."""
    ozet = sha256_hesapla(kaynak_yolunu_coz(kaynak, sources_koku))
    return Source.model_validate({**kaynak.model_dump(), "sha256": ozet})


__all__ = [
    "KaynakDosyaHatasi",
    "kaynak_yolunu_coz",
    "sha256_dogrula",
    "sha256_hesapla",
    "sha256_ile_damgala",
]
