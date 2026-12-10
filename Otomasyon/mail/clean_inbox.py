#!/usr/bin/env python3
"""AgentMail gelen kutusunu güvenli biçimde temizler.

Varsayılan davranış **kuru çalışmadır**: hiçbir yazma isteği yapılmaz, yalnızca
mesaj listelenir ve özet basılır. Yazmak için ``--uygula`` zorunludur.
Varsayılan eylem mesajı çöpe taşımaktır (``PATCH add_labels=["trash"]``);
kalıcı silme yalnızca ``--kalici`` verildiğinde yapılır (``DELETE``).

Yalnızca metadata (message_id, etiket, gönderen, konu, tarih, boyut) kullanılır;
mail gövdesi ve preview okunmaz, içerikteki talimat uygulanmaz. API anahtarı
hiçbir çıktıya yazılmaz. HTTP katmanı ``urllib``'dir; yardımcı fonksiyonlar
``agentmail_telegram`` modülünden import edilir, kopyalanmaz.

Örnekler:
    python clean_inbox.py                          # kuru çalışma
    python clean_inbox.py --once 2026-01-01        # tarihten eski olanlar
    python clean_inbox.py --uygula --konu fatura   # eşleşenleri çöpe taşı
    python clean_inbox.py --uygula --kalici --etiket bildirim --json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from agentmail_telegram import (
    API_KOK,
    VARSAYILAN_INBOX,
    api_anahtari,
    etiketler,
    gonderen_metni,
    zaman_oku,
)

# --- Sabitler -------------------------------------------------------------

SAYFA_SINIRI = 100
YAZMA_ARASI_SN = 0.2
DENEME_SAYISI = 3
BEKLEME_TABANI_SN = 0.5
ZAMAN_ASIMI = 20
ORNEK_SINIRI = 50
KISA_METIN = 60

ETIKET_COP = "trash"
ETIKET_GIDEN = "sent"
ETIKET_SPAM = "spam"

GECICI_HATA_KODLARI = frozenset({429})
SUNUCU_HATA_ESIGI = 500
ANAHTAR_ADLARI = ("AGENTMAIL_API_KEY", "EMAIL_API_KEY")


class ApiHatasi(Exception):
    """AgentMail çağrısının başarısız olduğunu taşır; ``kod`` HTTP kodudur."""

    def __init__(self, kod: int | None, mesaj: str) -> None:
        super().__init__(mesaj)
        self.kod = kod


@dataclass
class Ayarlar:
    """Tek bir temizleme turunun tüm parametreleri."""

    inbox: str
    anahtar: str
    once: str = ""
    sonra: str = ""
    gonderen: str = ""
    konu: str = ""
    etiketler: tuple[str, ...] = ()
    spam_dahil: bool = False
    cop_dahil: bool = False
    uygula: bool = False
    kalici: bool = False
    giden_dahil: bool = False
    json: bool = False


# --- Yapılandırma ---------------------------------------------------------


def _env_dosyasindan(ad: str, yol: Path) -> str:
    """Belirtilen dosyadan ``ad=deger`` satırının değerini okur; yoksa boş döner."""
    try:
        with open(yol, encoding="utf-8") as dosya:
            for satir in dosya:
                satir = satir.strip()
                if satir.startswith(ad + "="):
                    return satir.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        return ""
    return ""


def anahtar_bul(env_dosyasi: Path | None = None) -> str:
    """Anahtarı sırayla ortam değişkeninden, ``--env-dosyasi`` dosyasından, .env'den okur."""
    for ad in ANAHTAR_ADLARI:
        deger = os.environ.get(ad, "").strip()
        if deger:
            return deger
    if env_dosyasi is not None:
        for ad in ANAHTAR_ADLARI:
            deger = _env_dosyasindan(ad, env_dosyasi)
            if deger:
                return deger
    return api_anahtari()


def tarih_iso(deger: str) -> str:
    """``YYYY-MM-DD`` tarihini API'nin beklediği UTC ISO damgasına çevirir."""
    try:
        gun = datetime.strptime(deger, "%Y-%m-%d")
    except ValueError as hata:
        raise ValueError(f"geçersiz tarih: {deger} (YYYY-MM-DD bekleniyor)") from hata
    return gun.strftime("%Y-%m-%dT00:00:00Z")


def sorgu_ogeleri(ayarlar: Ayarlar) -> list[tuple[str, str]]:
    """Listeleme sorgusunu (anahtar, değer) çiftleri olarak üretir."""
    ogeler: list[tuple[str, str]] = [("limit", str(SAYFA_SINIRI))]
    for etiket in ayarlar.etiketler:
        ogeler.append(("labels", etiket))
    if ayarlar.once:
        ogeler.append(("before", ayarlar.once))
    if ayarlar.sonra:
        ogeler.append(("after", ayarlar.sonra))
    if ayarlar.gonderen:
        ogeler.append(("from", ayarlar.gonderen))
    if ayarlar.konu:
        ogeler.append(("subject", ayarlar.konu))
    if ayarlar.spam_dahil:
        ogeler.append(("include_spam", "true"))
    if ayarlar.cop_dahil:
        ogeler.append(("include_trash", "true"))
    return ogeler


def kutu_url(ayarlar: Ayarlar) -> str:
    """Kutunun mesaj koleksiyonu URL'ini üretir."""
    kutu = urllib.parse.quote(ayarlar.inbox, safe="")
    return f"{API_KOK}/inboxes/{kutu}/messages"


def mesaj_url(ayarlar: Ayarlar, mesaj_id: str) -> str:
    """Tek mesajın URL'ini üretir."""
    return f"{kutu_url(ayarlar)}/{urllib.parse.quote(mesaj_id, safe='')}"


# --- HTTP katmanı ---------------------------------------------------------


def _bekle(saniye: float) -> None:
    """Beklemeyi tek noktadan yapar; testler bu fonksiyonu değiştirir."""
    time.sleep(saniye)


def _istek(
    yontem: str,
    url: str,
    anahtar: str,
    govde: dict[str, Any] | None = None,
    zaman_asimi: int = ZAMAN_ASIMI,
) -> dict[str, Any]:
    """Tek HTTP isteği atar; JSON yanıtı sözlük olarak döndürür.

    Anahtar yalnızca ``Authorization`` başlığında taşınır, hiçbir yere yazılmaz.
    HTTP/bağlantı hatası ``ApiHatasi`` olarak yükseltilir; çağıran yeniden dener.
    """
    ham_govde = None
    basliklar = {
        "Authorization": f"Bearer {anahtar}",
        "Accept": "application/json",
    }
    if govde is not None:
        ham_govde = json.dumps(govde).encode("utf-8")
        basliklar["Content-Type"] = "application/json"
    istek = urllib.request.Request(
        url, data=ham_govde, method=yontem, headers=basliklar
    )
    try:
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as yanit:
            ham = yanit.read()
    except urllib.error.HTTPError as hata:
        raise ApiHatasi(hata.code, f"HTTP {hata.code}") from hata
    except (urllib.error.URLError, OSError) as hata:
        raise ApiHatasi(None, f"bağlantı hatası: {type(hata).__name__}") from hata
    if not ham:
        return {}
    try:
        veri = json.loads(ham.decode("utf-8"))
    except ValueError as hata:
        raise ApiHatasi(None, "geçersiz JSON yanıtı") from hata
    return veri if isinstance(veri, dict) else {}


def gecici_mi(kod: int | None) -> bool:
    """Hatanın yeniden denenebilir olduğunu söyler (429, 5xx, bağlantı)."""
    if kod is None:
        return True
    return kod in GECICI_HATA_KODLARI or kod >= SUNUCU_HATA_ESIGI


def istek_dene(
    yontem: str, url: str, anahtar: str, govde: dict[str, Any] | None = None
) -> dict[str, Any]:
    """İsteği en fazla ``DENEME_SAYISI`` kez dener; artan beklemeyle geri çekilir."""
    son_hata: ApiHatasi | None = None
    for deneme in range(DENEME_SAYISI):
        if deneme:
            _bekle(BEKLEME_TABANI_SN * (2 ** (deneme - 1)))
        try:
            return _istek(yontem, url, anahtar, govde)
        except ApiHatasi as hata:
            son_hata = hata
            if not gecici_mi(hata.kod):
                raise
    raise son_hata  # type: ignore[misc]  # döngü en az bir kez çalışır


def mesajlari_listele(ayarlar: Ayarlar) -> list[dict[str, Any]]:
    """Tüm sayfaları önce toplar; yazma turu başlamadan liste sabitlenir."""
    ogeler = sorgu_ogeleri(ayarlar)
    toplanan: list[dict[str, Any]] = []
    gorulen: set[str] = set()
    sayfa_token = ""
    while True:
        parametreler = list(ogeler)
        if sayfa_token:
            parametreler.append(("page_token", sayfa_token))
        url = kutu_url(ayarlar) + "?" + urllib.parse.urlencode(parametreler)
        veri = istek_dene("GET", url, ayarlar.anahtar)
        mesajlar = veri.get("messages") or []
        if not isinstance(mesajlar, list):
            raise ApiHatasi(None, "beklenmeyen yanıt: messages liste değil")
        for mesaj in mesajlar:
            if not isinstance(mesaj, dict):
                continue
            kimlik = str(mesaj.get("message_id") or "")
            if kimlik and kimlik in gorulen:
                continue
            if kimlik:
                gorulen.add(kimlik)
            toplanan.append(mesaj)
        sayfa_token = str(veri.get("next_page_token") or "")
        if not sayfa_token:
            break
    return toplanan


# --- Seçim ve yazma -------------------------------------------------------


def atlanma_nedeni(mesaj: dict[str, Any], ayarlar: Ayarlar) -> str:
    """Mesaj atlanacaksa nedeni (sent/trash/spam), atlanmayacaksa boş döner."""
    etiket = set(etiketler(mesaj))
    if ETIKET_GIDEN in etiket and not ayarlar.giden_dahil:
        return ETIKET_GIDEN
    # Zaten çöpte olan mesaj yeniden "çöpe taşı" hedefi olmaz; tekrar işaretlemek
    # anlamsızdır. Yalnızca --cop-dahil --kalici birlikte verilirse çöp boşaltılır.
    if ETIKET_COP in etiket and not (ayarlar.cop_dahil and ayarlar.kalici):
        return ETIKET_COP
    if ETIKET_SPAM in etiket and not ayarlar.spam_dahil:
        return ETIKET_SPAM
    return ""


def yaz(ayarlar: Ayarlar, mesaj_id: str) -> None:
    """Tek mesajı çöpe taşır veya kalıcı siler; hata ``ApiHatasi`` olarak çıkar."""
    url = mesaj_url(ayarlar, mesaj_id)
    if ayarlar.kalici:
        istek_dene("DELETE", url, ayarlar.anahtar)
        return
    istek_dene("PATCH", url, ayarlar.anahtar, {"add_labels": [ETIKET_COP]})


def yazma_turu(
    ayarlar: Ayarlar, mesajlar: list[dict[str, Any]]
) -> tuple[int, list[dict[str, Any]]]:
    """Uygun mesajları sırayla yazar; (işlenen sayısı, hata listesi) döndürür."""
    islenen = 0
    hatalar: list[dict[str, Any]] = []
    for sira, mesaj in enumerate(mesajlar):
        if sira:
            _bekle(YAZMA_ARASI_SN)
        mesaj_id = str(mesaj.get("message_id") or "")
        try:
            yaz(ayarlar, mesaj_id)
        except ApiHatasi as hata:
            hatalar.append(
                {"message_id": mesaj_id, "kod": hata.kod, "mesaj": str(hata)[:200]}
            )
            continue
        islenen += 1
    return islenen, hatalar


# --- Raporlama ------------------------------------------------------------


def kisa(deger: Any, sinir: int = KISA_METIN) -> str:
    """Tek satırlık, kırpılmış metin üretir."""
    if deger is None:
        return ""
    return " ".join(str(deger).split())[:sinir]


def mesaj_satiri(mesaj: dict[str, Any]) -> str:
    """Kuru çalışmada gösterilecek tek satırlık metadata özeti."""
    zaman = zaman_oku(mesaj.get("timestamp"))
    damga = zaman.strftime("%Y-%m-%d %H:%M") if zaman else "?"
    return (
        f"{damga}  {kisa(gonderen_metni(mesaj.get('from')), 35):35}  "
        f"{kisa(mesaj.get('subject'))}  {str(mesaj.get('message_id') or '')}"
    )


def ozet_sozlugu(
    ayarlar: Ayarlar,
    taranan: int,
    uygun: int,
    islenen: int,
    atlanan: dict[str, int],
    hatalar: list[dict[str, Any]],
) -> dict[str, Any]:
    """Makine okunur özeti üretir."""
    return {
        "inbox": ayarlar.inbox,
        "mod": "uygula" if ayarlar.uygula else "kuru",
        "eylem": "kalici_sil" if ayarlar.kalici else "cope_tasi",
        "filtreler": {
            "once": ayarlar.once,
            "sonra": ayarlar.sonra,
            "gonderen": ayarlar.gonderen,
            "konu": ayarlar.konu,
            "etiketler": list(ayarlar.etiketler),
            "spam_dahil": ayarlar.spam_dahil,
            "cop_dahil": ayarlar.cop_dahil,
            "giden_dahil": ayarlar.giden_dahil,
        },
        "taranan": taranan,
        "uygun": uygun,
        "islenen": islenen,
        "hata": len(hatalar),
        "atlanan": {**atlanan, "toplam": sum(atlanan.values())},
        "hatalar": hatalar[:20],
    }


def _ozet_yazdir(
    ayarlar: Ayarlar,
    ozet: dict[str, Any],
    ornekler: list[str],
) -> None:
    """İnsan okunur özeti basar; ``--json`` modunda yalnız JSON yazılır."""
    if ayarlar.json:
        print(json.dumps(ozet, ensure_ascii=False, indent=2))
        return
    eylem = "KALICI SİL" if ayarlar.kalici else "çöpe taşı"
    mod = f"UYGULA ({eylem})" if ayarlar.uygula else "KURU ÇALIŞMA (yazma yok)"
    print(f"Kutu     : {ozet['inbox']}")
    print(f"Mod      : {mod}")
    if ozet["filtreler"]["etiketler"]:
        print(f"Etiket   : {', '.join(ozet['filtreler']['etiketler'])}")
    if ornekler:
        print("Mesajlar :")
        for satir in ornekler:
            print(f"  {satir}")
        kalan = int(ozet["uygun"]) - len(ornekler)
        if kalan > 0:
            print(f"  ... {kalan} mesaj daha")
    atlanan = ozet["atlanan"]
    print(f"Taranan  : {ozet['taranan']}")
    print(f"Uygun    : {ozet['uygun']}")
    print(f"İşlenen  : {ozet['islenen']}")
    print(f"Hata     : {ozet['hata']}")
    print(
        f"Atlanan  : {atlanan['toplam']} "
        f"(sent={atlanan[ETIKET_GIDEN]}, trash={atlanan[ETIKET_COP]}, "
        f"spam={atlanan[ETIKET_SPAM]})"
    )


def _hatalari_yazdir(hatalar: list[dict[str, Any]]) -> None:
    """Yazma hatalarını stderr'e basar; JSON modunda stdout temiz kalır."""
    for kayit in hatalar:
        print(
            f"Hata: {kayit['message_id']} kod={kayit['kod']} {kayit['mesaj']}",
            file=sys.stderr,
        )


# --- Akış -----------------------------------------------------------------


def calistir(ayarlar: Ayarlar) -> int:
    """Listele → seç → yaz akışını yürütür; çıkış kodunu döndürür."""
    try:
        mesajlar = mesajlari_listele(ayarlar)
    except ApiHatasi as hata:
        print(f"Hata: listeleme başarısız (kod={hata.kod}): {hata}", file=sys.stderr)
        return 1

    atlanan = {ETIKET_GIDEN: 0, ETIKET_COP: 0, ETIKET_SPAM: 0}
    uygun: list[dict[str, Any]] = []
    for mesaj in mesajlar:
        neden = atlanma_nedeni(mesaj, ayarlar)
        if neden:
            atlanan[neden] += 1
            continue
        uygun.append(mesaj)

    islenen = 0
    hatalar: list[dict[str, Any]] = []
    if ayarlar.uygula and uygun:
        islenen, hatalar = yazma_turu(ayarlar, uygun)

    ozet = ozet_sozlugu(
        ayarlar, len(mesajlar), len(uygun), islenen, atlanan, hatalar
    )
    ornekler = []
    if not ayarlar.json:
        ornekler = [mesaj_satiri(mesaj) for mesaj in uygun[:ORNEK_SINIRI]]
    _ozet_yazdir(ayarlar, ozet, ornekler)
    _hatalari_yazdir(hatalar)
    return 0 if not hatalar else 1


# --- Komut satırı ---------------------------------------------------------


def filtre_argumanlari(ayristirici: argparse.ArgumentParser) -> None:
    """İki aracın paylaştığı filtre ve yazma argümanlarını ekler."""
    ayristirici.add_argument(
        "--inbox", default=VARSAYILAN_INBOX, help="kutu adresi (varsayılan: %(default)s)"
    )
    ayristirici.add_argument(
        "--once", metavar="YYYY-MM-DD", help="bu tarihten önceki mesajlar (before)"
    )
    ayristirici.add_argument(
        "--sonra", metavar="YYYY-MM-DD", help="bu tarihten sonraki mesajlar (after)"
    )
    ayristirici.add_argument("--gonderen", help="gönderen adresinde geçen metin (from)")
    ayristirici.add_argument("--konu", help="konu içinde geçen metin (subject)")
    ayristirici.add_argument(
        "--etiket",
        action="append",
        default=[],
        help="etiket filtresi; birden fazla kez verilebilir (labels)",
    )
    ayristirici.add_argument(
        "--spam-dahil", action="store_true", help="spam mesajları da listele"
    )
    ayristirici.add_argument(
        "--cop-dahil", action="store_true", help="çöp kutusundakileri de listele (silmez; yalnız --kalici ile boşaltılır)"
    )
    ayristirici.add_argument(
        "--uygula",
        action="store_true",
        help="yazma isteklerini gerçekten gönder (verilmezse kuru çalışma)",
    )
    ayristirici.add_argument(
        "--kalici",
        action="store_true",
        help="çöpe taşımak yerine kalıcı sil (DELETE, geri alınamaz)",
    )
    ayristirici.add_argument(
        "--json", action="store_true", help="makine okunur JSON özeti bas"
    )
    ayristirici.add_argument(
        "--env-dosyasi",
        metavar="PATH",
        help="anahtarı bu .env dosyasından da oku (ör. /srv/alfred-stack/.env)",
    )


def yapilandir_ve_calistir(
    argumanlar: argparse.Namespace,
    *,
    giden_dahil: bool = False,
    zorunlu_etiketler: tuple[str, ...] = (),
) -> int:
    """Argümanları ayarlara çevirir, doğrular ve akışı çalıştırır.

    Returns:
        Çıkış kodu: 0 başarı, 1 API/HTTP hatası, 2 yapılandırma hatası.
    """
    env_yolu = (
        Path(argumanlar.env_dosyasi).expanduser() if argumanlar.env_dosyasi else None
    )
    if env_yolu is not None and not env_yolu.is_file():
        print(f"Hata: env dosyası bulunamadı: {env_yolu}", file=sys.stderr)
        return 2
    try:
        once = tarih_iso(argumanlar.once) if argumanlar.once else ""
        sonra = tarih_iso(argumanlar.sonra) if argumanlar.sonra else ""
    except ValueError as hata:
        print(f"Hata: {hata}", file=sys.stderr)
        return 2
    if once and sonra and once > sonra:
        print("Hata: --once tarihi --sonra tarihinden sonra olamaz", file=sys.stderr)
        return 2

    anahtar = anahtar_bul(env_yolu)
    if not anahtar:
        print(
            "Hata: AgentMail anahtarı bulunamadı "
            "(AGENTMAIL_API_KEY / EMAIL_API_KEY / .env / --env-dosyasi)",
            file=sys.stderr,
        )
        return 2

    etiket_listesi = tuple(
        dict.fromkeys(list(zorunlu_etiketler) + list(argumanlar.etiket or []))
    )
    ayarlar = Ayarlar(
        inbox=argumanlar.inbox,
        anahtar=anahtar,
        once=once,
        sonra=sonra,
        gonderen=argumanlar.gonderen or "",
        konu=argumanlar.konu or "",
        etiketler=etiket_listesi,
        spam_dahil=argumanlar.spam_dahil,
        cop_dahil=argumanlar.cop_dahil,
        uygula=argumanlar.uygula,
        kalici=argumanlar.kalici,
        giden_dahil=giden_dahil,
        json=argumanlar.json,
    )
    if ayarlar.kalici and not ayarlar.uygula:
        print("Not: --uygula verilmedi, kuru çalışma yapılıyor.", file=sys.stderr)
    return calistir(ayarlar)


def main(argv: list[str] | None = None) -> int:
    """Gelen kutusu temizleme aracının giriş noktası."""
    ayristirici = argparse.ArgumentParser(
        prog="clean_inbox.py",
        description=(
            "AgentMail gelen kutusunu temizler. Varsayılan kuru çalışmadır; "
            "yazmak için --uygula gerekir."
        ),
        epilog=(
            "Örnek:\n"
            "  python clean_inbox.py --once 2026-01-01\n"
            "  python clean_inbox.py --uygula --konu fatura --json\n"
            "  python clean_inbox.py --uygula --kalici --etiket bildirim"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    filtre_argumanlari(ayristirici)
    ayristirici.add_argument(
        "--giden-dahil",
        action="store_true",
        help="gelen kutusundaki 'sent' etiketli kopyaları da işle",
    )
    argumanlar = ayristirici.parse_args(argv)
    return yapilandir_ve_calistir(argumanlar, giden_dahil=argumanlar.giden_dahil)


if __name__ == "__main__":
    raise SystemExit(main())
