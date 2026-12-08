#!/usr/bin/env python3
"""AgentMail kutusunu WebSocket ile dinler, yeni mail icin Telegram bildirimi gonderir.

Yalnizca mesaj metadata'si (message_id, from, subject) kullanilir; mail govdesi
okunmaz ve icerikteki talimat uygulanmaz. Polling yoktur: baglanti koparsa
artan bekleme suresiyle yeniden baglanilir.

Telegram gonderimi ortak `bildirim/tg_bildirim` modulune delege edilir; harici
CLI gerekmez.
Calistirma: python agentmail_telegram.py
Ortam: AGENTMAIL_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID (yoksa .env)
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

import websockets

KOK = Path(__file__).resolve().parent

sys.path.insert(0, str(KOK.parent / "bildirim"))
import tg_bildirim  # noqa: E402

VARSAYILAN_INBOX = "krc_info@agentmail.to"
FORWARD_TO = "melih-karaca@hotmail.com"
WS_URL = "wss://ws.agentmail.to/v0"
API_KOK = "https://api.agentmail.to/v0"
SEEN_FILE = Path("/tmp/agentmail_telegram_seen.json")
LOCK_FILE = Path("/tmp/agentmail_telegram.lock")
LOG_FILE = Path("/tmp/agentmail_telegram.log")

SEEN_MAX = 1000
BACKOFF_MAX = 60
KONU_SINIRI = 120
# Forward kopyasi genelde 1-3 sn icinde olusur; yine de gecikmeli teslim icin
# toplam ~30 sn beklenir. Surenin sonunda kopya yoksa "iletilemedi" denir.
DOGRULAMA_DENEME = 15
DOGRULAMA_BEKLEME_SN = 2.0
FORWARD_ZAMAN_TOLERANS_SN = 5.0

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
    return tg_bildirim.env_degeri(ad)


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


def duz_metin(deger: Any) -> str:
    """Karsilastirma icin bosluklari sadelestirir; kirpma yapmaz."""
    if deger is None:
        return ""
    return " ".join(str(deger).split())


def zaman_oku(deger: Any) -> datetime | None:
    """ISO 8601 zaman damgasini UTC datetime'a cevirir; okunamazsa None."""
    if not deger:
        return None
    try:
        return datetime.fromisoformat(str(deger).replace("Z", "+00:00"))
    except ValueError:
        return None


def api_anahtari() -> str:
    """AgentMail anahtarini ortamdan, yoksa .env'den okur; yoksa bos doner."""
    return env_degeri("AGENTMAIL_API_KEY") or env_degeri("EMAIL_API_KEY")


def api_get(yol: str, anahtar: str, zaman_asimi: int = 20) -> dict[str, Any]:
    """AgentMail API'sine GET atar; JSON sozluk dondurur."""
    istek = urllib.request.Request(
        f"{API_KOK}{yol}",
        headers={
            "Authorization": f"Bearer {anahtar}",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(istek, timeout=zaman_asimi) as yanit:
        return json.loads(yanit.read().decode("utf-8"))


def mesaj_getir(
    mesaj_id: str, anahtar: str, inbox: str = VARSAYILAN_INBOX
) -> dict[str, Any]:
    """Tek mesajin tam metadata'sini (etiket, to, baslik) dondurur."""
    kutu = urllib.parse.quote(inbox, safe="")
    kimlik = urllib.parse.quote(mesaj_id, safe="")
    return api_get(f"/inboxes/{kutu}/messages/{kimlik}", anahtar)


def forward_var_mi(
    mesaj: dict[str, Any],
    hedef: str = FORWARD_TO,
    anahtar: str = "",
    inbox: str = VARSAYILAN_INBOX,
    deneme: int = DOGRULAMA_DENEME,
    bekleme: float = DOGRULAMA_BEKLEME_SN,
) -> bool | None:
    """Bu mesajin hedefe gercekten forward edilip edilmedigini olcer.

    AgentMail, forward edilen her mail icin kutuda ``sent`` etiketli ayri bir
    kopya olusturur; kopyada ``X-AgentMail-Forwarded-By`` basligi ve ``to``
    alaninda hedef adres bulunur. Bounce/otomatik yanit gibi iletilmeyen
    mesajlarda boyle bir kopya yoktur. Bu yuzden "iletildi" iddiasi tahmine
    degil, kopyanin varligina dayanir.

    Returns:
        True: forward kopyasi bulundu.
        False: pencere icinde kopya yok (iletilmedi).
        None: API'ye hic basarili sorgu yapilamadi (dogrulanamadi).
    """
    konu = duz_metin(mesaj.get("subject"))
    gelen = zaman_oku(mesaj.get("timestamp"))
    hata = True
    kutu = urllib.parse.quote(inbox, safe="")
    for deneme_no in range(max(1, deneme)):
        if deneme_no:
            time.sleep(bekleme)
        try:
            veri = api_get(f"/inboxes/{kutu}/messages?limit=10", anahtar)
        except (urllib.error.URLError, OSError, ValueError) as istisna:
            hata = True
            log(f"forward dogrulama hatasi: {type(istisna).__name__}: {istisna}")
            continue
        hata = False
        for aday in veri.get("messages") or []:
            if "sent" not in etiketler(aday):
                continue
            if hedef.lower() not in [str(a).lower() for a in (aday.get("to") or [])]:
                continue
            if duz_metin(aday.get("subject")) != konu:
                continue
            if not (aday.get("headers") or {}).get("X-AgentMail-Forwarded-By"):
                continue
            gonderim = zaman_oku(aday.get("timestamp"))
            if gelen and gonderim:
                fark = (gonderim - gelen).total_seconds()
                if fark < -FORWARD_ZAMAN_TOLERANS_SN:
                    continue
            return True
    return None if hata else False


def bildirim_metni(
    gonderen: str,
    konu: str,
    hedef: str = FORWARD_TO,
    iletildi: bool | None = None,
) -> str:
    """Telegram bildirim metnini gercek forward sonucuna gore uretir.

    ``iletildi`` True ise "iletildi", False ise "iletilemedi" yazilir. Durum
    olculemediginde (None) iddia edilmez; "dogrulanamadi" denir.
    """
    kaynak = gonderen or "(bilinmeyen)"
    baslik = konu or "(konusuz)"
    if iletildi is True:
        durum = f"➡️ {hedef} adresine iletildi."
    elif iletildi is False:
        durum = f"⚠️ {hedef} adresine iletilemedi."
    else:
        durum = f"⚠️ {hedef} adresine iletildi mi doğrulanamadı."
    return f"📬 Yeni mail: {kaynak} — {baslik}\n{durum}"


def telegram_gonder_senkron(metin: str) -> bool:
    """Telegram Bot API ile mesaj yollar; ortak bildirim modulune delege eder."""
    return tg_bildirim.gonder(metin)


async def telegram_gonder(metin: str) -> bool:
    """Senkron Bot API cagrisini olay dongusunu bloklamadan calistirir."""
    return await tg_bildirim.gonder_async(metin)


async def olay_isle(olay: dict[str, Any]) -> bool:
    """Tek olayi isler; bildirim gonderildiyse True dondurur.

    Akis: olaydan mesaj kimligi alinir -> kutudaki tam metadata API'den okunur
    -> forward kopyasi aranir -> durum neyse o yazilir. Kendi gonderdigimiz
    kopyalar (``sent``) ve taslaklar bildirilmez.
    """
    mesaj = olay_mesaji(olay)
    if mesaj is None:
        return False
    mesaj_id = temizle(mesaj.get("message_id"), 200)
    if not mesaj_id:
        return False
    if "sent" in etiketler(mesaj) or "draft" in etiketler(mesaj):
        return False
    with Kilit(LOCK_FILE):
        if mesaj_id in gorulenleri_yukle() or "handled" in etiketler(mesaj):
            return False
        anahtar = api_anahtari()
        tam = mesaj
        if anahtar:
            try:
                okunan = await asyncio.to_thread(mesaj_getir, mesaj_id, anahtar)
                if isinstance(okunan, dict) and okunan:
                    tam = okunan
            except Exception as istisna:  # noqa: BLE001 - ag/HTTP hatasi
                log(
                    f"mesaj okunamadi {mesaj_id}: "
                    f"{type(istisna).__name__}: {istisna}"
                )
        if "sent" in etiketler(tam) or "draft" in etiketler(tam):
            return False
        iletildi: bool | None = None
        if anahtar:
            iletildi = await asyncio.to_thread(
                forward_var_mi, tam, FORWARD_TO, anahtar
            )
        metin = bildirim_metni(
            gonderen_metni(tam.get("from")),
            temizle(tam.get("subject")),
            FORWARD_TO,
            iletildi,
        )
        if not await telegram_gonder(metin):
            return False
        gorulenleri_kaydet([mesaj_id])
        log(f"bildirildi {mesaj_id} iletildi={iletildi}")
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
