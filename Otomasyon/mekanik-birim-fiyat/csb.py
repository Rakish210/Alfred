"""CSB YFK aylık makine tesisat birim fiyat PDF'ini keşfeder ve indirir.

Akış tamamen HTTP tabanlıdır; tarayıcı veya Playwright kullanılmaz.
Erişim beyanı düz HTML formu olarak kabul edilir, ardından ay sayfasındaki
``MEKANİK BİRİM FİYAT`` PDF bağlantısı bulunur ve bütünlük doğrulanarak indirilir.
"""

from __future__ import annotations

import hashlib
import os
import re
import time
import warnings
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import pymupdf
import requests
from urllib3.exceptions import InsecureRequestWarning

warnings.filterwarnings("ignore", category=InsecureRequestWarning)

# Türkçe karakter normalizasyonu; ay adı ve bağlantı metni karşılaştırmasında kullanılır.
_TR_HARF = str.maketrans(
    {
        "ı": "i",
        "İ": "i",
        "ş": "s",
        "Ş": "s",
        "ğ": "g",
        "Ğ": "g",
        "ü": "u",
        "Ü": "u",
        "ö": "o",
        "Ö": "o",
        "ç": "c",
        "Ç": "c",
        "â": "a",
        "Â": "a",
        "î": "i",
        "Î": "i",
        "û": "u",
        "Û": "u",
    }
)


class IndirmeHatasi(Exception):
    """Keşif, indirme veya bütünlük doğrulama başarısız olduğunda fırlatılır."""


class YayinlanmamisHata(Exception):
    """İstenen ay veya PDF bağlantısı henüz yayınlanmamışsa fırlatılır."""


def tr_normalize(metin: str) -> str:
    """Türkçe karakterleri ASCII karşılıklarına çevirip küçük harfe indirir."""
    return metin.translate(_TR_HARF).casefold()


def _oturum(ayarlar: dict[str, Any]) -> requests.Session:
    """CSB isteklerinde kullanılacak ortak HTTP oturumunu oluşturur."""
    kaynak = ayarlar["kaynak"]
    oturum = requests.Session()
    oturum.headers.update(
        {
            "User-Agent": kaynak["user_agent"],
            "Accept-Language": "tr,en;q=0.8",
        }
    )
    return oturum


def _baglantilar(html: str) -> list[tuple[str, str]]:
    """HTML içindeki ``<a href>`` bağlantılarını (href, ham metin) olarak döndürür."""
    desen = re.compile(r"<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", re.I | re.S)
    return [(m.group(1), m.group(2)) for m in desen.finditer(html)]


def _html_metni(ham: str) -> str:
    """HTML parçasını düz metne çevirir ve boşlukları tekleştirir."""
    import html as html_modulu

    return re.sub(r"\s+", " ", html_modulu.unescape(re.sub(r"<[^>]+>", " ", ham))).strip()


def beyani_kabul_et(oturum: requests.Session, ayarlar: dict[str, Any]) -> str:
    """Erişim beyanını kabul edip gerçek index sayfasının HTML'ini döndürür."""
    kaynak = ayarlar["kaynak"]
    index_url = kaynak["index_url"]
    zaman_asimi = kaynak["zaman_asimi_sn"]

    cevap = oturum.get(index_url, timeout=zaman_asimi)
    cevap.raise_for_status()
    eslesme = re.search(r'name="csb_csrf_token"\s+value="([^"]+)"', cevap.text)
    if not eslesme:
        if "yilina-ait" in cevap.text:
            return cevap.text
        raise IndirmeHatasi("Erişim beyanı sayfasında csb_csrf_token bulunamadı")

    govde = {
        "csb_csrf_token": eslesme.group(1),
        "hedef": urlparse(index_url).path,
        "dil": kaynak["dil"],
    }
    kabul = oturum.post(
        kaynak["kabul_url"],
        data=govde,
        headers={"Referer": index_url},
        timeout=zaman_asimi,
    )
    kabul.raise_for_status()
    if len(kabul.text) < 10_000:
        raise IndirmeHatasi(
            f"Erişim beyanı kabulünden sonra beklenen index sayfası gelmedi "
            f"({len(kabul.text)} bayt)"
        )
    return kabul.text


def ay_linki_bul(html: str, ay: str, yil: int) -> str:
    """Index HTML'inden verilen ay ve yıla ait ay sayfası bağlantısını seçer."""
    hedef = tr_normalize(ay)
    adaylar: list[tuple[int, str]] = []
    for href, ham_metin in _baglantilar(html):
        href_norm = tr_normalize(href)
        metin_norm = tr_normalize(_html_metni(ham_metin))
        if "yilina-ait" not in href_norm or str(yil) not in href_norm:
            continue
        if hedef in metin_norm:
            adaylar.append((2, href))
        elif hedef in href_norm:
            adaylar.append((1, href))

    if not adaylar:
        raise YayinlanmamisHata(f"{ay} {yil} ay sayfası bağlantısı bulunamadı")
    adaylar.sort(key=lambda ikili: ikili[0], reverse=True)
    return adaylar[0][1]


_MEKANIK_ANAHTARLARI = ("MEKAN", "MAKINE", "MAK-NE")


def _mekanik_birim_metni(metin: str) -> bool:
    """Metnin mekanik birim fiyat listesine ait olup olmadığını söyler."""
    return (
        "BIRIM" in metin
        and any(anahtar in metin for anahtar in _MEKANIK_ANAHTARLARI)
        and "RAYIC" not in metin
    )


def pdf_linki_bul(html: str, ay_url: str) -> tuple[str, str]:
    """Ay sayfasından mekanik birim fiyat PDF'ini ve seçim kuralını döndürür.

    Sırayla link metni, href ve tek PDF olma durumu denenir. Dönen ikinci değer
    ``metin``, ``href`` veya ``tek-pdf`` olur; log satırında kullanılır.
    """
    baglantilar = [
        (href, ham_metin)
        for href, ham_metin in _baglantilar(html)
        if ".pdf" in href.lower()
    ]

    for href, ham_metin in baglantilar:
        metin = tr_normalize(_html_metni(ham_metin)).upper()
        if _mekanik_birim_metni(metin):
            return urljoin(ay_url, href), "metin"

    for href, _ in baglantilar:
        if _mekanik_birim_metni(tr_normalize(href).upper()):
            return urljoin(ay_url, href), "href"

    if len(baglantilar) == 1:
        return urljoin(ay_url, baglantilar[0][0]), "tek-pdf"

    raise YayinlanmamisHata("Mekanik birim fiyat PDF bağlantısı bulunamadı")


def _pdf_baytlari(
    oturum: requests.Session,
    url: str,
    ayarlar: dict[str, Any],
    test_bayt: int | None,
) -> tuple[bytes, dict[str, str]]:
    """PDF'i TLS doğrulaması kapalı şekilde indirir; test için kesme uygulayabilir."""
    zaman_asimi = ayarlar["kaynak"]["zaman_asimi_sn"]
    cevap = oturum.get(url, verify=False, timeout=zaman_asimi, stream=True)
    cevap.raise_for_status()
    veri = cevap.content
    if test_bayt is not None:
        veri = veri[:test_bayt]
    return veri, dict(cevap.headers)


def _butunluk_dogrula(
    veri: bytes,
    basliklar: dict[str, str],
    ayarlar: dict[str, Any],
) -> dict[str, Any]:
    """İndirilen PDF'in boyut, imza, EOF ve sayfa bütünlüğünü doğrular."""
    esikler = ayarlar["esikler"]
    beklenen = basliklar.get("Content-Length")
    kodlama = basliklar.get("Content-Encoding")
    if beklenen is not None and not kodlama:
        if int(beklenen) != len(veri):
            raise IndirmeHatasi(
                f"Content-Length uyuşmuyor: beklenen {beklenen}, gelen {len(veri)}"
            )
    if not veri.startswith(b"%PDF-"):
        raise IndirmeHatasi("Dosya %PDF- imzasıyla başlamıyor")
    if b"%%EOF" not in veri[-1024:]:
        raise IndirmeHatasi("Dosyanın son 1024 baytında %%EOF bulunamadı")
    if len(veri) < esikler["min_pdf_boyut"]:
        raise IndirmeHatasi(
            f"Dosya çok küçük: {len(veri)} < {esikler['min_pdf_boyut']} bayt"
        )

    belge = pymupdf.open(stream=veri, filetype="pdf")
    try:
        if belge.page_count <= 0:
            raise IndirmeHatasi("PDF sayfa sayısı sıfır")
        sayfa_sayisi = belge.page_count
    finally:
        belge.close()

    return {
        "boyut": len(veri),
        "sayfa_sayisi": sayfa_sayisi,
        "sha256": hashlib.sha256(veri).hexdigest(),
    }


def pdf_getir(
    ay: str,
    yil: int,
    hedef_yol: Path,
    ayarlar: dict[str, Any],
    test_bayt: int | None = None,
) -> dict[str, Any]:
    """Belirtilen ayın mekanik birim fiyat PDF'ini indirip doğrular.

    Args:
        ay: Türkçe ay adı (ör. ``Aralık``).
        yil: Liste yılı.
        hedef_yol: PDF'in yazılacağı tam yol.
        ayarlar: Uygulama ayarları.
        test_bayt: Yalnızca test için indirilen bayt sayısını kısaltır.

    Returns:
        ``yol``, ``kaynak_url``, ``boyut``, ``sayfa_sayisi`` ve ``sha256``
        alanlarını taşıyan sözlük.

    Raises:
        YayinlanmamisHata: Ay veya PDF bağlantısı yoksa.
        IndirmeHatasi: İndirme veya bütünlük doğrulaması başarısızsa.
    """
    oturum = _oturum(ayarlar)
    index_html = beyani_kabul_et(oturum, ayarlar)
    ay_url = ay_linki_bul(index_html, ay, yil)

    ay_cevabi = oturum.get(ay_url, timeout=ayarlar["kaynak"]["zaman_asimi_sn"])
    ay_cevabi.raise_for_status()
    pdf_url, pdf_secim = pdf_linki_bul(ay_cevabi.text, ay_url)

    deneme_sayisi = ayarlar["esikler"]["indirme_deneme"]
    bekleme = ayarlar["esikler"]["indirme_bekleme_sn"]
    son_hata: str | None = None
    hedef_yol.parent.mkdir(parents=True, exist_ok=True)

    for deneme in range(1, deneme_sayisi + 1):
        gecici = hedef_yol.with_suffix(hedef_yol.suffix + ".part")
        try:
            veri, basliklar = _pdf_baytlari(oturum, pdf_url, ayarlar, test_bayt)
            bilgi = _butunluk_dogrula(veri, basliklar, ayarlar)
            gecici.write_bytes(veri)
            os.replace(gecici, hedef_yol)
            return {
                "yol": str(hedef_yol),
                "kaynak_url": pdf_url,
                "pdf_secim": pdf_secim,
                "boyut": bilgi["boyut"],
                "sayfa_sayisi": bilgi["sayfa_sayisi"],
                "sha256": bilgi["sha256"],
            }
        except (requests.RequestException, IndirmeHatasi, OSError) as hata:
            son_hata = str(hata)
            if gecici.exists():
                gecici.unlink(missing_ok=True)
            if deneme < deneme_sayisi:
                time.sleep(bekleme)

    raise IndirmeHatasi(
        f"PDF {deneme_sayisi} denemede indirilemedi. Son hata: {son_hata}"
    )
