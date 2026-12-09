"""Aylık CSB mekanik tesisat birim fiyat listesini uçtan uca çalıştırır.

Akış: keşif ve indirme → koordinat tabanlı ayrıştırma → doğrulama → manifest →
e-posta. Manifest posta durumunu alıcı bazında taşır; böylece kısmi gönderim
tekrarında yalnızca başarısız alıcılara yazılır ve indirme tekrarlanmaz.

Çalışma sonunda ortak `bildirim/tg_bildirim` modülüyle tek satır Telegram
bildirimi gönderilir: başarıda tek mesaj, ayın 5'inden sonraki hatalarda
nedenli mesaj; kuru çalışma ve her gün tekrarlanan "zaten tamam" sessizdir.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import platform
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import ayristirici
import csb
import excel
import posta

KOK = Path(__file__).resolve().parent


def _tg_bildirim_yukle() -> Any:
    """Ortak Telegram bildirim modülünü yükler; bulunamazsa ``None`` döndürür.

    Yerelde modül ``Otomasyon/bildirim`` altındadır; konteynerde aynı klasör
    ``/bildirim`` olarak salt okunur bağlanır. Modül yoksa görev çalışmaya
    devam eder, yalnız bildirim yapılmaz.
    """
    for aday in (KOK.parent / "bildirim", Path("/bildirim")):
        if not (aday / "tg_bildirim.py").exists():
            continue
        if str(aday) not in sys.path:
            sys.path.insert(0, str(aday))
        try:
            import tg_bildirim

            return tg_bildirim
        except ImportError:
            continue
    return None


tg_bildirim = _tg_bildirim_yukle()

ISTANBUL = ZoneInfo("Europe/Istanbul")


CIKIS_BASARILI = 0
CIKIS_INDIRME_HATASI = 1
CIKIS_YAPILANDIRMA = 2
CIKIS_YAYINLANMAMIS = 3
CIKIS_TEYIT_GEREKLI = 4
CIKIS_POSTA_HATASI = 5

AY_DOSYA_DESENI = re.compile(r"^(\d{4})-(\d{2})-")
MANIFEST_KLASOR = "manifest"

BILDIRIM_AY_GUNU = 5

_NEDENLER = {
    CIKIS_INDIRME_HATASI: "indirme/ayrıştırma hatası",
    CIKIS_YAPILANDIRMA: "yapılandırma hatası",
    CIKIS_YAYINLANMAMIS: "liste henüz yayınlanmamış",
    CIKIS_TEYIT_GEREKLI: "ayın 5'i geçti, liste bulunamadı",
    CIKIS_POSTA_HATASI: "e-posta gönderilemedi",
}

_BAGLAM: dict[str, Any] = {}


def _baglam_sifirla() -> None:
    """Her çalıştırmanın başında bildirim bağlamını varsayılana çeker."""
    _BAGLAM.clear()
    _BAGLAM.update(
        ay="",
        yil="",
        poz=0,
        alici_sayisi=0,
        kuru=False,
        herkese=False,
        is_yapildi=False,
        neden="",
    )


def _baglam(**degerler: Any) -> None:
    """Bildirim bağlamını verilen alanlarla günceller."""
    _BAGLAM.update(degerler)


def _simdi() -> datetime:
    """İstanbul saatini döndürür; testlerde yamalanabilir."""
    return datetime.now(ISTANBUL)


def _ay_metni() -> str:
    """Bildirimde kullanılacak ``Ay Yıl`` metnini üretir."""
    ay, yil = _BAGLAM.get("ay"), _BAGLAM.get("yil")
    if ay and yil:
        return f"{ay} {yil}"
    return "ay bilgisi yok"


def _neden(kod: int) -> str:
    """Çalışma bağlamındaki nedeni, yoksa çıkış kodunun karşılığını döndürür."""
    return _BAGLAM.get("neden") or _NEDENLER.get(kod, f"bilinmeyen hata ({kod})")


def _basari_bildirimi() -> None:
    """Tamamlanan veya yeniden gönderilen çalışma için tek satır mesaj yollar."""
    eylem = "yeniden gönderildi" if _BAGLAM.get("herkese") else "tamamlandı"
    metin = (
        f"✅ Mekanik birim fiyat {eylem}: {_ay_metni()} — "
        f"{_BAGLAM.get('poz', 0)} poz, {_BAGLAM.get('alici_sayisi', 0)} alıcı."
    )
    tg_bildirim.gonder(metin)


def _bildirim_gonder(kod: int) -> None:
    """Çalışma sonucuna göre Telegram bildirimini gönderir veya sessiz kalır."""
    if tg_bildirim is None or os.environ.get("ALFRED_BILDIRIM_KAPALI") == "1":
        return
    if _BAGLAM.get("kuru"):
        return
    if kod == 0:
        if _BAGLAM.get("is_yapildi"):
            _basari_bildirimi()
        return
    if _simdi().day < BILDIRIM_AY_GUNU:
        return
    tg_bildirim.gonder(
        f"❌ Mekanik birim fiyat tamamlanamadı: {_ay_metni()} — {_neden(kod)}"
    )



class YapilandirmaHatasi(Exception):
    """Ayarlar veya komut satırı geçersiz olduğunda fırlatılır."""


class _IsoFormatter(logging.Formatter):
    """Log zaman damgalarını İstanbul saatinde ISO 8601 olarak yazar."""

    def formatTime(self, kayit: logging.LogRecord, tarih_bicimi: str | None = None) -> str:
        return datetime.fromtimestamp(kayit.created, ISTANBUL).isoformat(
            timespec="seconds"
        )


def _argumanlari_ayristir(argv: list[str] | None = None) -> argparse.Namespace:
    """Komut satırı argümanlarını okur."""
    ayristirici_cli = argparse.ArgumentParser(
        description="Download and email the CSB monthly mechanical unit price list."
    )
    ayristirici_cli.add_argument(
        "--ay",
        default=None,
        help="Target month in YYYY-MM format (default: current month).",
    )
    ayristirici_cli.add_argument(
        "--kuru",
        action="store_true",
        help="Run without sending email.",
    )
    ayristirici_cli.add_argument(
        "--zorla",
        action="store_true",
        help="Re-download, reprocess and resend even if already completed.",
    )
    ayristirici_cli.add_argument(
        "--herkese",
        action="store_true",
        help=(
            "Mevcut doğrulanmış dosyalarla, teslim durumunu yok sayarak tüm "
            "alıcılara tam ek setini yeniden gönderir; yeniden indirme yapmaz."
        ),
    )
    return ayristirici_cli.parse_args(argv)


def _ayarlari_yukle() -> dict[str, Any]:
    """``ayarlar.json`` dosyasını okur."""
    yol = Path(__file__).with_name("ayarlar.json")
    try:
        with yol.open(encoding="utf-8") as dosya:
            return json.load(dosya)
    except (OSError, json.JSONDecodeError) as hata:
        raise YapilandirmaHatasi(f"ayarlar.json okunamadı: {hata}") from hata


def _ay_bilgisi(
    ayarlar: dict[str, Any], ay_metni: str | None
) -> tuple[int, int, str, str]:
    """``YYYY-MM`` metnini yıl, ay no, Türkçe ad ve ASCII ada çevirir."""
    if ay_metni is None:
        simdi = datetime.now(ISTANBUL)
        yil, ay_no = simdi.year, simdi.month
    else:
        eslesme = re.fullmatch(r"(\d{4})-(\d{2})", ay_metni.strip())
        if not eslesme:
            raise YapilandirmaHatasi(
                f"--ay değeri YYYY-MM biçiminde olmalı: {ay_metni!r}"
            )
        yil, ay_no = int(eslesme.group(1)), int(eslesme.group(2))

    for kayit in ayarlar["aylar"]:
        if kayit["no"] == ay_no:
            return yil, ay_no, kayit["ad"], kayit["ascii"]
    raise YapilandirmaHatasi(f"Geçersiz ay numarası: {ay_no}")


def _veri_dizini(ayarlar: dict[str, Any]) -> Path:
    """Veri dizinini ortam değişkeni veya platform varsayılanından seçer."""
    ortam = os.environ.get("ALFRED_VERI", "").strip()
    if ortam:
        return Path(ortam)
    anahtar = "windows" if platform.system() == "Windows" else "linux"
    return Path(ayarlar["yollar"][anahtar])


def _gunluk_kur(yol: Path) -> logging.Logger:
    """Dosyaya ve konsola ISO zaman damgalı log yazan logger oluşturur."""
    # Windows konsolu cp1252 olabilir; Türkçe log satırı UnicodeEncodeError
    # fırlatmasın diye konsol akışını UTF-8'e çevir.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    kayitci = logging.getLogger("mekanik-birim-fiyat")
    kayitci.setLevel(logging.INFO)
    kayitci.handlers.clear()
    bicim = _IsoFormatter("%(asctime)s %(levelname)s %(message)s")

    dosya = logging.FileHandler(yol, encoding="utf-8")
    dosya.setFormatter(bicim)
    kayitci.addHandler(dosya)

    konsol = logging.StreamHandler(sys.stdout)
    konsol.setFormatter(bicim)
    kayitci.addHandler(konsol)
    return kayitci


def _dosya_yollari(veri: Path, yil: int, ay_no: int) -> tuple[Path, Path, Path, Path]:
    """Ay için PDF, JSON, Excel ve manifest yollarını üretir.

    Manifestler veri kökünde değil ``manifest/`` alt klasöründe tutulur; böylece
    ay dosyaları ile durum kayıtları birbirine karışmaz.
    """
    kok = f"{yil}-{ay_no:02d}"
    return (
        veri / f"{kok}-mekanik-birim-fiyat.pdf",
        veri / f"{kok}-mekanik-birim-fiyat.json",
        veri / f"{kok}-mekanik-birim-fiyat.xlsx",
        veri / MANIFEST_KLASOR / f"{kok}-manifest.json",
    )


def _sha256(yol: Path) -> str:
    """Bir dosyanın SHA-256 özetini döndürür."""
    ozet = hashlib.sha256()
    with yol.open("rb") as dosya:
        for parca in iter(lambda: dosya.read(1 << 20), b""):
            ozet.update(parca)
    return ozet.hexdigest()


def _manifest_oku(yol: Path) -> dict[str, Any] | None:
    """Manifest dosyasını okur; yoksa veya bozuksa ``None`` döndürür."""
    if not yol.exists():
        return None
    try:
        return json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _dosyalar_gecerli(
    manifest: dict[str, Any] | None,
    pdf_yolu: Path,
    json_yolu: Path,
    ayarlar: dict[str, Any],
) -> bool:
    """Mevcut PDF/JSON çiftinin manifest ile tutarlı olduğunu doğrular."""
    if manifest is None or not (pdf_yolu.exists() and json_yolu.exists()):
        return False
    if int(manifest.get("poz_sayisi", 0)) < ayarlar["esikler"]["min_poz"]:
        return False
    try:
        icerik = json.loads(json_yolu.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    if int(icerik.get("kayit_sayisi", 0)) != int(manifest.get("poz_sayisi", 0)):
        return False
    kayitlar = icerik.get("kayitlar") or []
    # Eski şema yalnızca "bolum" içeriyordu. Bölüm/kategori/altkategori
    # alanları yoksa JSON geçerli sayılmaz ve normal akış PDF'i yeniden ayrıştırır.
    if not kayitlar or any(
        "bolum" not in kayit
        or "kategori" not in kayit
        or "altkategori" not in kayit
        for kayit in kayitlar
    ):
        return False
    return manifest.get("pdf_sha256") == _sha256(pdf_yolu)


def _excel_gecerli(manifest: dict[str, Any] | None, excel_yolu: Path) -> bool:
    """Mevcut Excel'in manifestteki ``excel_sha256`` ile eşleştiğini doğrular."""
    if manifest is None or not excel_yolu.exists():
        return False
    beklenen = manifest.get("excel_sha256")
    if not beklenen:
        return False
    return beklenen == _sha256(excel_yolu)


def _manifest_excel_guncelle(
    manifest_yolu: Path, excel_bilgi: dict[str, Any]
) -> None:
    """Mevcut manifeste Excel özeti ve boyutunu posta bloğunu bozmadan ekler."""
    manifest = _manifest_oku(manifest_yolu)
    if manifest is None:
        return
    manifest["excel_sha256"] = excel_bilgi["sha256"]
    manifest["excel_boyut"] = excel_bilgi["boyut"]
    manifest_yolu.parent.mkdir(parents=True, exist_ok=True)
    manifest_yolu.write_text(
        json.dumps(manifest, ensure_ascii=True, indent=2),
        encoding="utf-8",
    )


def _excel_uret(
    json_yolu: Path,
    excel_yolu: Path,
    ay_no: int,
    yil: int,
    manifest_yolu: Path,
    kayitci: logging.Logger,
) -> dict[str, Any] | int:
    """JSON'dan Excel üretir; hata durumunda çıkış kodunu döndürür."""
    try:
        bilgi = excel.excel_uret(json_yolu, excel_yolu, ay_no, yil)
    except (excel.ExcelHatasi, OSError, ValueError, KeyError) as hata:
        kayitci.error("Excel üretilemedi: %s", hata)
        return CIKIS_INDIRME_HATASI
    kayitci.info(
        "Excel üretildi: %s, %d satır, %d bayt",
        bilgi["sayfa"],
        bilgi["satir"],
        bilgi["boyut"],
    )
    _manifest_excel_guncelle(manifest_yolu, bilgi)
    return bilgi


def _bos_posta(ayarlar: dict[str, Any]) -> dict[str, Any]:
    """Hiçbir alıcıya gönderilmemiş boş posta durumunu üretir."""
    return {
        "gonderildi": False,
        "zaman": None,
        "alici_durumu": {
            alici["eposta"]: {
                "basarili": False,
                "ekler": [],
                "message_id": None,
                "message_ids": [],
                "hata": None,
            }
            for alici in ayarlar["alici"]
        },
    }


def _json_yaz(
    json_yolu: Path,
    ay: str,
    yil: int,
    pdf_bilgi: dict[str, Any],
    sonuc: dict[str, Any],
) -> None:
    """Ayrıştırma sonucunu JSON dosyasına yazar."""
    icerik = {
        "ay": ay,
        "yil": yil,
        "kaynak_url": pdf_bilgi["kaynak_url"],
        "pdf_sha256": pdf_bilgi["sha256"],
        "kayit_sayisi": len(sonuc["kayitlar"]),
        "kayitlar": sonuc["kayitlar"],
    }
    json_yolu.write_text(
        json.dumps(icerik, ensure_ascii=True, indent=2),
        encoding="utf-8",
    )


def _manifest_yaz(
    manifest_yolu: Path,
    pdf_bilgi: dict[str, Any],
    dogrulama: dict[str, Any],
    uyarilar: list[str],
    kuru: bool,
    posta_durumu: dict[str, Any],
    excel_bilgi: dict[str, Any] | None = None,
) -> None:
    """Manifest dosyasını indirme, doğrulama ve posta durumuyla yazar."""
    manifest = {
        "kaynak_url": pdf_bilgi["kaynak_url"],
        "indirme_zamani": datetime.now(ISTANBUL).isoformat(timespec="seconds"),
        "pdf_sha256": pdf_bilgi["sha256"],
        "pdf_boyut": pdf_bilgi["boyut"],
        "sayfa_sayisi": pdf_bilgi["sayfa_sayisi"],
        "poz_sayisi": dogrulama["json_toplam"],
        "eksik_pozlar": dogrulama["eksik_pozlar"],
        "ham_fark": dogrulama["ham_fark"],
        "uyarilar": uyarilar,
        "kuru": kuru,
        "posta": posta_durumu,
    }
    if excel_bilgi is not None:
        manifest["excel_sha256"] = excel_bilgi["sha256"]
        manifest["excel_boyut"] = excel_bilgi["boyut"]
    manifest_yolu.parent.mkdir(parents=True, exist_ok=True)
    manifest_yolu.write_text(
        json.dumps(manifest, ensure_ascii=True, indent=2),
        encoding="utf-8",
    )


def _manifest_posta_guncelle(
    manifest_yolu: Path,
    posta_durumu: dict[str, Any],
    kuru: bool,
) -> None:
    """Mevcut manifestte yalnızca posta ve kuru alanlarını günceller."""
    manifest = _manifest_oku(manifest_yolu)
    if manifest is None:
        raise YapilandirmaHatasi("Posta durumu güncellenecek manifest bulunamadı")
    manifest["posta"] = posta_durumu
    manifest["kuru"] = kuru
    manifest_yolu.parent.mkdir(parents=True, exist_ok=True)
    manifest_yolu.write_text(
        json.dumps(manifest, ensure_ascii=True, indent=2),
        encoding="utf-8",
    )


def _ay_gruplari(veri: Path) -> dict[tuple[int, int], list[Path]]:
    """Veri dizinindeki ay dosyalarını (yıl, ay) anahtarıyla gruplar."""
    gruplar: dict[tuple[int, int], list[Path]] = {}
    kaynaklar = [
        (veri, "*-mekanik-birim-fiyat.pdf"),
        (veri, "*-mekanik-birim-fiyat.json"),
        (veri, "*-mekanik-birim-fiyat.xlsx"),
        (veri / MANIFEST_KLASOR, "*-manifest.json"),
    ]
    for klasor, desen in kaynaklar:
        if not klasor.exists():
            continue
        for yol in klasor.glob(desen):
            eslesme = AY_DOSYA_DESENI.match(yol.name)
            if eslesme:
                anahtar = (int(eslesme.group(1)), int(eslesme.group(2)))
                gruplar.setdefault(anahtar, []).append(yol)
    return gruplar


def _eski_aylari_temizle(veri: Path, ayarlar: dict[str, Any], kayitci: logging.Logger) -> None:
    """En yeni ``rolling_ay`` ay dışındaki PDF/JSON/manifest dosyalarını siler."""
    gruplar = _ay_gruplari(veri)
    anahtarlar = sorted(gruplar)
    sinir = ayarlar["esikler"]["rolling_ay"]
    for anahtar in anahtarlar[:-sinir] if len(anahtarlar) > sinir else []:
        for yol in gruplar[anahtar]:
            yol.unlink(missing_ok=True)
            kayitci.info("Eski dosya silindi: %s", yol.name)


def _indir(
    ay: str,
    yil: int,
    pdf_yolu: Path,
    ayarlar: dict[str, Any],
    kayitci: logging.Logger,
) -> dict[str, Any] | int:
    """PDF'i indirir; hata durumunda çıkış kodunu döndürür."""
    try:
        return csb.pdf_getir(ay, yil, pdf_yolu, ayarlar)
    except csb.YayinlanmamisHata as hata:
        kayitci.warning("Liste henüz yayınlanmamış: %s", hata)
        if datetime.now(ISTANBUL).day >= 5:
            kayitci.error(
                "ALFRED_TEYIT_GEREKLI: ayın 5'i geçtiği halde liste bulunamadı"
            )
            return CIKIS_TEYIT_GEREKLI
        return CIKIS_YAYINLANMAMIS
    except csb.IndirmeHatasi as hata:
        kayitci.error("İndirme hatası: %s", hata)
        return CIKIS_INDIRME_HATASI


def _ayristir_ve_dogrula(
    pdf_yolu: Path,
    ayarlar: dict[str, Any],
    kayitci: logging.Logger,
) -> tuple[dict[str, Any], dict[str, Any]] | int:
    """PDF'i ayrıştırır ve doğrular; hata durumunda çıkış kodunu döndürür."""
    try:
        sonuc = ayristirici.ayristir(pdf_yolu, ayarlar)
        dogrulama = ayristirici.dogrula(sonuc["kayitlar"], pdf_yolu, ayarlar)
    except (ayristirici.AyristirmaHatasi, RuntimeError, ValueError) as hata:
        kayitci.error("Ayrıştırma hatası: %s", hata)
        return CIKIS_INDIRME_HATASI

    for uyari in sonuc["uyarilar"] + dogrulama["uyarilar"]:
        kayitci.warning(uyari)
    kayitci.info(
        "Ayrıştırma: %d kayıt (%d türetilmiş), %d bölüm, %d kategori, %d altkategori, "
        "%d boş fiyat, %d düşük fiyat, tablo farkı %d, ham fark %d",
        dogrulama["json_toplam"],
        dogrulama["json_turetilmis"],
        dogrulama["bolum_sayisi"],
        dogrulama["kategori_sayisi"],
        dogrulama["altkategori_sayisi"],
        dogrulama["bos_fiyat"],
        dogrulama["dusuk_fiyat"],
        dogrulama["eksik_pozlar"],
        dogrulama["ham_fark"],
    )
    if not dogrulama["basarili"]:
        kayitci.error(
            "Doğrulama başarısız: tablo farkı %d, gerçek eksik %d, kayıt %d",
            dogrulama["eksik_pozlar"],
            len(dogrulama["gercek_eksik"]),
            dogrulama["json_toplam"],
        )
        return CIKIS_INDIRME_HATASI
    return sonuc, dogrulama


def _bekleyen_alicilar(
    posta_durumu: dict[str, Any], ayarlar: dict[str, Any]
) -> list[dict[str, Any]]:
    """Beklenen ek türleri eksik olan alıcıları eksik türlerle döndürür.

    Her alıcı kopyası yalnızca henüz teslim edilmemiş ek türlerini taşır;
    böylece kısmi tekrar çalışmasında önceden gönderilmiş ekler yeniden
    gönderilmez.
    """
    durum = posta_durumu.get("alici_durumu", {})
    bekleyen: list[dict[str, Any]] = []
    for alici in ayarlar["alici"]:
        teslim = set(durum.get(alici["eposta"], {}).get("ekler") or [])
        eksik = [tur for tur in alici.get("ekler", []) if tur not in teslim]
        if eksik:
            bekleyen.append({**alici, "ekler": eksik})
    return bekleyen


def _posta_durumunu_birlestir(
    posta_durumu: dict[str, Any],
    sonuc: dict[str, Any],
    ayarlar: dict[str, Any],
) -> dict[str, Any]:
    """Gönderim sonucunu alıcı bazında mevcut posta durumuna işler.

    Teslim edilen ek türleri önceki kayıtla birleştirilir; böylece kısmi
    yeniden gönderimde daha önce teslim edilmiş ekler manifestten düşmez.
    """
    alici_durumu = {
        eposta: dict(durum)
        for eposta, durum in posta_durumu.get("alici_durumu", {}).items()
    }
    beklenen = {
        alici["eposta"]: alici.get("ekler", []) for alici in ayarlar["alici"]
    }

    for gonderim in sonuc["gonderimler"]:
        eposta = gonderim["alici"]
        onceki = alici_durumu.get(eposta, {})
        onceki_ekler = list(onceki.get("ekler") or [])
        teslim = onceki_ekler + [
            tur for tur in gonderim.get("ekler", []) if tur not in onceki_ekler
        ]
        mesaj_idleri = list(onceki.get("message_ids") or [])
        mesaj_idleri.extend(gonderim.get("message_ids") or [])
        alici_durumu[eposta] = {
            "basarili": all(tur in teslim for tur in beklenen.get(eposta, [])),
            "ekler": teslim,
            "message_id": mesaj_idleri[0] if mesaj_idleri else None,
            "message_ids": mesaj_idleri,
            "hata": gonderim.get("hata"),
        }

    gonderildi = all(
        alici_durumu.get(alici["eposta"], {}).get("basarili")
        for alici in ayarlar["alici"]
    )
    return {
        "gonderildi": gonderildi,
        "zaman": (
            datetime.now(ISTANBUL).isoformat(timespec="seconds")
            if gonderildi
            else None
        ),
        "alici_durumu": alici_durumu,
    }


def _posta_dene(
    ayarlar: dict[str, Any],
    ay: str,
    yil: int,
    pdf_yolu: Path,
    json_yolu: Path,
    excel_yolu: Path | None,
    alicilar: list[dict[str, Any]],
    kayitci: logging.Logger,
) -> tuple[int, dict[str, Any] | None]:
    """E-postayı dener; çıkış kodu ve varsa gönderim sonucunu döndürür."""
    degisken = ayarlar["posta"]["api_key_env"]
    if not os.environ.get(degisken, "").strip():
        kayitci.error("%s tanımlı değil; e-posta gönderilemedi", degisken)
        return CIKIS_YAPILANDIRMA, None

    try:
        sonuc = posta.gonder(
            ayarlar,
            ay,
            yil,
            pdf_yolu,
            json_yolu,
            excel_yolu,
            hedef_alicilar=alicilar,
        )
    except posta.PostaHatasi as hata:
        kayitci.error("Posta hatası: %s", hata)
        return CIKIS_POSTA_HATASI, None

    for uyari in sonuc["uyarilar"]:
        kayitci.warning(uyari)
    for kayit in sonuc.get("ozet", []):
        adresler = ", ".join(kayit["alicilar"])
        if kayit["basarili"]:
            kayitci.info(
                "Posta gönderildi: %d alıcı [%s] ekler=%s message_id=%s",
                len(kayit["alicilar"]),
                adresler,
                "+".join(kayit["ekler"]),
                kayit["message_id"] or "-",
            )
        else:
            kayitci.error(
                "Posta başarısız: %d alıcı [%s] ekler=%s hata=%s",
                len(kayit["alicilar"]),
                adresler,
                "+".join(kayit["ekler"]) or "-",
                kayit["hata"],
            )
    return (CIKIS_BASARILI if sonuc["basarili"] else CIKIS_POSTA_HATASI), sonuc


def _posta_asamasi(
    ayarlar: dict[str, Any],
    ay: str,
    yil: int,
    pdf_yolu: Path,
    json_yolu: Path,
    excel_yolu: Path | None,
    manifest_yolu: Path,
    manifest: dict[str, Any],
    kayitci: logging.Logger,
) -> int:
    """Bekleyen alıcılara gönderir ve manifestteki posta durumunu günceller."""
    posta_durumu = manifest.get("posta") or _bos_posta(ayarlar)
    bekleyen = _bekleyen_alicilar(posta_durumu, ayarlar)

    if not bekleyen:
        if not posta_durumu.get("gonderildi"):
            posta_durumu = _posta_durumunu_birlestir(
                posta_durumu, {"gonderimler": []}, ayarlar
            )
            _manifest_posta_guncelle(manifest_yolu, posta_durumu, kuru=False)
        kayitci.info("Tüm alıcılara posta daha önce gönderilmiş")
        return CIKIS_BASARILI

    kayitci.info(
        "Posta gönderilecek alıcılar: %s",
        ", ".join(alici["eposta"] for alici in bekleyen),
    )
    kod, sonuc = _posta_dene(
        ayarlar, ay, yil, pdf_yolu, json_yolu, excel_yolu, bekleyen, kayitci
    )
    if sonuc is None:
        if kod == CIKIS_POSTA_HATASI:
            _baglam(neden=_NEDENLER[CIKIS_POSTA_HATASI])
        return kod

    posta_durumu = _posta_durumunu_birlestir(posta_durumu, sonuc, ayarlar)
    _manifest_posta_guncelle(manifest_yolu, posta_durumu, kuru=False)
    if kod == CIKIS_BASARILI:
        _baglam(is_yapildi=True)
        kayitci.info("Çalışma tamamlandı")
    else:
        _baglam(neden=_NEDENLER[CIKIS_POSTA_HATASI])
    return kod


def _beklenen_ekler(ayarlar: dict[str, Any]) -> list[str]:
    """Tüm alıcıların istediği ek türlerini ilk görülme sırasıyla döndürür."""
    turler: list[str] = []
    for alici in ayarlar["alici"]:
        for tur in alici.get("ekler", []):
            if tur not in turler:
                turler.append(tur)
    return turler


def _herkese_gonder(
    ayarlar: dict[str, Any],
    ay: str,
    yil: int,
    ay_no: int,
    pdf_yolu: Path,
    json_yolu: Path,
    excel_yolu: Path,
    manifest_yolu: Path,
    kayitci: logging.Logger,
) -> int:
    """Teslim durumunu yok sayarak tüm alıcılara mevcut dosyaları yeniden gönderir.

    Geçerli PDF/JSON yoksa indirme yapmadan hata döndürür. Excel geçerli
    değilse yalnızca hazır JSON'dan yeniden üretilir; indirme yapılmaz.
    Manifestteki posta kaydı sıfırlanır ve bekleyen liste tüm alıcılar olur.
    """
    manifest = _manifest_oku(manifest_yolu)
    if not _dosyalar_gecerli(manifest, pdf_yolu, json_yolu, ayarlar):
        kayitci.error("--herkese için geçerli PDF/JSON yok; yeniden indirme yapılmadı")
        return CIKIS_INDIRME_HATASI

    if not _excel_gecerli(manifest, excel_yolu):
        excel_bilgi = _excel_uret(
            json_yolu,
            excel_yolu,
            ay_no,
            yil,
            manifest_yolu,
            kayitci,
        )
        if isinstance(excel_bilgi, int):
            return excel_bilgi
        _baglam(is_yapildi=True, poz=int(manifest.get("poz_sayisi", 0)))

    _manifest_posta_guncelle(manifest_yolu, _bos_posta(ayarlar), kuru=False)
    kayitci.info(
        "Herkese yeniden gönderim: %d alıcı, ekler=%s",
        len(ayarlar["alici"]),
        ",".join(_beklenen_ekler(ayarlar)),
    )
    guncel = _manifest_oku(manifest_yolu) or {}
    return _posta_asamasi(
        ayarlar,
        ay,
        yil,
        pdf_yolu,
        json_yolu,
        excel_yolu,
        manifest_yolu,
        guncel,
        kayitci,
    )


def _calistir(argv: list[str] | None = None) -> int:
    """Ana akışı yürütür ve çıkış kodunu döndürür (bildirim yapmaz)."""
    argumanlar = _argumanlari_ayristir(argv)
    _baglam(kuru=argumanlar.kuru, herkese=argumanlar.herkese)
    if argumanlar.herkese and argumanlar.kuru:
        print(
            "Yapılandırma hatası: --herkese ile --kuru birlikte kullanılamaz",
            file=sys.stderr,
        )
        return CIKIS_YAPILANDIRMA
    if argumanlar.herkese and argumanlar.zorla:
        print(
            "Yapılandırma hatası: --herkese ile --zorla birlikte kullanılamaz",
            file=sys.stderr,
        )
        return CIKIS_YAPILANDIRMA
    try:
        ayarlar = _ayarlari_yukle()
        yil, ay_no, ay, _ = _ay_bilgisi(ayarlar, argumanlar.ay)
    except YapilandirmaHatasi as hata:
        print(f"Yapılandırma hatası: {hata}", file=sys.stderr)
        return CIKIS_YAPILANDIRMA

    _baglam(ay=ay, yil=yil, alici_sayisi=len(ayarlar["alici"]))
    veri = _veri_dizini(ayarlar)
    veri.mkdir(parents=True, exist_ok=True)
    log_yolu = veri / ayarlar["yollar"]["log_alt"] / f"mekanik-{yil}-{ay_no:02d}.log"
    log_yolu.parent.mkdir(parents=True, exist_ok=True)
    kayitci = _gunluk_kur(log_yolu)
    kayitci.info(
        "Çalışma başladı: %s %d (kuru=%s, zorla=%s)",
        ay,
        yil,
        argumanlar.kuru,
        argumanlar.zorla,
    )

    pdf_yolu, json_yolu, excel_yolu, manifest_yolu = _dosya_yollari(veri, yil, ay_no)
    manifest = _manifest_oku(manifest_yolu)
    _baglam(poz=int((manifest or {}).get("poz_sayisi", 0)))

    if argumanlar.herkese:
        return _herkese_gonder(
            ayarlar,
            ay,
            yil,
            ay_no,
            pdf_yolu,
            json_yolu,
            excel_yolu,
            manifest_yolu,
            kayitci,
        )

    if not argumanlar.zorla and _dosyalar_gecerli(
        manifest, pdf_yolu, json_yolu, ayarlar
    ):
        if not _excel_gecerli(manifest, excel_yolu):
            excel_bilgi = _excel_uret(
                json_yolu,
                excel_yolu,
                ay_no,
                yil,
                manifest_yolu,
                kayitci,
            )
            if isinstance(excel_bilgi, int):
                return excel_bilgi
            _baglam(is_yapildi=True, poz=int(manifest.get("poz_sayisi", 0)))
            manifest = _manifest_oku(manifest_yolu) or manifest
        posta_durumu = manifest.get("posta") or _bos_posta(ayarlar)
        bekleyen = _bekleyen_alicilar(posta_durumu, ayarlar)
        if not bekleyen:
            kayitci.info("Bu ay zaten tamamlanmış; yeniden işlem yapılmadı")
            if not posta_durumu.get("gonderildi"):
                posta_durumu = _posta_durumunu_birlestir(
                    posta_durumu, {"gonderimler": []}, ayarlar
                )
                _manifest_posta_guncelle(manifest_yolu, posta_durumu, kuru=False)
            return CIKIS_BASARILI
        if argumanlar.kuru:
            kayitci.info(
                "Dosyalar hazır; kuru modda gönderim yapılmadı. "
                "Bekleyen alıcılar: %s",
                ", ".join(alici["eposta"] for alici in bekleyen),
            )
            return CIKIS_BASARILI
        if posta_durumu.get("gonderildi"):
            posta_durumu = _posta_durumunu_birlestir(
                posta_durumu, {"gonderimler": []}, ayarlar
            )
            _manifest_posta_guncelle(manifest_yolu, posta_durumu, kuru=False)
            manifest = {**manifest, "posta": posta_durumu}
        kayitci.info(
            "Dosyalar hazır; yalnızca bekleyen posta gönderilecek: %s",
            ", ".join(alici["eposta"] for alici in bekleyen),
        )
        return _posta_asamasi(
            ayarlar,
            ay,
            yil,
            pdf_yolu,
            json_yolu,
            excel_yolu,
            manifest_yolu,
            manifest,
            kayitci,
        )

    pdf_bilgi = _indir(ay, yil, pdf_yolu, ayarlar, kayitci)
    if isinstance(pdf_bilgi, int):
        return pdf_bilgi
    kayitci.info(
        "PDF indirildi: %d bayt, %d sayfa, sha256=%s",
        pdf_bilgi["boyut"],
        pdf_bilgi["sayfa_sayisi"],
        pdf_bilgi["sha256"],
    )
    kayitci.info(
        "PDF seçimi: %s (%s)",
        pdf_bilgi.get("pdf_secim", "bilinmiyor"),
        pdf_bilgi["kaynak_url"],
    )

    sonuc = _ayristir_ve_dogrula(pdf_yolu, ayarlar, kayitci)
    if isinstance(sonuc, int):
        return sonuc
    ayristirma, dogrulama = sonuc

    _json_yaz(json_yolu, ay, yil, pdf_bilgi, ayristirma)
    excel_bilgi = _excel_uret(
        json_yolu,
        excel_yolu,
        ay_no,
        yil,
        manifest_yolu,
        kayitci,
    )
    if isinstance(excel_bilgi, int):
        return excel_bilgi
    _baglam(is_yapildi=True, poz=dogrulama["json_toplam"])
    uyarilar = ayristirma["uyarilar"] + dogrulama["uyarilar"]
    if argumanlar.kuru and manifest and manifest.get("posta"):
        posta_durumu = manifest["posta"]
        kayitci.info("Kuru çalışma: mevcut posta kaydı korunuyor")
    else:
        posta_durumu = _bos_posta(ayarlar)
    _manifest_yaz(
        manifest_yolu,
        pdf_bilgi,
        dogrulama,
        uyarilar,
        argumanlar.kuru,
        posta_durumu,
        excel_bilgi,
    )
    kayitci.info("JSON, Excel ve manifest yazıldı: %s", json_yolu.name)

    if argumanlar.kuru:
        kayitci.info("Kuru çalışma: e-posta gönderilmedi")
        return CIKIS_BASARILI

    _eski_aylari_temizle(veri, ayarlar, kayitci)
    guncel = _manifest_oku(manifest_yolu) or {}
    return _posta_asamasi(
        ayarlar,
        ay,
        yil,
        pdf_yolu,
        json_yolu,
        excel_yolu,
        manifest_yolu,
        guncel,
        kayitci,
    )


def main(argv: list[str] | None = None) -> int:
    """Komut satırı giriş noktası; çalıştırır, sonucu bildirir, kodu döndürür."""
    _baglam_sifirla()
    kod = _calistir(argv)
    _bildirim_gonder(kod)
    return kod


if __name__ == "__main__":
    sys.exit(main())
