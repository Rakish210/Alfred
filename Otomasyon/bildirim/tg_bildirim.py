#!/usr/bin/env python3
"""Ortak Telegram bildirim modülü.

Tek satır metni Telegram Bot API'sine düz HTTPS ile yollar. Yalnızca standart
kütüphane kullanır; böylece mail dinleyicisi ve zamanlanmış görevler aynı
bildirim yolunu paylaşır. Anahtar koda gömülmez: önce ortam değişkeni, sonra
proje kökündeki ``.env`` okunur.

Kullanım: python tg_bildirim.py "mesaj"
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

KOK = Path(__file__).resolve().parent
# Yerelde Otomasyon/bildirim, konteynerde /bildirim olabilir; üst dizin yoksa
# kök olarak modül dizini kullanılır ve .env yalnızca ortam değişkeniyle gelir.
PROJE_KOKU = KOK.parents[1] if len(KOK.parents) > 1 else KOK
ENV_YOLU = PROJE_KOKU / ".env"
LOG_YOLU = KOK / "bildirim.log"

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"
VARSAYILAN_CHAT_ID = "5439359554"
VARSAYILAN_ZAMAN_ASIMI = 30


def log(mesaj: str) -> None:
    """Zaman damgalı satırı bildirim günlüğüne yazar; açılamazsa stderr'e basar."""
    satir = f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {mesaj}"
    try:
        with open(LOG_YOLU, "a", encoding="utf-8") as dosya:
            dosya.write(satir + "\n")
    except OSError:
        print(satir, file=sys.stderr)


def env_degeri(ad: str) -> str:
    """Önce ortam değişkenine, sonra proje kökündeki ``.env`` dosyasına bakar."""
    deger = os.environ.get(ad, "").strip()
    if deger:
        return deger
    try:
        with open(ENV_YOLU, encoding="utf-8") as dosya:
            for satir in dosya:
                if satir.strip().startswith(ad + "="):
                    return satir.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


def _istek_govdesi(sohbet: str, metin: str) -> bytes:
    """Telegram sendMessage gövdesini UTF-8 JSON olarak üretir."""
    return json.dumps(
        {
            "chat_id": sohbet,
            "text": metin,
            "disable_web_page_preview": True,
        }
    ).encode("utf-8")


def _yanit_oku(veri: object) -> bool:
    """Telegram yanıtını değerlendirir; ``ok`` doğruysa True döndürür."""
    if isinstance(veri, dict) and veri.get("ok"):
        return True
    ayrinti = veri.get("description") if isinstance(veri, dict) else veri
    log(f"telegram reddetti: {str(ayrinti)[:200]}")
    return False


def gonder(metin: str, *, zaman_asimi: int = VARSAYILAN_ZAMAN_ASIMI) -> bool:
    """Metni Telegram'a yollar; HTTP/bağlantı/``ok=false`` hatasında False döndürür."""
    token = env_degeri("TELEGRAM_BOT_TOKEN")
    if not token:
        log("TELEGRAM_BOT_TOKEN bulunamadi")
        return False
    sohbet = env_degeri("TELEGRAM_CHAT_ID") or VARSAYILAN_CHAT_ID
    istek = urllib.request.Request(
        TELEGRAM_API.format(token=token),
        data=_istek_govdesi(sohbet, metin),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as yanit:
            veri = json.loads(yanit.read().decode("utf-8"))
    except urllib.error.HTTPError as hata:
        try:
            ayrinti = hata.read().decode("utf-8", "replace")
        except OSError:
            ayrinti = ""
        log(f"telegram HTTP {hata.code}: {ayrinti[:200]}")
        return False
    except (urllib.error.URLError, OSError, ValueError) as hata:
        log(f"telegram baglanti hatasi: {type(hata).__name__}: {hata}")
        return False
    return _yanit_oku(veri)


async def gonder_async(metin: str) -> bool:
    """Senkron gönderimi olay döngüsünü bloklamadan çalıştırır."""
    return await asyncio.to_thread(gonder, metin)


def _cli(argumanlar: list[str]) -> int:
    """Argümanı veya stdin'i mesaja çevirip gönderir; çıkış kodunu döndürür."""
    metin = " ".join(argumanlar).strip() if argumanlar else sys.stdin.read().strip()
    if not metin:
        print("Hata: mesaj boş", file=sys.stderr)
        return 1
    return 0 if gonder(metin) else 1


def main(argv: list[str] | None = None) -> int:
    """Komut satırı giriş noktası."""
    argumanlar = sys.argv[1:] if argv is None else list(argv)
    return _cli(argumanlar)


if __name__ == "__main__":
    raise SystemExit(main())
