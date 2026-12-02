#!/usr/bin/env python3
"""Canlı cron tanımlarını vault'a yedekler; sadece tanım alanlarını alır.

Çalışma zamanı alanları (son çalışma, hata, durum, zamanlar vb.) asla
kopyalanmaz. Çıktı idempotenttir ve atomik olarak yazılır.
"""

import json
import os
import tempfile
from pathlib import Path
from typing import Any

CANLI_DOSYA = Path("/opt/data/cron/jobs.json")
SIK_DOSYA = Path("/opt/data/Alfredx/scripts/cron_jobs_snapshot.json")

# En üste konan açıklama alanı (bu bir yedektir, canlı ayar değildir).
NOT_METNI = "Bu canlı ayar DEGIL, yedek kopyadir. Canli dosya: /opt/data/cron/jobs.json"

# Yasaklı ifadeler: bunlardan biri üretilen metinde geçerse dosya yazılmaz.
YASAKLI_IFADELER = (
    "api_key",
    "token",
    "password",
    "sifre",
    "parola",
    "bearer",
    "-----begin",
)


def tanim_cikar(job: dict[str, Any]) -> dict[str, Any]:
    """Tek job'dan yalnız tanım alanlarını çıkarır, çalışma zamanını atlar."""
    # schedule'dan sadece expr/display/kind; repeat'ten sadece times.
    schedule = job.get("schedule") or {}
    repeat = job.get("repeat") or {}
    return {
        "id": job.get("id"),
        "name": job.get("name"),
        "prompt": job.get("prompt"),
        "schedule": {
            anahtar: schedule[anahtar]
            for anahtar in ("kind", "expr", "display")
            if anahtar in schedule
        },
        "repeat": {"times": repeat.get("times")},
        "enabled": job.get("enabled"),
        "deliver": job.get("deliver"),
        "model": job.get("model"),
        "provider": job.get("provider"),
        "base_url": job.get("base_url"),
        "skills": job.get("skills"),
        "skill": job.get("skill"),
        "no_agent": job.get("no_agent"),
        "origin": job.get("origin"),
    }


def veri_uret() -> dict[str, Any]:
    """Canlı dosyayı okuyup yedek veri yapısını üretir."""
    canli = json.loads(CANLI_DOSYA.read_text(encoding="utf-8"))
    return {
        "not": NOT_METNI,
        "jobs": [tanim_cikar(j) for j in canli.get("jobs", [])],
    }


def guvenlik_taramsasi(joblar: list[dict[str, Any]]) -> list[str]:
    """Yasaklı ifade geçen job'ların kimliğini döndürür (içerik gösterilmez)."""
    suclu: list[str] = []
    for job in joblar:
        metin = json.dumps(job, ensure_ascii=False).lower()
        if any(ifade in metin for ifade in YASAKLI_IFADELER):
            suclu.append(f"id={job.get('id')} name={job.get('name')}")
    return suclu


def atomik_yaz(icerik: str) -> None:
    """Aynı dizinde geçici dosya oluşturup os.replace ile atomik yazar."""
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        delete=False,
        dir=str(SIK_DOSYA.parent),
        suffix=".tmp",
    ) as gecici:
        gecici.write(icerik)
        gecici_yolu = gecici.name
    os.replace(gecici_yolu, SIK_DOSYA)


def main() -> None:
    """Tarama -> idempotencilik kontrolü -> atomik yazma akışı."""
    veri = veri_uret()

    # Güvenlik taraması: şüpheli job varsa hiçbir şey yazma.
    suclu = guvenlik_taramsasi(veri["jobs"])
    if suclu:
        for bilgi in suclu:
            print(f"UYARI: Yasaklı ifade tespit edildi ({bilgi}). Dosya YAZILMADI.")
        return

    icerik = json.dumps(veri, ensure_ascii=False, indent=2) + "\n"

    # Idempotent: diskteki içerik aynıysa dosyaya dokunma.
    if SIK_DOSYA.exists() and SIK_DOSYA.read_text(encoding="utf-8") == icerik:
        print("degisiklik yok")
        return

    atomik_yaz(icerik)
    print("guncellendi")


if __name__ == "__main__":
    main()
