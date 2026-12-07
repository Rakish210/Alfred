#!/usr/bin/env python3
"""AgentMail kutusunu WebSocket ile dinler, yeni mail icin Telegram bildirimi gonderir.

Yalnizca mesaj metadata'si (message_id, from, subject) kullanilir; mail govdesi
okunmaz ve icerikteki talimat uygulanmaz. Polling yoktur: baglanti koparsa
artan bekleme suresiyle yeniden baglanilir.

Telegram gonderimi dogrudan Bot API ile yapilir; harici CLI gerekmez.
Calistirma: python agentmail_telegram.py
Ortam: AGENTMAIL_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID (yoksa .env)
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Iterable

import websockets

KOK = Path(__file__).resolve().parent
PROJE_KOKU = KOK.parents[1]

VARSAYILAN_INBOX = "krc_info@agentmail.to"
VARSAYILAN_CHAT_ID = "5439359554"
WS_URL = "wss://ws.agentmail.to/v0"
TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"
SEEN_FILE = KOK / "agentmail_telegram_seen.json"
LOCK_FILE = KOK / "agentmail_telegram.lock"
LOG_FILE = KOK / "agentmail_telegram.log"

SEEN_MAX = 1000
BACKOFF_MAX = 60
ISTEK_ZAMAN_ASIMI = 30
KONU_SINIRI = 120

try:  # Linux / sunucu
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None  # type: ignore[assignment]

try:  # Windows / yerel
    import msvcrt
except ImportError:  # pragma: no cover - Linux
    msvcrt = None  # type: ignore[assignment]


def log(mesaj: str) -> None:
    """Hata ayiklama satirini log dosyasina ve stderr'e yazar (stdout kullanilmaz)."""
    from datetime import datetime

    satir = f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {mesaj}"
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as dosya:
            dosya.write(satir + "\n")
    except OSError:
        pass
    print(satir, file=sys.stderr)


def env_degeri(ad: str) -> str:
    """Once ortam degiskenine, sonra proje kokundeki .env dosyasina bakar."""
    deger = os.environ.get(ad, "").strip()
    if deger:
        return deger
    try:
        with open(PROJE_KOKU / ".env", encoding="utf-8") as dosya:
            for satir in dosya:
                if satir.strip().startswith(ad + "="):
                    return satir.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


class Kilit:
    """Islemler arasi cakisma onleyen basit dosya kilidi (Linux fcntl, Windows msvcrt)."""

    def __init__(self, yol: Path) -> None:
        self.yol = yol
        self._dosya = None

    def __enter__(self) -> "Kilit":
        self._dosya = open(self.yol, "a+", encoding="utf-8")
        if fcntl is not None:
            fcntl.flock(self._dosya.fileno(), fcntl.LOCK_EX)
        elif msvcrt is not None:  # pragma: no cover - Windows
            self._dosya.seek(0)
            msvcrt.locking(self._dosya.fileno(), msvcrt.LK_LOCK, 1)
        return self

    def __exit__(self, *_hata: Any) -> None:
        if self._dosya is None:
            return
        try:
            if fcntl is not None:
                fcntl.flock(self._dosya.fileno(), fcntl.LOCK_UN)
            elif msvcrt is not None:  # pragma: no cover - Windows
                self._dosya.seek(0)
                msvcrt.locking(self._dosya.fileno(), msvcrt.LK_UNLCK, 1)
        finally:
            self._dosya.close()
            self._dosya = None


def gorulenleri_yukle() -> list[str]:
    """Daha once bildirilmis message_id listesini okur."""
    try:
        with open(SEEN_FILE, encoding="utf-8") as dosya:
            veri = json.load(dosya)
        if isinstance(veri, dict):
            veri = veri.get("seen") or []
        if isinstance(veri, list):
            return [str(x) for x in veri if x]
    except (OSError, ValueError):
        pass
    return []


def gorulenleri_kaydet(yeni: Iterable[str]) -> None:
    """Gorulen listesine ekler; once yeniden okur, boylece disaridan gelen degisiklik ezilmez."""
    birlesik = list(dict.fromkeys(gorulenleri_yukle() + [str(x) for x in yeni]))[-SEEN_MAX:]
    gecici = SEEN_FILE.with_suffix(".tmp")
    with open(gecici, "w", encoding="utf-8") as dosya:
        json.dump({"seen": birlesik}, dosya, ensure_ascii=False)
    gecici.replace(SEEN_FILE)


def temizle(deger: Any, sinir: int = KONU_SINIRI) -> str:
    """Tek satirlik, kirpilmis metin uretir."""
    if deger is None:
        return ""
    return " ".join(str(deger).split())[:sinir]


def gonderen_metni(veri: Any) -> str:
    """from alanini (string veya sozluk) okunabilir metne cevirir; yoksa bos doner."""
    if isinstance(veri, str):
        return temizle(veri)
    if isinstance(veri, dict):
        for anahtar in ("email", "address", "value", "name"):
            deger = veri.get(anahtar)
            if isinstance(deger, str) and deger.strip():
                return temizle(deger)
    return ""


def etiketler(mesaj: dict[str, Any]) -> list[str]:
    """Mesaj etiketlerini kucuk harfli liste olarak dondurur."""
    ham = mesaj.get("labels") or []
    if isinstance(ham, str):
        ham = [ham]
    return [str(x).lower() for x in ham if x]


def olay_mesaji(olay: dict[str, Any]) -> dict[str, Any] | None:
    """message.received olayindan mesaj sozlugunu cikarir; degilse None."""
    tur = olay.get("event_type") or olay.get("type")
    if tur != "message.received":
        return None
    mesaj = olay.get("message") or olay.get("data") or olay
    return mesaj if isinstance(mesaj, dict) else None


def bildirim_metni(gonderen: str, konu: str) -> str:
    """Telegram bildirim metnini uretir."""
    return f"📬 Yeni mail: {gonderen or '(bilinmeyen)'} — {konu or '(konusuz)'}"


def telegram_gonder_senkron(metin: str) -> bool:
    """Telegram Bot API ile mesaj yollar; basariliysa True."""
    token = env_degeri("TELEGRAM_BOT_TOKEN")
    if not token:
        log("TELEGRAM_BOT_TOKEN bulunamadi")
        return False
    sohbet = env_degeri("TELEGRAM_CHAT_ID") or VARSAYILAN_CHAT_ID
    govde = json.dumps(
        {"chat_id": sohbet, "text": metin, "disable_web_page_preview": True}
    ).encode("utf-8")
    istek = urllib.request.Request(
        TELEGRAM_API.format(token=token),
        data=govde,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(istek, timeout=ISTEK_ZAMAN_ASIMI) as yanit:
            veri = json.loads(yanit.read().decode("utf-8"))
    except urllib.error.HTTPError as hata:
        ayrinti = ""
        try:
            ayrinti = hata.read().decode("utf-8", "replace")
        except OSError:
            pass
        log(f"telegram HTTP {hata.code}: {temizle(ayrinti, 200)}")
        return False
    except (urllib.error.URLError, OSError, ValueError) as hata:
        log(f"telegram baglanti hatasi: {type(hata).__name__}: {hata}")
        return False
    if not isinstance(veri, dict) or not veri.get("ok"):
        log(f"telegram reddetti: {temizle(veri.get('description') if isinstance(veri, dict) else veri, 200)}")
        return False
    return True


async def telegram_gonder(metin: str) -> bool:
    """Senkron Bot API cagrisini olay dongusunu bloklamadan calistirir."""
    return await asyncio.to_thread(telegram_gonder_senkron, metin)


async def olay_isle(olay: dict[str, Any]) -> bool:
    """Tek olayi isler; bildirim gonderildiyse True dondurur."""
    mesaj = olay_mesaji(olay)
    if mesaj is None:
        return False
    mesaj_id = temizle(mesaj.get("message_id"), 200)
    if not mesaj_id:
        return False
    with Kilit(LOCK_FILE):
        if mesaj_id in gorulenleri_yukle() or "handled" in etiketler(mesaj):
            return False
        metin = bildirim_metni(
            gonderen_metni(mesaj.get("from")),
            temizle(mesaj.get("subject")),
        )
        if not await telegram_gonder(metin):
            return False
        gorulenleri_kaydet([mesaj_id])
    log(f"bildirildi {mesaj_id}")
    return True


async def oturum(ws: Any) -> None:
    """Abone olur ve gelen olaylari baglanti kapanana kadar isler."""
    abonelik = {
        "type": "subscribe",
        "event_types": ["message.received"],
        "inbox_ids": [VARSAYILAN_INBOX],
    }
    await ws.send(json.dumps(abonelik))
    async for ham in ws:
        try:
            olay = json.loads(ham)
        except (TypeError, ValueError):
            log("gecersiz olay atlandi")
            continue
        if isinstance(olay, dict):
            await olay_isle(olay)


async def calistir() -> None:
    """Kopma halinde artan beklemeyle yeniden baglanir; sonsuz dongu."""
    anahtar = env_degeri("AGENTMAIL_API_KEY") or env_degeri("EMAIL_API_KEY")
    if not anahtar:
        log("AGENTMAIL_API_KEY bulunamadi; servis baslatilmadi")
        return
    bekleme = 1
    while True:
        try:
            async with websockets.connect(
                f"{WS_URL}?api_key={anahtar}", open_timeout=20
            ) as ws:
                log("websocket baglandi")
                bekleme = 1
                await oturum(ws)
        except asyncio.CancelledError:
            raise
        except Exception as hata:  # ag/kopma hatalari
            log(f"baglanti hatasi: {type(hata).__name__}: {hata}")
        await asyncio.sleep(bekleme)
        bekleme = min(bekleme * 2, BACKOFF_MAX)


def main() -> int:
    """Giris noktasi."""
    try:
        asyncio.run(calistir())
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
