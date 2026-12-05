"""AgentMail API üzerinden mekanik birim fiyat listesini e-posta ile gönderir.

Alıcı listesi ve ek tercihleri ``ayarlar.json`` içinden okunur. API anahtarı
kodda tutulmaz; ortam değişkeninden alınır. Aynı ek setini isteyen alıcılar tek
e-postada ``To`` alanında birlikte gönderilir. İstek toplamı
``maks_toplam_bayt`` sınırını aşarsa ek türleri ayrı e-postalara bölünür; her
e-postada grubun tüm alıcıları yer alır ve hiçbir tür sessizce düşürülmez.
"""

from __future__ import annotations

import base64
import io
import json
import os
import zipfile
from pathlib import Path
from typing import Any

import requests

# Ek türüne göre MIME tipi; yeni tür eklenirse burada tanımlanır.
_MIME = {
    "pdf": "application/pdf",
    "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "json": "application/json",
    "zip": "application/zip",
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


def _ekleri_hazirla(
    ek_turleri: list[str],
    dosyalar: dict[str, Path],
    uyarilar: list[str],
    etiket: str,
) -> list[dict[str, str]]:
    """İstenen ek türlerinden mevcut olanları hazırlar.

    Dosyası bulunmayan tür atlanır ve ``uyarilar`` listesine alıcı etiketiyle
    yazılır; dönen liste yalnızca gönderilebilecek ekleri taşır.
    """
    ekler: list[dict[str, str]] = []
    for tur in ek_turleri:
        yol = dosyalar.get(tur)
        if yol is None or not yol.exists():
            uyarilar.append(f"{etiket} için {tur} eki bulunamadı")
            continue
        ekler.append(_ek_nesnesi(yol, tur))
    return ekler


def _zip_ek_nesnesi(ekler: list[dict[str, str]], zip_adi: str) -> dict[str, str]:
    """Birden çok eki tek ZIP ekine paketler (kayıpsız, deflate 9).

    Ekler zaten base64 içerdiğinden içerikleri çözülüp ZIP'e yazılır; böylece
    PDF ve Excel tek bir e-posta eki olarak iletilebilir. ZIP tek başına istek
    sınırını aşarsa çağıran taraf bireysel ek gönderimine geri döner.
    """
    tampon = io.BytesIO()
    with zipfile.ZipFile(
        tampon, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as z:
        for ek in ekler:
            z.writestr(ek["filename"], base64.b64decode(ek["content"]))
    veri = tampon.getvalue()
    return {
        "filename": zip_adi,
        "content_type": _MIME["zip"],
        "content": base64.b64encode(veri).decode("ascii"),
    }


def _istek_boyutu(
    adresler: list[str],
    konu: str,
    govde: str,
    ekler: list[dict[str, str]],
) -> int:
    """Gönderilecek HTTP istek gövdesinin bayt boyutunu hesaplar.

    AgentMail sınırı ham ek boyutuna değil, base64 ekleri ve gövdeyi de içeren
    tam istek gövdesine uygulanır. ``requests`` varsayılan olarak
    ``ensure_ascii=True`` ile serileştirdiği için aynı biçim kullanılır.
    """
    yuk = {
        "to": adresler,
        "subject": konu,
        "text": govde,
        "attachments": ekler,
    }
    return len(json.dumps(yuk, allow_nan=False).encode("utf-8"))


def _tur_adi(content_type: str) -> str:
    """MIME tipini ek türü adına (``pdf``/``excel``/``json``) çevirir."""
    for tur, mime in _MIME.items():
        if mime == content_type:
            return tur
    return content_type


def _ek_gruplari(
    ekler: list[dict[str, str]],
    limit: int,
    adresler: list[str],
    ay: str,
    yil: int,
    gonderim_turleri: list[str] | None = None,
) -> list[list[dict[str, str]]]:
    """Ekleri gönderim gruplarına böler.

    Tüm ekler tek istek gövdesine sığıyorsa tek grup döner. Sığmıyorsa her ek
    türü kendi grubuna ayrılır; böylece hiçbir tür düşürülmeden ayrı
    e-postalarla gönderilebilir. ``gonderim_turleri`` verilirse konu ve boyut
    hesabı bu mantıksal tür adlarıyla yapılır (ör. ZIP tek ek, PDF+Excel).
    """
    if not ekler:
        return []
    turler = (
        gonderim_turleri
        if gonderim_turleri is not None
        else [_tur_adi(ek["content_type"]) for ek in ekler]
    )
    istek = _istek_boyutu(
        adresler, konu_metni(ay, yil, turler), govde_metni(ay, yil), ekler
    )
    if istek <= limit:
        return [list(ekler)]

    gruplar: dict[str, list[dict[str, str]]] = {}
    for ek in ekler:
        gruplar.setdefault(ek["content_type"], []).append(ek)
    return list(gruplar.values())


def _ek_seti(ek_turleri: list[str]) -> tuple[str, ...]:
    """Ek türlerini gruplama için kanonik sıralı demete çevirir.

    Bilinen türler konu sırasına (``pdf``, ``excel``, ``json``) göre dizilir;
    böylece ``["excel", "pdf"]`` ile ``["pdf", "excel"]`` aynı gruba düşer.
    """
    bilinen = [tur for tur in _KONU_SIRASI if tur in ek_turleri]
    digerleri = sorted({tur for tur in ek_turleri if tur not in _KONU_SIRASI})
    return tuple(bilinen + digerleri)


def _alici_gruplari(
    alicilar: list[dict[str, Any]],
) -> dict[tuple[str, ...], list[dict[str, Any]]]:
    """Alıcıları istedikleri ek setine göre ilk görülme sırasıyla gruplar."""
    gruplar: dict[tuple[str, ...], list[dict[str, Any]]] = {}
    for alici in alicilar:
        gruplar.setdefault(_ek_seti(alici.get("ekler", [])), []).append(alici)
    return gruplar


def _tek_gonderim(
    oturum: requests.Session,
    url: str,
    anahtar: str,
    alicilar: list[str],
    konu: str,
    govde: str,
    ekler: list[dict[str, str]],
    zaman_asimi: int,
) -> str:
    """Aynı ek setini alan alıcılara tek e-posta gönderir; message_id döndürür."""
    yuk = {"to": alicilar, "subject": konu, "text": govde, "attachments": ekler}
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


def _gruba_gonder(
    oturum: requests.Session,
    url: str,
    anahtar: str,
    alicilar: list[dict[str, Any]],
    ay: str,
    yil: int,
    istenen: list[str],
    ekler: list[dict[str, str]],
    limit: int,
    zaman_asimi: int,
    gonderim_turleri: list[str] | None = None,
) -> dict[str, Any]:
    """Aynı ek setini isteyen alıcı grubunu toplu e-postalarla gönderir.

    Tüm ekler tek istek gövdesine sığıyorsa tek e-posta gider ve grubun tüm
    alıcıları ``To`` alanındadır. Sığmıyorsa ek türü başına bir e-posta çıkar;
    her e-postada yine grubun tüm alıcıları bulunur. Alıcı başına kayıt aynı
    mesaj kimliklerini paylaşır; ``ozet`` her toplu gönderimi tek satırda
    raporlar. ``gonderim_turleri`` verilirse (ör. ZIP tek ek) konu ve teslim
    kaydı bu mantıksal tür adlarıyla tutulur.
    """
    adresler = [alici["eposta"] for alici in alicilar]
    teslim: list[str] = []
    mesaj_idleri: list[str] = []
    hatalar: list[str] = []
    ozet: list[dict[str, Any]] = []

    for alt in _ek_gruplari(ekler, limit, adresler, ay, yil, gonderim_turleri):
        turler = (
            gonderim_turleri
            if gonderim_turleri is not None
            else [_tur_adi(ek["content_type"]) for ek in alt]
        )
        istek = _istek_boyutu(
            adresler, konu_metni(ay, yil, turler), govde_metni(ay, yil), alt
        )
        if istek > limit:
            hata = (
                f"{turler[0].upper()} tek başına istek sınırını aşıyor "
                f"(istek {istek / 1024 / 1024:.2f} MB, "
                f"sınır {limit / 1024 / 1024:.2f} MB)"
            )
            hatalar.append(hata)
            ozet.append(
                {
                    "alicilar": list(adresler),
                    "ekler": turler,
                    "message_id": None,
                    "basarili": False,
                    "hata": hata,
                }
            )
            continue
        try:
            mesaj_id = _tek_gonderim(
                oturum,
                url,
                anahtar,
                adresler,
                konu_metni(ay, yil, turler),
                govde_metni(ay, yil),
                alt,
                zaman_asimi,
            )
        except (requests.RequestException, PostaHatasi, ValueError) as hata:
            metin = f"{'+'.join(tur.upper() for tur in turler)}: {hata}"
            hatalar.append(metin)
            ozet.append(
                {
                    "alicilar": list(adresler),
                    "ekler": turler,
                    "message_id": None,
                    "basarili": False,
                    "hata": metin,
                }
            )
            continue
        mesaj_idleri.append(mesaj_id)
        teslim.extend(tur for tur in turler if tur not in teslim)
        ozet.append(
            {
                "alicilar": list(adresler),
                "ekler": turler,
                "message_id": mesaj_id,
                "basarili": True,
                "hata": None,
            }
        )

    eksik = [tur for tur in istenen if tur not in teslim]
    hata_metni = "; ".join(
        hatalar + ([f"eksik ek: {', '.join(eksik)}"] if eksik else [])
    ) or None
    gonderimler = [
        {
            "alici": adres,
            "basarili": not eksik,
            "message_id": mesaj_idleri[0] if mesaj_idleri else None,
            "message_ids": list(mesaj_idleri),
            "ekler": list(teslim),
            "hata": hata_metni,
        }
        for adres in adresler
    ]
    return {"gonderimler": gonderimler, "ozet": ozet}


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

    Alıcılar istedikleri ek setine göre gruplanır; aynı seti isteyenler tek
    e-postada ``To`` alanında birlikte gönderilir. Farklı set isteyen alıcı
    kendi grubunda kalır.

    Args:
        ayarlar: Uygulama ayarları.
        ay: Türkçe ay adı.
        yil: Liste yılı.
        pdf_yolu: Eklenecek PDF dosyası.
        json_yolu: Eklenecek JSON dosyası.
        excel_yolu: Eklenecek Excel dosyası; ``None`` ise eklenmez.
        hedef_alicilar: Yalnızca bu alıcılara gönderir; ``None`` ise tüm liste.

    Returns:
        ``basarili`` bayrağı, alıcı başına sonuç listesi, toplu gönderim özeti
        ve uyarıları taşıyan sözlük.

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
    paket = posta.get("paket", "yok")
    dosyalar = {"pdf": pdf_yolu, "json": json_yolu}
    if excel_yolu is not None:
        dosyalar["excel"] = excel_yolu
    uyarilar: list[str] = []
    gonderimler: list[dict[str, Any]] = []
    ozet: list[dict[str, Any]] = []

    with requests.Session() as oturum:
        for turler, grup in _alici_gruplari(alicilar).items():
            adresler = [alici["eposta"] for alici in grup]
            ekler = _ekleri_hazirla(
                list(turler), dosyalar, uyarilar, ", ".join(adresler)
            )
            if not ekler:
                gonderimler.extend(
                    {
                        "alici": adres,
                        "basarili": False,
                        "message_id": None,
                        "message_ids": [],
                        "ekler": [],
                        "hata": "gönderilecek ek yok",
                    }
                    for adres in adresler
                )
                ozet.append(
                    {
                        "alicilar": adresler,
                        "ekler": [],
                        "message_id": None,
                        "basarili": False,
                        "hata": "gönderilecek ek yok",
                    }
                )
                continue

            gonderim_turleri = [_tur_adi(ek["content_type"]) for ek in ekler]
            sonuc = None
            if paket == "zip" and len(ekler) > 1:
                zip_adi = Path(ekler[0]["filename"]).stem + ".zip"
                zip_ek = _zip_ek_nesnesi(ekler, zip_adi)
                if (
                    _istek_boyutu(
                        adresler,
                        konu_metni(ay, yil, gonderim_turleri),
                        govde_metni(ay, yil),
                        [zip_ek],
                    )
                    <= limit
                ):
                    sonuc = _gruba_gonder(
                        oturum,
                        url,
                        anahtar,
                        grup,
                        ay,
                        yil,
                        list(turler),
                        [zip_ek],
                        limit,
                        zaman_asimi,
                        gonderim_turleri=gonderim_turleri,
                    )
                    uyarilar.append(
                        f"{', '.join(adresler)} için ekler ZIP olarak paketlendi "
                        f"({zip_adi})"
                    )
            if sonuc is None:
                sonuc = _gruba_gonder(
                    oturum,
                    url,
                    anahtar,
                    grup,
                    ay,
                    yil,
                    list(turler),
                    ekler,
                    limit,
                    zaman_asimi,
                )
            gonderimler.extend(sonuc["gonderimler"])
            ozet.extend(sonuc["ozet"])

    return {
        "basarili": all(gonderim["basarili"] for gonderim in gonderimler),
        "gonderimler": gonderimler,
        "uyarilar": uyarilar,
        "ozet": ozet,
    }
