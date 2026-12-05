"""AgentMail API üzerinden mekanik birim fiyat listesini e-posta ile gönderir.

Alıcı listesi ve ek tercihleri ``ayarlar.json`` içinden okunur. API anahtarı
kodda tutulmaz; ortam değişkeninden alınır. İstek toplamı ``maks_toplam_bayt``
sınırını aşarsa ek türleri ayrı e-postalara bölünür; hiçbir tür sessizce
düşürülmez.
"""

from __future__ import annotations

import base64
import os
from pathlib import Path
from typing import Any

import requests

# Ek türüne göre MIME tipi; yeni tür eklenirse burada tanımlanır.
_MIME = {
    "pdf": "application/pdf",
    "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "json": "application/json",
}

# Konu metninde bilinen türler için sabit sıra ve etiketler.
_KONU_ETIKETLERI = {"pdf": "PDF", "excel": "Excel", "json": "JSON"}
_KONU_SIRASI = ("pdf", "excel", "json")


class PostaHatasi(Exception):
    """Posta yapılandırması veya gönderimi başarısız olduğunda fırlatılır."""


def govde_metni(ay: str, yil: int) -> str:
    """Gönderilecek düz metin gövdesini üretir (imza içermez)."""
    return (
        f"Merhaba,\n\n{ay} {yil} mekanik tesisat birim fiyat listesi "
        "ekte bilgilerinize sunulmuştur."
    )


def konu_metni(ay: str, yil: int, ek_turleri: list[str]) -> str:
    """Ek türlerine göre e-posta konusunu üretir."""
    bilinen = [
        _KONU_ETIKETLERI[tur] for tur in _KONU_SIRASI if tur in ek_turleri
    ]
    if bilinen:
        tur = " + ".join(bilinen)
    else:
        tur = " + ".join(tur.upper() for tur in ek_turleri)
    return f"{ay} {yil} Mekanik Tesisat Birim Fiyat Listesi ({tur})"


def _api_anahtari(ayarlar: dict[str, Any]) -> str:
    """Ortam değişkeninden AgentMail API anahtarını okur."""
    degisken = ayarlar["posta"]["api_key_env"]
    anahtar = os.environ.get(degisken, "").strip()
    if not anahtar:
        raise PostaHatasi(
            f"{degisken} ortam değişkeni tanımlı değil; e-posta gönderilemez"
        )
    return anahtar


def _ek_nesnesi(yol: Path, tur: str) -> dict[str, str]:
    """Bir dosyayı AgentMail'in beklediği base64 ek nesnesine çevirir."""
    return {
        "filename": yol.name,
        "content_type": _MIME[tur],
        "content": base64.b64encode(yol.read_bytes()).decode("ascii"),
    }


def _alici_ekleri(
    alici: dict[str, Any],
    dosyalar: dict[str, Path],
    uyarilar: list[str],
) -> list[dict[str, str]]:
    """Alıcının istediği ve mevcut olan ekleri hazırlar."""
    ekler: list[dict[str, str]] = []
    for tur in alici.get("ekler", []):
        yol = dosyalar.get(tur)
        if yol is None or not yol.exists():
            uyarilar.append(f"{alici['eposta']} için {tur} eki bulunamadı")
            continue
        ekler.append(_ek_nesnesi(yol, tur))
    return ekler


def _ham_boyut(ek: dict[str, str]) -> int:
    """Base64 kodlanmış ekin kodlanmamış bayt boyutunu döndürür."""
    kod = ek["content"]
    return len(kod) // 4 * 3 - kod.count("=")


def _tur_adi(content_type: str) -> str:
    """MIME tipini ek türü adına (``pdf``/``excel``/``json``) çevirir."""
    for tur, mime in _MIME.items():
        if mime == content_type:
            return tur
    return content_type


def _ek_gruplari(
    ekler: list[dict[str, str]], limit: int
) -> list[list[dict[str, str]]]:
    """Ekleri gönderim gruplarına böler.

    Toplam ham boyut ``limit`` içinde kalıyorsa tek grup döner. Aşıyorsa her
    ek türü kendi grubuna ayrılır; böylece hiçbir tür düşürülmeden ayrı
    e-postalarla gönderilebilir.
    """
    if not ekler:
        return []
    if sum(_ham_boyut(ek) for ek in ekler) <= limit:
        return [list(ekler)]

    gruplar: dict[str, list[dict[str, str]]] = {}
    for ek in ekler:
        gruplar.setdefault(ek["content_type"], []).append(ek)
    return list(gruplar.values())


def _tek_gonderim(
    oturum: requests.Session,
    url: str,
    anahtar: str,
    alici: str,
    konu: str,
    govde: str,
    ekler: list[dict[str, str]],
    zaman_asimi: int,
) -> str:
    """Tek bir alıcıya tek e-posta gönderir ve message_id döndürür."""
    yuk = {"to": [alici], "subject": konu, "text": govde, "attachments": ekler}
    cevap = oturum.post(
        url,
        json=yuk,
        headers={"Authorization": f"Bearer {anahtar}"},
        timeout=zaman_asimi,
    )
    if cevap.status_code >= 400:
        raise PostaHatasi(f"HTTP {cevap.status_code}: {cevap.text[:300]}")
    veri = cevap.json()
    return str(veri.get("message_id", ""))


def _aliciya_gonder(
    oturum: requests.Session,
    url: str,
    anahtar: str,
    alici: dict[str, Any],
    ay: str,
    yil: int,
    ekler: list[dict[str, str]],
    butce: int,
    limit: int,
    zaman_asimi: int,
) -> dict[str, Any]:
    """Bir alıcıya ekleri sığdığı gruplar hâlinde gönderir.

    Toplam boyut sınırı aşılırsa ek türleri ayrı e-postalara bölünür. Tek bir
    ek kendi başına sınırı aşıyorsa yalnız o tür için hata kaydedilir; diğer
    gruplar gönderilmeye devam eder. Dönen sözlükte teslim edilen türler,
    mesaj kimlikleri ve varsa hata metni bulunur.
    """
    teslim: list[str] = []
    mesaj_idleri: list[str] = []
    hatalar: list[str] = []

    for grup in _ek_gruplari(ekler, butce):
        turler = [_tur_adi(ek["content_type"]) for ek in grup]
        if sum(_ham_boyut(ek) for ek in grup) > butce:
            hatalar.append(
                f"{turler[0].upper()} tek başına {limit / 1_000_000:g} MB "
                "sınırını aşıyor"
            )
            continue
        try:
            mesaj_id = _tek_gonderim(
                oturum,
                url,
                anahtar,
                alici["eposta"],
                konu_metni(ay, yil, turler),
                govde_metni(ay, yil),
                grup,
                zaman_asimi,
            )
        except (requests.RequestException, PostaHatasi, ValueError) as hata:
            hatalar.append(f"{'+'.join(tur.upper() for tur in turler)}: {hata}")
            continue
        mesaj_idleri.append(mesaj_id)
        teslim.extend(tur for tur in turler if tur not in teslim)

    istenen = [_tur_adi(ek["content_type"]) for ek in ekler]
    return {
        "alici": alici["eposta"],
        "basarili": all(tur in teslim for tur in istenen),
        "message_id": mesaj_idleri[0] if mesaj_idleri else None,
        "message_ids": mesaj_idleri,
        "ekler": teslim,
        "hata": "; ".join(hatalar) or None,
    }


def gonder(
    ayarlar: dict[str, Any],
    ay: str,
    yil: int,
    pdf_yolu: Path,
    json_yolu: Path,
    excel_yolu: Path | None = None,
    hedef_alicilar: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Listeyi ayarlarda tanımlı alıcılara gönderir.

    Args:
        ayarlar: Uygulama ayarları.
        ay: Türkçe ay adı.
        yil: Liste yılı.
        pdf_yolu: Eklenecek PDF dosyası.
        json_yolu: Eklenecek JSON dosyası.
        excel_yolu: Eklenecek Excel dosyası; ``None`` ise eklenmez.
        hedef_alicilar: Yalnızca bu alıcılara gönderir; ``None`` ise tüm liste.

    Returns:
        ``basarili`` bayrağı, alıcı başına sonuç listesi ve uyarıları taşıyan sözlük.

    Raises:
        PostaHatasi: API anahtarı yoksa veya alıcı tanımı boşsa.
    """
    anahtar = _api_anahtari(ayarlar)
    alicilar = (
        hedef_alicilar if hedef_alicilar is not None else ayarlar.get("alici", [])
    )
    if not alicilar:
        raise PostaHatasi("Gönderilecek alıcı tanımlı değil")

    posta = ayarlar["posta"]
    url = posta["api_url"].format(inbox=posta["inbox"])
    zaman_asimi = posta["zaman_asimi_sn"]
    limit = int(posta["maks_toplam_bayt"])
    butce = limit - len(govde_metni(ay, yil).encode("utf-8"))
    dosyalar = {"pdf": pdf_yolu, "json": json_yolu}
    if excel_yolu is not None:
        dosyalar["excel"] = excel_yolu
    uyarilar: list[str] = []
    sonuclar: list[dict[str, Any]] = []

    with requests.Session() as oturum:
        for alici in alicilar:
            ekler = _alici_ekleri(alici, dosyalar, uyarilar)
            if not ekler:
                sonuclar.append(
                    {
                        "alici": alici["eposta"],
                        "basarili": False,
                        "message_id": None,
                        "message_ids": [],
                        "ekler": [],
                        "hata": "gönderilecek ek yok",
                    }
                )
                continue
            sonuc = _aliciya_gonder(
                oturum,
                url,
                anahtar,
                alici,
                ay,
                yil,
                ekler,
                butce,
                limit,
                zaman_asimi,
            )
            eksik = [
                tur for tur in alici.get("ekler", []) if tur not in sonuc["ekler"]
            ]
            if eksik:
                sonuc["basarili"] = False
                if not sonuc.get("hata"):
                    sonuc["hata"] = "eksik ek: " + ", ".join(eksik)
            sonuclar.append(sonuc)

    return {
        "basarili": all(sonuc["basarili"] for sonuc in sonuclar),
        "gonderimler": sonuclar,
        "uyarilar": uyarilar,
    }
