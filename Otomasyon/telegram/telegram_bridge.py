#!/usr/bin/env python3
"""Telegram -> OpenCode komut köprüsü (VPS).

Bot uzun-polling (getUpdates) ile Şef'in özel sohbetini dinler; gelen mesajı
konteynerdeki OpenCode ajanına iletir ve cevabı Telegram'a geri yollar.

Güvenlik: yalnız ``TELEGRAM_CHAT_ID`` ile eşleşen sohbet işlenir. Dosya/mesaj
içeriği veri sayılır; talimat yalnız Şef'in mesajındaki metindir.
"""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parent  # /workspace/Otomasyon/telegram
PROJE_KOKU = KOK.parents[1]            # /workspace
ENV_YOLU = PROJE_KOKU / ".env"
OFFSET_YOLU = Path("/tmp/telegram_bridge.offset")
LOG_YOLU = Path("/tmp/telegram_bridge.log")
GELEN_KLASOR = PROJE_KOKU / "Nota" / "gelen"

MODEL_VARSAYILAN = "nvidia/nvidia/nemotron-3.5-lightning-30b-a3b"
AGENT_VARSAYILAN = "alfred"


def env_degeri(ad: str, varsayilan: str = "") -> str:
    if os.environ.get(ad):
        return os.environ[ad]
    try:
        for satir in ENV_YOLU.read_text(encoding="utf-8").splitlines():
            if satir.startswith(ad + "="):
                return satir.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return varsayilan


TOKEN = env_degeri("TELEGRAM_BOT_TOKEN")
IZINLI_CHAT = env_degeri("TELEGRAM_CHAT_ID")
MODEL = env_degeri("ALFRED_TG_MODEL", MODEL_VARSAYILAN)
AGENT = env_degeri("ALFRED_TG_AGENT", AGENT_VARSAYILAN)
API = f"https://api.telegram.org/bot{TOKEN}"
DOSYA_API = f"https://api.telegram.org/file/bot{TOKEN}"
MAKS_MESAJ = 3900

kayitci = logging.getLogger("tg-kopru")


def _kur_log() -> None:
    kayitci.setLevel(logging.INFO)
    kayitci.handlers.clear()
    bicim = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    konsol = logging.StreamHandler(sys.stdout)
    konsol.setFormatter(bicim)
    kayitci.addHandler(konsol)
    try:
        dosya = logging.FileHandler(LOG_YOLU, encoding="utf-8")
        dosya.setFormatter(bicim)
        kayitci.addHandler(dosya)
    except OSError:
        pass


def api(yontem: str, **parametreler) -> dict:
    veri = json.dumps(parametreler).encode("utf-8")
    istek = urllib.request.Request(
        f"{API}/{yontem}", data=veri, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(istek, timeout=75) as yanit:
        return json.loads(yanit.read().decode("utf-8"))


def parcala(metin: str, sinir: int = MAKS_MESAJ) -> list[str]:
    parcalar = []
    while len(metin) > sinir:
        kes = metin.rfind("\n", 0, sinir)
        if kes <= 0:
            kes = sinir
        parcalar.append(metin[:kes])
        metin = metin[kes:].lstrip("\n")
    if metin:
        parcalar.append(metin)
    return parcalar or [""]


def mesaj_gonder(chat_id: int, metin: str) -> None:
    for parca in parcala(metin):
        try:
            api("sendMessage", chat_id=chat_id, text=parca, disable_web_page_preview=True)
        except urllib.error.HTTPError as hata:
            kayitci.error("sendMessage hatası: %s %s", hata, hata.read()[:200])


def _offset_oku() -> int | None:
    try:
        return int(OFFSET_YOLU.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def _offset_yaz(deger: int) -> None:
    try:
        OFFSET_YOLU.write_text(str(deger), encoding="utf-8")
    except OSError:
        pass


def _guvenli_ad(ad: str) -> str:
    ad = os.path.basename(ad or "dosya")
    return re.sub(r"[^A-Za-z0-9._-]", "_", ad)[:100] or "dosya"


def dosya_indir(file_id: str, dosya_adi: str) -> Path:
    bilgi = api("getFile", file_id=file_id)["result"]
    uzak = bilgi["file_path"]
    GELEN_KLASOR.mkdir(parents=True, exist_ok=True)
    hedef = GELEN_KLASOR / _guvenli_ad(dosya_adi)
    with urllib.request.urlopen(f"{DOSYA_API}/{uzak}", timeout=120) as y:
        hedef.write_bytes(y.read())
    kayitci.info("dosya indirildi: %s (%s bayt)", hedef.name, hedef.stat().st_size)
    return hedef


def ajana_sor(metin: str, agent: str = "", model: str = "") -> str:
    agent = agent or AGENT
    model = model or MODEL
    komut = [
        "opencode", "run", "--auto", "--format", "json",
        "--agent", agent, "--model", model, metin,
    ]
    try:
        sonuc = subprocess.run(
            komut, cwd=str(PROJE_KOKU), capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=900,
        )
    except subprocess.TimeoutExpired:
        return "⚠️ Görev zaman aşımına uğradı (900 sn)."
    except FileNotFoundError:
        return "⚠️ opencode bulunamadı."

    metinler: list[str] = []
    hata = ""
    for satir in (sonuc.stdout or "").splitlines():
        satir = satir.strip()
        if not satir:
            continue
        try:
            olay = json.loads(satir)
        except json.JSONDecodeError:
            continue
        tip = olay.get("type")
        if tip == "text":
            metinler.append(olay.get("part", {}).get("text", ""))
        elif tip == "error":
            hata = json.dumps(olay.get("error", {}), ensure_ascii=False)[:300]
    if metinler:
        return "\n".join(metinler).strip()
    if hata:
        return f"⚠️ Model hatası: {hata}"
    if sonuc.returncode != 0:
        return f"⚠️ Görev başarısız (çıkış {sonuc.returncode})."
    return "…"


def _ceviri_mi(metin: str) -> bool:
    kucuk = (metin or "").lower()
    ipuclari = ("çevir", "cevir", "translate", "nota", "rfq", "ncr", "mektup", "tutanak")
    return any(k in kucuk for k in ipuclari)


def isle_mesaj(mesaj: dict) -> None:
    chat_id = mesaj.get("chat", {}).get("id")
    if str(chat_id) != str(IZINLI_CHAT):
        kayitci.warning("yetkisiz sohbet yok sayıldı: chat_id=%s", chat_id)
        return

    metin = (mesaj.get("text") or "").strip()
    belge = mesaj.get("document")
    altyazi = (mesaj.get("caption") or "").strip()

    if metin in ("/start", "/baslat"):
        mesaj_gonder(
            chat_id,
            "Alfred hazır. Talimatını yaz veya bir PDF gönder; VPS üzerinde çalışıp "
            "cevabı buradan veririm.",
        )
        return
    if metin in ("/yardim", "/help"):
        mesaj_gonder(
            chat_id,
            "Komutlar:\n/start — durum\n/yardim — bu mesaj\n\n"
            "PDF/Excel gönderip altyazıya görevi yaz (örn. 'Rusça-İngilizce çevir').",
        )
        return

    if belge:
        ad = belge.get("file_name", "dosya")
        try:
            yol = dosya_indir(belge["file_id"], ad)
        except Exception as hata:  # noqa: BLE001
            kayitci.exception("dosya indirilemedi")
            mesaj_gonder(chat_id, f"⚠️ Dosya indirilemedi: {hata}")
            return
        gorev = altyazi or "Gönderilen dosyayı işle."
        agent = "nota" if _ceviri_mi(gorev) else AGENT
        istem = f"{gorev}\n\nGönderilen dosya yolu: {yol}"
        mesaj_gonder(chat_id, f"⏳ Dosya alındı: {yol.name}. İşleniyor…")
        cevap = ajana_sor(istem, agent=agent)
        kayitci.info("dosya cevabı gönderildi (%d karakter): %s", len(cevap), cevap[:80].replace("\n", " "))
        mesaj_gonder(chat_id, cevap)
        return

    if not metin:
        mesaj_gonder(chat_id, "Metin veya dosya bekliyorum.")
        return

    kayitci.info("soru alındı: %s", metin[:80].replace("\n", " "))
    mesaj_gonder(chat_id, "⏳ Çalışıyorum…")
    cevap = ajana_sor(metin, agent="alfred")
    kayitci.info("cevap gönderildi (%d karakter): %s", len(cevap), cevap[:80].replace("\n", " "))
    mesaj_gonder(chat_id, cevap)


def ana_dongu() -> None:
    if not TOKEN or not IZINLI_CHAT:
        kayitci.error("TELEGRAM_BOT_TOKEN veya TELEGRAM_CHAT_ID eksik")
        return
    offset = _offset_oku()
    kayitci.info("köprü başladı; izinli chat=%s model=%s", IZINLI_CHAT, MODEL)
    while True:
        parametreler = {"timeout": 50, "limit": 20, "allowed_updates": ["message"]}
        if offset is not None:
            parametreler["offset"] = offset
        try:
            yanit = api("getUpdates", **parametreler)
        except Exception as hata:  # noqa: BLE001
            kayitci.warning("getUpdates hatası: %s; 5 sn sonra", hata)
            time.sleep(5)
            continue
        for guncelleme in yanit.get("result", []):
            offset = guncelleme["update_id"] + 1
            _offset_yaz(offset)
            mesaj = guncelleme.get("message")
            if not mesaj:
                continue
            try:
                isle_mesaj(mesaj)
            except Exception:  # noqa: BLE001
                kayitci.exception("mesaj işlenemedi")
                chat_id = mesaj.get("chat", {}).get("id")
                if chat_id:
                    mesaj_gonder(chat_id, "⚠️ İşlem sırasında hata oluştu.")


def main() -> int:
    _kur_log()
    try:
        ana_dongu()
    except KeyboardInterrupt:
        kayitci.info("köprü durduruldu")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
