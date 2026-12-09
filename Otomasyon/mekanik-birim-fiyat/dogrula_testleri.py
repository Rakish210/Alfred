"""Ağ ve gerçek e-posta olmadan çalışan kabul testleri.

Gerçek PDF üzerinde ayrıştırma yapılır; indirme ve posta taşıyıcısı taklit
edilir. Her test PASS/FAIL yazar; herhangi biri başarısızsa çıkış kodu 1 olur.
"""

from __future__ import annotations

import base64
import contextlib
import hashlib
import io
import json
import logging
import os
import shutil
import sys
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterator

import requests
from openpyxl import load_workbook

import ayristirici
import csb
import excel
import calistir
import posta

# Windows cp1252 konsolunda Türkçe karakter yazdırırken çökmeyi önler.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

KOK = Path(__file__).resolve().parent
PDF = Path(
    os.environ.get(
        "ALFRED_TEST_PDF",
        r"C:\Users\karac\AppData\Local\Temp\opencode\csb"
        r"\2026-Aralik-Mekanik-Birim-Fiyat-Listesi.pdf",
    )
)
TMP_KOK = Path(
    os.environ.get(
        "ALFRED_TEST_TMP", r"C:\Users\karac\AppData\Local\Temp\opencode"
    )
) / "mekanik-test"
AY = "2026-12"

# Testler gerçek Telegram'a mesaj göndermez; bu bayrak tüm çalıştırmalarda açıktır.
os.environ["ALFRED_BILDIRIM_KAPALI"] = "1"

SONUCLAR: list[bool] = []


def _ayarlar() -> dict[str, Any]:
    """Testlerde kullanılacak uygulama ayarlarını okur."""
    return json.loads((KOK / "ayarlar.json").read_text(encoding="utf-8"))


TEST_ALICILAR = [
    {"eposta": "melih@test", "ekler": ["pdf", "json"], "sef": True},
    {"eposta": "a@test", "ekler": ["pdf"], "sef": False},
    {"eposta": "b@test", "ekler": ["pdf"], "sef": False},
]


def _sentetik_ayarlar() -> dict[str, Any]:
    """Gerçek alıcı listesinden bağımsız sentetik test ayarları üretir.

    ``paket`` varsayılan olarak ``"yok"`` yapılır; böylece bireysel ek ve
    bölme davranışını ölçen testler üretimdeki ZIP ayarından etkilenmez.
    ZIP davranışını ölçen testler bu alanı açıkça ``"zip"`` yapar.
    """
    ayarlar = _ayarlar()
    ayarlar["alici"] = [
        {**alici, "ekler": list(alici["ekler"])} for alici in TEST_ALICILAR
    ]
    ayarlar["posta"]["paket"] = "yok"
    return ayarlar


def _hazirla(ad: str) -> Path:
    """Test için boş bir veri dizini oluşturur."""
    yol = TMP_KOK / ad
    shutil.rmtree(yol, ignore_errors=True)
    yol.mkdir(parents=True)
    return yol


@contextlib.contextmanager
def _yamala(nesne: Any, ad: str, deger: Any) -> Iterator[None]:
    """Bir modül/nesne alanını geçici olarak değiştirir."""
    eski = getattr(nesne, ad)
    setattr(nesne, ad, deger)
    try:
        yield
    finally:
        setattr(nesne, ad, eski)


@contextlib.contextmanager
def _sessiz() -> Iterator[None]:
    """Standart çıktı ve hatayı yutar."""
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(
        io.StringIO()
    ):
        yield


@contextlib.contextmanager
def _bildirim_ortami(mesajlar: list[str]) -> Iterator[None]:
    """Kapanmış bildirimi açar ve gönderimi yakalayan sahte modülü takar.

    Gerçek Telegram'a hiçbir istek gitmez; yakalanan metinler ``mesajlar``
    listesine yazılır. Çıkışta koruma bayrağı yeniden açılır.
    """

    class SahteBildirim:
        @staticmethod
        def gonder(metin: str) -> bool:
            mesajlar.append(metin)
            return True

    os.environ.pop("ALFRED_BILDIRIM_KAPALI", None)
    try:
        with _yamala(calistir, "tg_bildirim", SahteBildirim):
            yield
    finally:
        os.environ["ALFRED_BILDIRIM_KAPALI"] = "1"


def _sahte_pdf_getir(cagrilar: list[int]) -> Callable[..., dict[str, Any]]:
    """Gerçek PDF'i hedefe kopyalayan sahte indirici üretir."""

    def getir(
        ay: str,
        yil: int,
        hedef_yol: Path,
        ayarlar: dict[str, Any],
        test_bayt: int | None = None,
    ) -> dict[str, Any]:
        cagrilar.append(1)
        hedef_yol.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PDF, hedef_yol)
        veri = hedef_yol.read_bytes()
        return {
            "yol": str(hedef_yol),
            "kaynak_url": "https://test/ornek.pdf",
            "pdf_secim": "metin",
            "boyut": len(veri),
            "sayfa_sayisi": 134,
            "sha256": hashlib.sha256(veri).hexdigest(),
        }

    return getir


class _PostaSirasi:
    """Her çağrıda sıradaki başarı senaryosunu uygulayan sahte posta."""

    def __init__(self, senaryolar: list[dict[str, bool]]) -> None:
        self.senaryolar = senaryolar
        self.cagrilar: list[list[str]] = []

    def __call__(
        self,
        ayarlar: dict[str, Any],
        ay: str,
        yil: int,
        pdf_yolu: Path,
        json_yolu: Path,
        excel_yolu: Path | None = None,
        hedef_alicilar: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        alicilar = hedef_alicilar if hedef_alicilar is not None else ayarlar["alici"]
        self.cagrilar.append([alici["eposta"] for alici in alicilar])
        durum = self.senaryolar[min(len(self.cagrilar) - 1, len(self.senaryolar) - 1)]
        gonderimler = []
        for alici in alicilar:
            basarili = durum.get(alici["eposta"], True)
            istenen = list(alici.get("ekler", []))
            gonderimler.append(
                {
                    "alici": alici["eposta"],
                    "basarili": basarili,
                    "message_id": f"msg-{alici['eposta']}" if basarili else None,
                    "message_ids": [f"msg-{alici['eposta']}"] if basarili else [],
                    "ekler": istenen if basarili else [],
                    "hata": None if basarili else "simule hata",
                }
            )
        return {
            "basarili": all(g["basarili"] for g in gonderimler),
            "gonderimler": gonderimler,
            "uyarilar": [],
            "ozet": [],
        }


class _PostaKayit:
    """Gönderilen alıcı ve ek türlerini kaydeden, hepsini başarılı sayan sahte posta."""

    def __init__(self) -> None:
        self.cagrilar: list[list[dict[str, Any]]] = []

    def __call__(
        self,
        ayarlar: dict[str, Any],
        ay: str,
        yil: int,
        pdf_yolu: Path,
        json_yolu: Path,
        excel_yolu: Path | None = None,
        hedef_alicilar: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        alicilar = hedef_alicilar if hedef_alicilar is not None else ayarlar["alici"]
        self.cagrilar.append(
            [
                {"eposta": alici["eposta"], "ekler": list(alici.get("ekler", []))}
                for alici in alicilar
            ]
        )
        gonderimler = [
            {
                "alici": alici["eposta"],
                "basarili": True,
                "message_id": f"msg-{alici['eposta']}",
                "message_ids": [f"msg-{alici['eposta']}"],
                "ekler": list(alici.get("ekler", [])),
                "hata": None,
            }
            for alici in alicilar
        ]
        return {
            "basarili": True,
            "gonderimler": gonderimler,
            "uyarilar": [],
            "ozet": [],
        }


def _sessiz_kayitci() -> logging.Logger:
    """Testte çıktı üretmeyen bir logger döndürür."""
    kayitci = logging.getLogger("test-sessiz")
    kayitci.handlers = [logging.NullHandler()]
    kayitci.propagate = False
    return kayitci


class _SahteCevap:
    """AgentMail gönderimine benzeyen sahte HTTP yanıtı."""

    status_code = 200
    text = "ok"

    def json(self) -> dict[str, str]:
        return {"message_id": "msg-test"}


def _yakalayan_post(
    yakalanan: list[dict[str, Any]],
) -> Callable[..., _SahteCevap]:
    """Gönderilen JSON yüklerini kaydeden sahte ``Session.post`` üretir."""

    def post(
        kendisi: Any,
        url: str,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        timeout: int | None = None,
    ) -> _SahteCevap:
        yakalanan.append(json or {})
        return _SahteCevap()

    return post


def _calistir(
    argv: list[str],
    veri: Path,
    pdf_getir: Callable[..., dict[str, Any]],
    posta_gonder: Callable[..., dict[str, Any]] | None = None,
    ayarlar: dict[str, Any] | None = None,
) -> int:
    """Calistir ana akışını sahte taşıyıcılarla çalıştırır."""
    os.environ["ALFRED_VERI"] = str(veri)
    os.environ["AGENTMAIL_API_KEY"] = "test-anahtar"
    with contextlib.ExitStack() as yigin:
        yigin.enter_context(_yamala(calistir.csb, "pdf_getir", pdf_getir))
        if posta_gonder is not None:
            yigin.enter_context(_yamala(calistir.posta, "gonder", posta_gonder))
        if ayarlar is not None:
            yigin.enter_context(
                _yamala(calistir, "_ayarlari_yukle", lambda: ayarlar)
            )
        with _sessiz():
            return calistir.main(argv)


def _manifest_yolu(veri: Path) -> Path:
    """Test veri dizinindeki manifest dosyasının yolunu döndürür."""
    return veri / "manifest" / f"{AY}-manifest.json"


def _manifest(veri: Path) -> dict[str, Any]:
    """Test veri dizinindeki manifesti okur."""
    return json.loads(_manifest_yolu(veri).read_text(encoding="utf-8"))


def _butunluk_reddeder(bayt: bytes, basliklar: dict[str, str]) -> str:
    """Bütünlük doğrulamasının dosyayı reddettiğini doğrular."""
    try:
        csb._butunluk_dogrula(bayt, basliklar, _ayarlar())
    except csb.IndirmeHatasi as hata:
        return str(hata)
    raise AssertionError("Bozuk PDF kabul edildi")


def test_01_kesik_pdf() -> tuple[bool, str]:
    veri = _hazirla("t01")
    tam = PDF.read_bytes()

    def getir(*args: Any, **kwargs: Any) -> dict[str, Any]:
        mesaj = _butunluk_reddeder(
            tam[:335000], {"Content-Length": str(len(tam))}
        )
        raise csb.IndirmeHatasi(mesaj)

    kod = _calistir(["--ay", AY, "--kuru", "--zorla"], veri, getir)
    return kod == 1, f"exit={kod}"


def test_02_imza_bozuk() -> tuple[bool, str]:
    veri = _hazirla("t02")
    tam = PDF.read_bytes()
    bozuk = b"XXXX" + tam[4:]

    def getir(*args: Any, **kwargs: Any) -> dict[str, Any]:
        mesaj = _butunluk_reddeder(bozuk, {"Content-Length": str(len(bozuk))})
        raise csb.IndirmeHatasi(mesaj)

    kod = _calistir(["--ay", AY, "--kuru", "--zorla"], veri, getir)
    return kod == 1, f"exit={kod}"


def test_03_eof_yok() -> tuple[bool, str]:
    veri = _hazirla("t03")
    tam = PDF.read_bytes()
    bozuk = tam[:-2000]

    def getir(*args: Any, **kwargs: Any) -> dict[str, Any]:
        mesaj = _butunluk_reddeder(bozuk, {"Content-Length": str(len(bozuk))})
        raise csb.IndirmeHatasi(mesaj)

    kod = _calistir(["--ay", AY, "--kuru", "--zorla"], veri, getir)
    return kod == 1, f"exit={kod}"


def test_04_kuru_posta_yok() -> tuple[bool, str]:
    veri = _hazirla("t04")
    manifest_klasoru = veri / "manifest"
    manifest_klasoru.mkdir()
    for ay in ("2026-09", "2026-10"):
        for ek in ("mekanik-birim-fiyat.pdf", "mekanik-birim-fiyat.json"):
            (veri / f"{ay}-{ek}").write_text("x", encoding="utf-8")
        (manifest_klasoru / f"{ay}-manifest.json").write_text("x", encoding="utf-8")

    indirmeler: list[int] = []
    sahte_posta = _PostaSirasi([{}])
    kod = _calistir(
        ["--ay", AY, "--kuru", "--zorla"], veri, _sahte_pdf_getir(indirmeler), sahte_posta
    )
    manifest = _manifest(veri)
    eski_duruyor = (manifest_klasoru / "2026-09-manifest.json").exists()
    kosul = (
        kod == 0
        and manifest["posta"]["gonderildi"] is False
        and manifest["kuru"] is True
        and len(indirmeler) == 1
        and sahte_posta.cagrilar == []
        and eski_duruyor
    )
    return kosul, (
        f"exit={kod} gonderildi={manifest['posta']['gonderildi']} "
        f"kuru={manifest['kuru']} indirme={len(indirmeler)} "
        f"posta_cagri={len(sahte_posta.cagrilar)} eski_dosya={eski_duruyor}"
    )


def test_05_ikinci_kuru_indirmez() -> tuple[bool, str]:
    veri = _hazirla("t05")
    indirmeler: list[int] = []
    sahte_posta = _PostaSirasi([{}])
    getir = _sahte_pdf_getir(indirmeler)
    _calistir(["--ay", AY, "--kuru", "--zorla"], veri, getir, sahte_posta)
    kod = _calistir(["--ay", AY, "--kuru"], veri, getir, sahte_posta)
    kosul = kod == 0 and len(indirmeler) == 1 and sahte_posta.cagrilar == []
    return kosul, (
        f"exit={kod} indirme={len(indirmeler)} posta_cagri={len(sahte_posta.cagrilar)}"
    )


def test_06_posta_hatasi() -> tuple[bool, str]:
    veri = _hazirla("t06")
    ayarlar = _sentetik_ayarlar()
    indirmeler: list[int] = []
    sahte_posta = _PostaSirasi(
        [{"melih@test": True, "a@test": False, "b@test": False}]
    )
    kod = _calistir(
        ["--ay", AY, "--zorla"],
        veri,
        _sahte_pdf_getir(indirmeler),
        sahte_posta,
        ayarlar=ayarlar,
    )
    manifest = _manifest(veri)
    durum = manifest["posta"]["alici_durumu"]
    kosul = (
        kod == 5
        and manifest["posta"]["gonderildi"] is False
        and durum["melih@test"]["basarili"] is True
        and durum["a@test"]["basarili"] is False
    )
    return kosul, (
        f"exit={kod} gonderildi={manifest['posta']['gonderildi']} "
        f"melih={durum['melih@test']['basarili']} "
        f"a={durum['a@test']['basarili']}"
    )


def test_07_yalniz_basarisiza() -> tuple[bool, str]:
    veri = _hazirla("t07")
    ayarlar = _sentetik_ayarlar()
    indirmeler: list[int] = []
    sahte_posta = _PostaSirasi(
        [
            {"melih@test": True, "a@test": False, "b@test": False},
            {},
        ]
    )
    getir = _sahte_pdf_getir(indirmeler)
    _calistir(["--ay", AY, "--zorla"], veri, getir, sahte_posta, ayarlar=ayarlar)
    kod = _calistir(["--ay", AY], veri, getir, sahte_posta, ayarlar=ayarlar)
    hedef = sahte_posta.cagrilar[1] if len(sahte_posta.cagrilar) > 1 else []
    kosul = (
        kod == 0
        and len(indirmeler) == 1
        and hedef == ["a@test", "b@test"]
    )
    return kosul, f"exit={kod} indirme={len(indirmeler)} hedef={hedef}"


def test_08_tamam_idempotent() -> tuple[bool, str]:
    veri = _hazirla("t08")
    ayarlar = _sentetik_ayarlar()
    indirmeler: list[int] = []
    sahte_posta = _PostaSirasi(
        [
            {"melih@test": True, "a@test": False, "b@test": False},
            {},
        ]
    )
    getir = _sahte_pdf_getir(indirmeler)
    _calistir(["--ay", AY, "--zorla"], veri, getir, sahte_posta, ayarlar=ayarlar)
    _calistir(["--ay", AY], veri, getir, sahte_posta, ayarlar=ayarlar)
    manifest = _manifest(veri)
    cagri_sayisi = len(sahte_posta.cagrilar)
    kod = _calistir(["--ay", AY], veri, getir, sahte_posta, ayarlar=ayarlar)
    kosul = (
        kod == 0
        and manifest["posta"]["gonderildi"] is True
        and len(indirmeler) == 1
        and len(sahte_posta.cagrilar) == cagri_sayisi
    )
    return kosul, (
        f"exit={kod} gonderildi={manifest['posta']['gonderildi']} "
        f"indirme={len(indirmeler)} ek_posta={len(sahte_posta.cagrilar) - cagri_sayisi}"
    )


def test_09_ekler_ve_govde() -> tuple[bool, str]:
    veri = _hazirla("t09")
    os.environ["AGENTMAIL_API_KEY"] = "test-anahtar"
    json_yolu = veri / "buyuk.json"
    json_yolu.write_text("x" * 1_500_000, encoding="utf-8")
    yakalanan: list[dict[str, Any]] = []

    class SahteCevap:
        status_code = 200
        text = "ok"

        def json(self) -> dict[str, str]:
            return {"message_id": "msg-test"}

    def sahte_post(
        kendisi: Any,
        url: str,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        timeout: int | None = None,
    ) -> SahteCevap:
        yakalanan.append(json or {})
        return SahteCevap()

    ayarlar = _sentetik_ayarlar()
    with _yamala(requests.Session, "post", sahte_post):
        sonuc = posta.gonder(ayarlar, "Aralık", 2026, PDF, json_yolu)

    beklenen_govde = (
        "Merhaba,\n\nAralık 2026 mekanik tesisat birim fiyat listesi "
        "ekte bilgilerinize sunulmuştur."
    )
    konular = [y["subject"] for y in yakalanan]
    melih = sonuc["gonderimler"][0]
    kosul = (
        sonuc["basarili"] is True
        and len(yakalanan) == 3
        and konular[0].endswith("(PDF)")
        and konular[1].endswith("(JSON)")
        and konular[2].endswith("(PDF)")
        and yakalanan[0]["to"] == ["melih@test"]
        and yakalanan[1]["to"] == ["melih@test"]
        and yakalanan[2]["to"] == ["a@test", "b@test"]
        and all(len(y["attachments"]) == 1 for y in yakalanan)
        and melih["ekler"] == ["pdf", "json"]
        and len(melih["message_ids"]) == 2
        and melih["message_id"] == melih["message_ids"][0]
        and all(y["text"] == beklenen_govde for y in yakalanan)
        and all("Saygı" not in y["text"] for y in yakalanan)
        and all(
            base64.b64decode(ek["content"]) for y in yakalanan for ek in y["attachments"]
        )
    )
    return kosul, (
        f"gonderim={len(yakalanan)} konular={[k[k.rfind('('):] for k in konular]} "
        f"to={[y['to'] for y in yakalanan]} "
        f"melih_ek={melih['ekler']} melih_id={len(melih['message_ids'])}"
    )


def test_10_rolling() -> tuple[bool, str]:
    veri = _hazirla("t10")
    manifest_klasoru = veri / "manifest"
    manifest_klasoru.mkdir()
    aylar = ["2026-08", "2026-09", "2026-10", "2026-11", "2026-12"]
    for ay in aylar:
        for ek in (
            "mekanik-birim-fiyat.pdf",
            "mekanik-birim-fiyat.json",
            "mekanik-birim-fiyat.xlsx",
        ):
            (veri / f"{ay}-{ek}").write_text("x", encoding="utf-8")
        (manifest_klasoru / f"{ay}-manifest.json").write_text("x", encoding="utf-8")
    calistir._eski_aylari_temizle(veri, _ayarlar(), logging.getLogger("test"))
    kalan = sorted(
        {
            p.name[:7]
            for p in manifest_klasoru.iterdir()
            if p.name.endswith("-manifest.json")
        }
    )
    # Son 3 aya ait 3 PDF + 3 JSON + 3 Excel tam olarak 9 içerik dosyası kalmalı.
    icerik = [
        p.name
        for p in veri.iterdir()
        if p.suffix in (".pdf", ".json", ".xlsx")
        and not p.name.endswith("-manifest.json")
    ]
    kosul = (
        kalan == ["2026-10", "2026-11", "2026-12"]
        and len(icerik) == 9
        and not (veri / "2026-08-mekanik-birim-fiyat.xlsx").exists()
        and not (veri / "2026-09-mekanik-birim-fiyat.xlsx").exists()
    )
    return kosul, f"kalan={kalan} icerik={len(icerik)}"


def test_11_yayin_yok() -> tuple[bool, str]:
    veri = _hazirla("t11")
    os.environ["ALFRED_VERI"] = str(veri)

    def getir(*args: Any, **kwargs: Any) -> dict[str, Any]:
        raise csb.YayinlanmamisHata("test")

    class Gun4(datetime):
        @classmethod
        def now(cls, tz: Any = None) -> datetime:
            return datetime(2026, 12, 4, 10, 0, tzinfo=tz)

    class Gun5(datetime):
        @classmethod
        def now(cls, tz: Any = None) -> datetime:
            return datetime(2026, 12, 5, 10, 0, tzinfo=tz)

    kod3 = kod4 = -1
    with _yamala(calistir.csb, "pdf_getir", getir):
        with _yamala(calistir, "datetime", Gun4):
            with _sessiz():
                kod3 = calistir.main(["--ay", AY, "--kuru", "--zorla"])
        with _yamala(calistir, "datetime", Gun5):
            with _sessiz():
                kod4 = calistir.main(["--ay", AY, "--kuru", "--zorla"])
    kosul = kod3 == 3 and kod4 == 4
    return kosul, f"gun4={kod3} gun5={kod4}"


def test_12_eksik_poz_metrigi() -> tuple[bool, str]:
    ayarlar = _ayarlar()
    sonuc = ayristirici.ayristir(PDF, ayarlar)
    dogrulama = ayristirici.dogrula(sonuc["kayitlar"], PDF, ayarlar)
    kosul = (
        dogrulama["eksik_pozlar"] == 0
        and dogrulama["ham_fark"] == 26
        and dogrulama["gercek_eksik"] == []
    )
    return kosul, (
        f"eksik={dogrulama['eksik_pozlar']} ham_fark={dogrulama['ham_fark']} "
        f"gercek_eksik={len(dogrulama['gercek_eksik'])}"
    )


def test_13_pdf_linki_secimi() -> tuple[bool, str]:
    taban = "https://ornek/"
    metin_html = (
        '<a href="/birim.pdf">MEKANİK BİRİM FİYAT LİSTELERİ</a>'
        '<a href="/rayic.pdf">MEKANİK RAYİÇ LİSTELERİ</a>'
    )
    href_html = '<a href="/MAKINE-BIRIM-FIYAT.pdf">indir</a>'
    tek_html = '<a href="/tek.pdf">belge</a>'
    bos_html = "<p>pdf yok</p>"

    metin = csb.pdf_linki_bul(metin_html, taban)
    href = csb.pdf_linki_bul(href_html, taban)
    tek = csb.pdf_linki_bul(tek_html, taban)
    try:
        csb.pdf_linki_bul(bos_html, taban)
        bos_hata = False
    except csb.YayinlanmamisHata:
        bos_hata = True

    kosul = (
        metin == (taban + "birim.pdf", "metin")
        and href == (taban + "MAKINE-BIRIM-FIYAT.pdf", "href")
        and tek == (taban + "tek.pdf", "tek-pdf")
        and bos_hata
    )
    return kosul, f"metin={metin[1]} href={href[1]} tek={tek[1]} bos_hata={bos_hata}"


def test_14_kucuk_tek_mail() -> tuple[bool, str]:
    veri = _hazirla("t14")
    os.environ["AGENTMAIL_API_KEY"] = "test-anahtar"
    pdf = veri / "kucuk.pdf"
    pdf.write_bytes(b"%PDF-1.4 test")
    js = veri / "kucuk.json"
    js.write_text("{}", encoding="utf-8")
    yakalanan: list[dict[str, Any]] = []
    ayarlar = _sentetik_ayarlar()
    with _yamala(requests.Session, "post", _yakalayan_post(yakalanan)):
        sonuc = posta.gonder(ayarlar, "Aralık", 2026, pdf, js)
    kosul = (
        sonuc["basarili"] is True
        and len(yakalanan) == 2
        and yakalanan[0]["subject"].endswith("(PDF + JSON)")
        and yakalanan[0]["to"] == ["melih@test"]
        and len(yakalanan[0]["attachments"]) == 2
        and yakalanan[1]["subject"].endswith("(PDF)")
        and yakalanan[1]["to"] == ["a@test", "b@test"]
        and len(yakalanan[1]["attachments"]) == 1
    )
    return kosul, (
        f"gonderim={len(yakalanan)} to={[y['to'] for y in yakalanan]} "
        f"ekler={[len(y['attachments']) for y in yakalanan]}"
    )


def test_15_eksik_json_tekrar() -> tuple[bool, str]:
    veri = _hazirla("t15")
    ayarlar = _sentetik_ayarlar()
    indirmeler: list[int] = []
    getir = _sahte_pdf_getir(indirmeler)
    _calistir(
        ["--ay", AY, "--zorla"], veri, getir, _PostaSirasi([{}]), ayarlar=ayarlar
    )

    yol = _manifest_yolu(veri)
    manifest = json.loads(yol.read_text(encoding="utf-8"))
    sef = manifest["posta"]["alici_durumu"]["melih@test"]
    sef["ekler"] = ["pdf"]
    sef["basarili"] = False
    sef["message_id"] = "msg-pdf"
    sef["message_ids"] = ["msg-pdf"]
    manifest["posta"]["gonderildi"] = False
    manifest["posta"]["zaman"] = None
    yol.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    kayit = _PostaKayit()
    kod = _calistir(["--ay", AY], veri, getir, kayit, ayarlar=ayarlar)
    hedef = kayit.cagrilar[0] if kayit.cagrilar else []
    guncel = _manifest(veri)
    sef_guncel = guncel["posta"]["alici_durumu"]["melih@test"]
    kosul = (
        kod == 0
        and len(kayit.cagrilar) == 1
        and hedef == [{"eposta": "melih@test", "ekler": ["json"]}]
        and sef_guncel["ekler"] == ["pdf", "json"]
        and sef_guncel["basarili"] is True
        and guncel["posta"]["gonderildi"] is True
        and len(indirmeler) == 1
    )
    return kosul, (
        f"exit={kod} cagri={len(kayit.cagrilar)} hedef={hedef} "
        f"sef_ek={sef_guncel['ekler']} gonderildi={guncel['posta']['gonderildi']} "
        f"indirme={len(indirmeler)}"
    )


def test_16_tek_ek_limiti() -> tuple[bool, str]:
    veri = _hazirla("t16")
    os.environ["AGENTMAIL_API_KEY"] = "test-anahtar"
    pdf = veri / "buyuk.pdf"
    pdf.write_bytes(b"x" * 7_000_000)
    js = veri / "kucuk.json"
    js.write_text("{}", encoding="utf-8")
    yakalanan: list[dict[str, Any]] = []
    ayarlar = _sentetik_ayarlar()
    sef = [ayarlar["alici"][0]]
    with _yamala(requests.Session, "post", _yakalayan_post(yakalanan)):
        sonuc = posta.gonder(ayarlar, "Aralık", 2026, pdf, js, hedef_alicilar=sef)
        kod, _ = calistir._posta_dene(
            ayarlar, "Aralık", 2026, pdf, js, None, sef, _sessiz_kayitci()
        )
    gonderim = sonuc["gonderimler"][0]
    hata = gonderim["hata"] or ""
    kosul = (
        sonuc["basarili"] is False
        and kod == 5
        and len(yakalanan) == 2
        and all(y["subject"].endswith("(JSON)") for y in yakalanan)
        and all(y["to"] == ["melih@test"] for y in yakalanan)
        and gonderim["ekler"] == ["json"]
        and "PDF tek başına" in hata
        and "istek sınırını aşıyor" in hata
        and "6.00 MB" in hata
    )
    return kosul, (
        f"exit={kod} gonderim={len(yakalanan)} ekler={gonderim['ekler']} "
        f"hata={hata!r}"
    )


def test_17_kuru_posta_korunur() -> tuple[bool, str]:
    veri = _hazirla("t17")
    ayarlar = _sentetik_ayarlar()
    indirmeler: list[int] = []
    getir = _sahte_pdf_getir(indirmeler)
    sahte_posta = _PostaSirasi([{}])
    _calistir(["--ay", AY, "--zorla"], veri, getir, sahte_posta, ayarlar=ayarlar)
    onceki = _manifest(veri)["posta"]
    tamam = onceki["gonderildi"] is True and all(
        durum["basarili"] for durum in onceki["alici_durumu"].values()
    )

    _calistir(
        ["--ay", AY, "--kuru", "--zorla"],
        veri,
        getir,
        sahte_posta,
        ayarlar=ayarlar,
    )
    kuru_manifest = _manifest(veri)
    posta_cagri_kuru = len(sahte_posta.cagrilar)

    kod = _calistir(["--ay", AY], veri, getir, sahte_posta, ayarlar=ayarlar)
    kosul = (
        tamam
        and kuru_manifest["kuru"] is True
        and kuru_manifest["posta"] == onceki
        and len(indirmeler) == 2
        and posta_cagri_kuru == 1
        and kod == 0
        and len(sahte_posta.cagrilar) == 1
    )
    return kosul, (
        f"tamam={tamam} kuru={kuru_manifest['kuru']} "
        f"posta_ayni={kuru_manifest['posta'] == onceki} "
        f"indirme={len(indirmeler)} kuru_sonrasi_cagri={posta_cagri_kuru} "
        f"exit={kod} toplam_cagri={len(sahte_posta.cagrilar)}"
    )


def test_18_gercek_ayarlarda_json_ekli_yok() -> tuple[bool, str]:
    ayarlar = _ayarlar()
    json_ekli = [
        alici["eposta"]
        for alici in ayarlar["alici"]
        if "json" in alici.get("ekler", [])
    ]
    kosul = json_ekli == []
    return kosul, (
        f"json_ekli={json_ekli} "
        f"alicilar={[(a['eposta'], a.get('ekler')) for a in ayarlar['alici']]}"
    )


def test_19_yeni_aliciya_yalniz_gonderim() -> tuple[bool, str]:
    veri = _hazirla("t19")
    ayarlar = _sentetik_ayarlar()
    indirmeler: list[int] = []
    getir = _sahte_pdf_getir(indirmeler)
    _calistir(
        ["--ay", AY, "--zorla"], veri, getir, _PostaSirasi([{}]), ayarlar=ayarlar
    )
    onceki = _manifest(veri)["posta"]
    tamam = onceki["gonderildi"] is True and len(onceki["alici_durumu"]) == 3

    yeni_ayarlar = _sentetik_ayarlar()
    yeni_ayarlar["alici"].append(
        {"eposta": "c@test", "ekler": ["pdf"], "sef": False}
    )
    kayit = _PostaKayit()
    kod = _calistir(["--ay", AY], veri, getir, kayit, ayarlar=yeni_ayarlar)
    hedef = kayit.cagrilar[0] if kayit.cagrilar else []
    guncel = _manifest(veri)["posta"]
    basarili = sum(1 for durum in guncel["alici_durumu"].values() if durum["basarili"])
    kosul = (
        tamam
        and kod == 0
        and len(indirmeler) == 1
        and len(kayit.cagrilar) == 1
        and hedef == [{"eposta": "c@test", "ekler": ["pdf"]}]
        and guncel["gonderildi"] is True
        and len(guncel["alici_durumu"]) == 4
        and basarili == 4
    )
    return kosul, (
        f"exit={kod} ilk_tamam={tamam} hedef={hedef} "
        f"gonderildi={guncel['gonderildi']} alici={len(guncel['alici_durumu'])} "
        f"basarili={basarili} indirme={len(indirmeler)}"
    )


def test_20_gercek_ayarlar_alici_listesi() -> tuple[bool, str]:
    ayarlar = _ayarlar()
    ekler = {alici["eposta"]: alici.get("ekler", []) for alici in ayarlar["alici"]}
    beklenen = [
        "melih-karaca@hotmail.com",
        "ayhanarslanselfbox@gmail.com",
        "egthakan@hotmail.com",
        "arifkaraman16@gmail.com",
        "huseyin@kpd.com.tr",
        "mahmut@kpd.com.tr",
    ]
    kosul = (
        len(ayarlar["alici"]) == 6
        and list(ekler) == beklenen
        and all(turler == ["pdf", "excel"] for turler in ekler.values())
        and all("json" not in turler for turler in ekler.values())
    )
    return kosul, f"alici={len(ayarlar['alici'])} ekler={list(ekler.items())}"


def test_21_excel_uretimi() -> tuple[bool, str]:
    veri = _hazirla("t21")
    kayitlar = [
        {
            "poz": "TM-001",
            "bolum": "Sıhhi Tesisat",
            "kategori": "BORULAR",
            "altkategori": "Çelik Boru",
            "tanim": "Boru",
            "birim": "m",
            "birim_fiyat": 100.5,
            "montaj_bedeli": 20.25,
            "supheli": [],
        },
        {
            "poz": "TM-002",
            "bolum": "Sıhhi Tesisat",
            "kategori": "VANALAR",
            "altkategori": "",
            "tanim": "Vana",
            "birim": "ad",
            "birim_fiyat": 50.0,
            "montaj_bedeli": None,
            "supheli": ["fiyat_okunamadi"],
        },
    ]
    json_yolu = veri / "ornek.json"
    json_yolu.write_text(
        json.dumps(
            {
                "ay": "Aralık",
                "yil": 2026,
                "kaynak_url": "https://test/ornek.pdf",
                "pdf_sha256": "abc",
                "kayit_sayisi": len(kayitlar),
                "kayitlar": kayitlar,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    xlsx = veri / "ornek.xlsx"
    bilgi = excel.excel_uret(json_yolu, xlsx, 12, 2026)

    kitap = load_workbook(xlsx)
    sayfa_adi = "Birim Fiyat 12-2026"
    ws = kitap[sayfa_adi]
    basliklar = [hucre.value for hucre in ws[1]]
    ilk = [hucre.value for hucre in ws[2]]
    tekrar = load_workbook(xlsx, read_only=True)
    try:
        satir_sayisi = tekrar[sayfa_adi].max_row
        sayfalar = tekrar.sheetnames
    finally:
        tekrar.close()

    kosul = (
        sayfalar == [sayfa_adi]
        and satir_sayisi == len(kayitlar) + 1
        and ws.max_row == len(kayitlar) + 1
        and basliklar
        == [
            "Bölüm",
            "Kategori",
            "Alt kategori",
            "Poz",
            "Tanım",
            "Birim",
            "Birim Fiyat",
            "Montaj Bedeli",
        ]
        and "Toplam" not in basliklar
        and "Uyarı" not in basliklar
        and "Bilgi" not in kitap.sheetnames
        and ilk[0] == "Sıhhi Tesisat"
        and ilk[1] == "BORULAR"
        and ilk[2] == "Çelik Boru"
        and ilk[3] == "TM-001"
        and ilk[6] == 100.5
        and ilk[7] == 20.25
        and ws.cell(row=3, column=3).value == "-"
        and len(ilk) == 8
        and bilgi["sayfa"] == sayfa_adi
        and bilgi["satir"] == len(kayitlar)
        and bilgi["boyut"] > 0
        and len(bilgi["sha256"]) == 64
    )
    return kosul, (
        f"sayfa={sayfalar} satir={satir_sayisi} basliklar={basliklar} "
        f"ilk={ilk[3]},{ilk[6]},{ilk[7]} bilgi_sayfa={bilgi['sayfa']} "
        f"boyut={bilgi['boyut']} sha={bilgi['sha256'][:8]}"
    )


def test_22_pdf_excel_alicisi() -> tuple[bool, str]:
    veri = _hazirla("t22")
    os.environ["AGENTMAIL_API_KEY"] = "test-anahtar"
    pdf = veri / "kucuk.pdf"
    pdf.write_bytes(b"%PDF-1.4 test")
    js = veri / "kucuk.json"
    js.write_text("{}", encoding="utf-8")
    xlsx = veri / "kucuk.xlsx"
    xlsx.write_bytes(b"PK-xlsx-test")
    ayarlar = _sentetik_ayarlar()
    ayarlar["alici"] = [
        {"eposta": "excel@test", "ekler": ["pdf", "excel"], "sef": False}
    ]
    yakalanan: list[dict[str, Any]] = []
    with _yamala(requests.Session, "post", _yakalayan_post(yakalanan)):
        sonuc = posta.gonder(ayarlar, "Aralık", 2026, pdf, js, excel_yolu=xlsx)

    gonderim = sonuc["gonderimler"][0]
    kosul = (
        sonuc["basarili"] is True
        and len(yakalanan) == 1
        and yakalanan[0]["subject"].endswith("(PDF + Excel)")
        and yakalanan[0]["to"] == ["excel@test"]
        and len(yakalanan[0]["attachments"]) == 2
        and gonderim["ekler"] == ["pdf", "excel"]
    )
    return kosul, (
        f"gonderim={len(yakalanan)} konu={yakalanan[0]['subject'][-20:]} "
        f"to={yakalanan[0]['to']} ekler={gonderim['ekler']}"
    )


def test_23_excel_eksi_yok() -> tuple[bool, str]:
    veri = _hazirla("t23")
    os.environ["AGENTMAIL_API_KEY"] = "test-anahtar"
    pdf = veri / "kucuk.pdf"
    pdf.write_bytes(b"%PDF-1.4 test")
    js = veri / "kucuk.json"
    js.write_text("{}", encoding="utf-8")
    ayarlar = _sentetik_ayarlar()
    ayarlar["alici"] = [
        {"eposta": "excel@test", "ekler": ["pdf", "excel"], "sef": False}
    ]
    yakalanan: list[dict[str, Any]] = []
    with _yamala(requests.Session, "post", _yakalayan_post(yakalanan)):
        sonuc = posta.gonder(ayarlar, "Aralık", 2026, pdf, js, excel_yolu=None)

    gonderim = sonuc["gonderimler"][0]
    kosul = (
        sonuc["basarili"] is False
        and gonderim["basarili"] is False
        and gonderim["ekler"] == ["pdf"]
        and any("excel" in uyari for uyari in sonuc["uyarilar"])
    )
    return kosul, (
        f"basarili={sonuc['basarili']} ekler={gonderim['ekler']} "
        f"uyari={sonuc['uyarilar']}"
    )


def test_24_excel_saklama() -> tuple[bool, str]:
    veri = _hazirla("t24")
    manifest_klasoru = veri / "manifest"
    manifest_klasoru.mkdir()
    aylar = ["2026-09", "2026-10", "2026-11", "2026-12"]
    for ay in aylar:
        for ek in (
            "mekanik-birim-fiyat.pdf",
            "mekanik-birim-fiyat.json",
            "mekanik-birim-fiyat.xlsx",
        ):
            (veri / f"{ay}-{ek}").write_text("x", encoding="utf-8")
        (manifest_klasoru / f"{ay}-manifest.json").write_text("x", encoding="utf-8")

    ayarlar = _sentetik_ayarlar()
    indirmeler: list[int] = []
    kod = _calistir(
        ["--ay", AY, "--zorla"],
        veri,
        _sahte_pdf_getir(indirmeler),
        _PostaSirasi([{}]),
        ayarlar=ayarlar,
    )
    dosyalar = sorted(p.name for p in veri.glob("2026-*"))
    manifestler = sorted(p.name for p in manifest_klasoru.glob("2026-*"))
    kalan_aylar = sorted({ad[:7] for ad in dosyalar})
    eski_xlsx = (veri / "2026-09-mekanik-birim-fiyat.xlsx").exists()
    yeni_xlsx = (veri / f"{AY}-mekanik-birim-fiyat.xlsx").exists()
    kosul = (
        kod == 0
        and kalan_aylar == ["2026-10", "2026-11", "2026-12"]
        and len(dosyalar) == 9
        and len(manifestler) == 3
        and not eski_xlsx
        and yeni_xlsx
    )
    return kosul, (
        f"exit={kod} aylar={kalan_aylar} dosya={len(dosyalar)} "
        f"manifest={len(manifestler)} eski_xlsx={eski_xlsx} yeni_xlsx={yeni_xlsx}"
    )


def test_25_tek_mail_cok_alici() -> tuple[bool, str]:
    veri = _hazirla("t25")
    os.environ["AGENTMAIL_API_KEY"] = "test-anahtar"
    pdf = veri / "kucuk.pdf"
    pdf.write_bytes(b"%PDF-1.4 test")
    js = veri / "kucuk.json"
    js.write_text("{}", encoding="utf-8")
    xlsx = veri / "kucuk.xlsx"
    xlsx.write_bytes(b"PK-xlsx-test")
    ayarlar = _sentetik_ayarlar()
    adresler = ["x@test", "y@test", "z@test"]
    ayarlar["alici"] = [
        {"eposta": adres, "ekler": ["pdf", "excel"], "sef": False}
        for adres in adresler
    ]
    yakalanan: list[dict[str, Any]] = []
    with _yamala(requests.Session, "post", _yakalayan_post(yakalanan)):
        sonuc = posta.gonder(ayarlar, "Aralık", 2026, pdf, js, excel_yolu=xlsx)
    durum = calistir._posta_durumunu_birlestir(
        calistir._bos_posta(ayarlar), sonuc, ayarlar
    )["alici_durumu"]
    idler = [durum[adres]["message_ids"] for adres in adresler]
    kosul = (
        sonuc["basarili"] is True
        and len(yakalanan) == 1
        and yakalanan[0]["to"] == adresler
        and yakalanan[0]["subject"].endswith("(PDF + Excel)")
        and len(yakalanan[0]["attachments"]) == 2
        and len(sonuc["gonderimler"]) == 3
        and all(
            durum[adres]["basarili"] is True
            and durum[adres]["ekler"] == ["pdf", "excel"]
            for adres in adresler
        )
        and idler[0] == idler[1] == idler[2] != []
    )
    return kosul, (
        f"gonderim={len(yakalanan)} to={yakalanan[0]['to']} "
        f"ek={len(yakalanan[0]['attachments'])} idler={idler}"
    )


def test_26_limit_asimi_bolme() -> tuple[bool, str]:
    veri = _hazirla("t26")
    os.environ["AGENTMAIL_API_KEY"] = "test-anahtar"
    pdf_bayt = 4_685_521
    xlsx_bayt = 226_715
    pdf = veri / "buyuk.pdf"
    pdf.write_bytes(b"x" * pdf_bayt)
    js = veri / "kucuk.json"
    js.write_text("{}", encoding="utf-8")
    xlsx = veri / "buyuk.xlsx"
    xlsx.write_bytes(b"y" * xlsx_bayt)
    ayarlar = _sentetik_ayarlar()
    adresler = ["x@test", "y@test"]
    ayarlar["alici"] = [
        {"eposta": adres, "ekler": ["pdf", "excel"], "sef": False}
        for adres in adresler
    ]
    limit = int(ayarlar["posta"]["maks_toplam_bayt"])
    ekler = [
        posta._ek_nesnesi(pdf, "pdf"),
        posta._ek_nesnesi(xlsx, "excel"),
    ]
    ham_toplam = pdf_bayt + xlsx_bayt
    istek = posta._istek_boyutu(
        adresler,
        posta.konu_metni("Aralık", 2026, ["pdf", "excel"]),
        posta.govde_metni("Aralık", 2026),
        ekler,
    )
    yakalanan: list[dict[str, Any]] = []
    with _yamala(requests.Session, "post", _yakalayan_post(yakalanan)):
        sonuc = posta.gonder(ayarlar, "Aralık", 2026, pdf, js, excel_yolu=xlsx)
    konular = [y["subject"][y["subject"].rfind("("):] for y in yakalanan]
    kosul = (
        ham_toplam < limit
        and istek > limit
        and sonuc["basarili"] is True
        and len(yakalanan) == 2
        and all(y["to"] == adresler for y in yakalanan)
        and konular == ["(PDF)", "(Excel)"]
        and all(len(y["attachments"]) == 1 for y in yakalanan)
        and all(
            gonderim["basarili"] is True
            and gonderim["ekler"] == ["pdf", "excel"]
            and len(gonderim["message_ids"]) == 2
            for gonderim in sonuc["gonderimler"]
        )
    )
    return kosul, (
        f"ham={ham_toplam} istek={istek} limit={limit} "
        f"gonderim={len(yakalanan)} konular={konular} "
        f"to={[y['to'] for y in yakalanan]} "
        f"ekler={[g['ekler'] for g in sonuc['gonderimler']]}"
    )


def test_27_karisik_setler() -> tuple[bool, str]:
    veri = _hazirla("t27")
    os.environ["AGENTMAIL_API_KEY"] = "test-anahtar"
    pdf = veri / "kucuk.pdf"
    pdf.write_bytes(b"%PDF-1.4 test")
    js = veri / "kucuk.json"
    js.write_text("{}", encoding="utf-8")
    xlsx = veri / "kucuk.xlsx"
    xlsx.write_bytes(b"PK-xlsx-test")
    ayarlar = _sentetik_ayarlar()
    ayarlar["alici"] = [
        {"eposta": "sadece@test", "ekler": ["pdf"], "sef": False},
        {"eposta": "ikisi@test", "ekler": ["pdf", "excel"], "sef": False},
    ]
    yakalanan: list[dict[str, Any]] = []
    with _yamala(requests.Session, "post", _yakalayan_post(yakalanan)):
        sonuc = posta.gonder(ayarlar, "Aralık", 2026, pdf, js, excel_yolu=xlsx)
    konular = [y["subject"][y["subject"].rfind("("):] for y in yakalanan]
    kosul = (
        sonuc["basarili"] is True
        and len(yakalanan) == 2
        and [y["to"] for y in yakalanan] == [["sadece@test"], ["ikisi@test"]]
        and konular == ["(PDF)", "(PDF + Excel)"]
        and [len(y["attachments"]) for y in yakalanan] == [1, 2]
        and [g["ekler"] for g in sonuc["gonderimler"]]
        == [["pdf"], ["pdf", "excel"]]
    )
    return kosul, (
        f"gonderim={len(yakalanan)} konular={konular} "
        f"to={[y['to'] for y in yakalanan]} "
        f"ekler={[g['ekler'] for g in sonuc['gonderimler']]}"
    )


def test_28_herkese_yeniden_gonderim() -> tuple[bool, str]:
    veri = _hazirla("t28")
    ayarlar = _sentetik_ayarlar()
    ayarlar["posta"]["paket"] = "zip"
    adresler = [alici["eposta"] for alici in ayarlar["alici"]]
    for alici in ayarlar["alici"]:
        alici["ekler"] = ["pdf", "excel"]
    indirmeler: list[int] = []
    getir = _sahte_pdf_getir(indirmeler)
    ilk = _calistir(
        ["--ay", AY, "--zorla"], veri, getir, _PostaSirasi([{}]), ayarlar=ayarlar
    )
    onceki = _manifest(veri)
    onceki_indirme = len(indirmeler)
    tamam = onceki["posta"]["gonderildi"] is True and all(
        durum["basarili"] for durum in onceki["posta"]["alici_durumu"].values()
    )

    yakalanan: list[dict[str, Any]] = []
    with _yamala(requests.Session, "post", _yakalayan_post(yakalanan)):
        kod = _calistir(["--ay", AY, "--herkese"], veri, getir, ayarlar=ayarlar)

    guncel = _manifest(veri)
    durum = guncel["posta"]["alici_durumu"]
    ek = yakalanan[0]["attachments"][0] if yakalanan else {}
    kosul = (
        ilk == 0
        and tamam
        and kod == 0
        and len(indirmeler) == onceki_indirme
        and len(yakalanan) == 1
        and yakalanan[0]["to"] == adresler
        and len(yakalanan[0]["attachments"]) == 1
        and ek.get("filename", "").endswith(".zip")
        and ek.get("content_type") == posta._MIME["zip"]
        and yakalanan[0]["subject"].endswith("(PDF + Excel)")
        and guncel["posta"]["gonderildi"] is True
        and all(durum[adres]["ekler"] == ["pdf", "excel"] for adres in adresler)
        and all(durum[adres]["basarili"] for adres in adresler)
    )
    return kosul, (
        f"exit={kod} indirme={len(indirmeler)} onceki_indirme={onceki_indirme} "
        f"gonderim={len(yakalanan)} "
        f"to={yakalanan[0]['to'] if yakalanan else None} "
        f"ek={ek.get('filename')} "
        f"gonderildi={guncel['posta']['gonderildi']}"
    )


def test_29_herkese_gecersiz_kombinasyon() -> tuple[bool, str]:
    veri = _hazirla("t29")
    indirmeler: list[int] = []
    getir = _sahte_pdf_getir(indirmeler)
    sahte_posta = _PostaSirasi([{}])
    kod_kuru = _calistir(
        ["--ay", AY, "--herkese", "--kuru"], veri, getir, sahte_posta
    )
    kod_zorla = _calistir(
        ["--ay", AY, "--herkese", "--zorla"], veri, getir, sahte_posta
    )
    kosul = (
        kod_kuru == 2
        and kod_zorla == 2
        and indirmeler == []
        and sahte_posta.cagrilar == []
        and not _manifest_yolu(veri).exists()
        and not (veri / "log").exists()
    )
    return kosul, (
        f"kuru={kod_kuru} zorla={kod_zorla} indirme={len(indirmeler)} "
        f"posta_cagri={len(sahte_posta.cagrilar)} "
        f"manifest={_manifest_yolu(veri).exists()} "
        f"log={(veri / 'log').exists()}"
    )


def test_30_istek_boyutu_muhasebesi() -> tuple[bool, str]:
    pdf_bayt = 4_685_521
    xlsx_bayt = 226_715
    ekler = [
        {
            "filename": "liste.pdf",
            "content_type": posta._MIME["pdf"],
            "content": base64.b64encode(b"x" * pdf_bayt).decode("ascii"),
        },
        {
            "filename": "liste.xlsx",
            "content_type": posta._MIME["excel"],
            "content": base64.b64encode(b"y" * xlsx_bayt).decode("ascii"),
        },
    ]
    adresler = ["a@test", "b@test"]
    limit = 6_291_456
    ham_toplam = pdf_bayt + xlsx_bayt
    istek = posta._istek_boyutu(
        adresler,
        posta.konu_metni("Aralık", 2026, ["pdf", "excel"]),
        posta.govde_metni("Aralık", 2026),
        ekler,
    )
    gruplar = posta._ek_gruplari(ekler, limit, adresler, "Aralık", 2026)
    kosul = (
        ham_toplam < limit
        and istek > limit
        and len(gruplar) == 2
        and [len(grup) for grup in gruplar] == [1, 1]
        and [grup[0]["content_type"] for grup in gruplar]
        == [posta._MIME["pdf"], posta._MIME["excel"]]
    )
    return kosul, (
        f"ham={ham_toplam} istek={istek} limit={limit} "
        f"gruplar={[len(grup) for grup in gruplar]}"
    )


def test_31_pdf_tek_basina_sinir_alti() -> tuple[bool, str]:
    veri = _hazirla("t31")
    os.environ["AGENTMAIL_API_KEY"] = "test-anahtar"
    pdf_bayt = 4_710_000
    pdf = veri / "sinirda.pdf"
    pdf.write_bytes(b"z" * pdf_bayt)
    js = veri / "kucuk.json"
    js.write_text("{}", encoding="utf-8")
    ayarlar = _sentetik_ayarlar()
    adresler = ["x@test", "y@test"]
    ayarlar["alici"] = [
        {"eposta": adres, "ekler": ["pdf"], "sef": False} for adres in adresler
    ]
    limit = int(ayarlar["posta"]["maks_toplam_bayt"])
    istek = posta._istek_boyutu(
        adresler,
        posta.konu_metni("Aralık", 2026, ["pdf"]),
        posta.govde_metni("Aralık", 2026),
        [posta._ek_nesnesi(pdf, "pdf")],
    )
    yakalanan: list[dict[str, Any]] = []
    with _yamala(requests.Session, "post", _yakalayan_post(yakalanan)):
        sonuc = posta.gonder(ayarlar, "Aralık", 2026, pdf, js)
    kosul = (
        istek <= limit
        and istek > limit - 50_000
        and sonuc["basarili"] is True
        and len(yakalanan) == 1
        and yakalanan[0]["to"] == adresler
        and len(yakalanan[0]["attachments"]) == 1
        and yakalanan[0]["subject"].endswith("(PDF)")
        and [g["ekler"] for g in sonuc["gonderimler"]] == [["pdf"], ["pdf"]]
    )
    return kosul, (
        f"istek={istek} limit={limit} fark={limit - istek} "
        f"gonderim={len(yakalanan)} "
        f"to={yakalanan[0]['to'] if yakalanan else None} "
        f"ek={len(yakalanan[0]['attachments']) if yakalanan else 0}"
    )


def test_32_zip_paketleme() -> tuple[bool, str]:
    veri = _hazirla("t32")
    os.environ["AGENTMAIL_API_KEY"] = "test-anahtar"
    pdf_bayt = 4_685_521
    xlsx_bayt = 226_715
    pdf_veri = b"x" * pdf_bayt
    xlsx_veri = b"y" * xlsx_bayt
    pdf = veri / "liste.pdf"
    pdf.write_bytes(pdf_veri)
    js = veri / "kucuk.json"
    js.write_text("{}", encoding="utf-8")
    xlsx = veri / "liste.xlsx"
    xlsx.write_bytes(xlsx_veri)
    ayarlar = _sentetik_ayarlar()
    ayarlar["posta"]["paket"] = "zip"
    adresler = ["x@test", "y@test"]
    ayarlar["alici"] = [
        {"eposta": adres, "ekler": ["pdf", "excel"], "sef": False}
        for adres in adresler
    ]
    yakalanan: list[dict[str, Any]] = []
    with _yamala(requests.Session, "post", _yakalayan_post(yakalanan)):
        sonuc = posta.gonder(ayarlar, "Aralık", 2026, pdf, js, excel_yolu=xlsx)
    durum = calistir._posta_durumunu_birlestir(
        calistir._bos_posta(ayarlar), sonuc, ayarlar
    )["alici_durumu"]

    ek = yakalanan[0]["attachments"][0] if yakalanan else {}
    zip_adi = ek.get("filename", "")
    icerik = base64.b64decode(ek.get("content", ""))
    with zipfile.ZipFile(io.BytesIO(icerik)) as z:
        adlar = z.namelist()
        pdf_ok = z.read("liste.pdf") == pdf_veri
        xlsx_ok = z.read("liste.xlsx") == xlsx_veri
    kosul = (
        sonuc["basarili"] is True
        and len(yakalanan) == 1
        and yakalanan[0]["to"] == adresler
        and yakalanan[0]["subject"].endswith("(PDF + Excel)")
        and len(yakalanan[0]["attachments"]) == 1
        and zip_adi.endswith(".zip")
        and ek.get("content_type") == posta._MIME["zip"]
        and set(adlar) == {"liste.pdf", "liste.xlsx"}
        and pdf_ok
        and xlsx_ok
        and all(
            durum[adres]["basarili"] is True
            and durum[adres]["ekler"] == ["pdf", "excel"]
            for adres in adresler
        )
    )
    return kosul, (
        f"gonderim={len(yakalanan)} zip={zip_adi} icerik={adlar} "
        f"pdf_ok={pdf_ok} xlsx_ok={xlsx_ok} "
        f"ekler={[durum[a]['ekler'] for a in adresler]}"
    )


def test_33_gercek_6_alici_tek_zip() -> tuple[bool, str]:
    veri = _hazirla("t33")
    os.environ["AGENTMAIL_API_KEY"] = "test-anahtar"
    pdf = veri / "liste.pdf"
    pdf.write_bytes(b"x" * 4_685_521)
    js = veri / "kucuk.json"
    js.write_text("{}", encoding="utf-8")
    xlsx = veri / "liste.xlsx"
    xlsx.write_bytes(b"y" * 226_715)
    ayarlar = _ayarlar()  # gerçek 6 alıcı, paket=zip
    adresler = [alici["eposta"] for alici in ayarlar["alici"]]
    limit = int(ayarlar["posta"]["maks_toplam_bayt"])
    yakalanan: list[dict[str, Any]] = []
    with _yamala(requests.Session, "post", _yakalayan_post(yakalanan)):
        sonuc = posta.gonder(ayarlar, "Aralık", 2026, pdf, js, excel_yolu=xlsx)
    ek = yakalanan[0]["attachments"][0] if yakalanan else {}
    istek = (
        len(json.dumps(yakalanan[0], allow_nan=False).encode("utf-8"))
        if yakalanan
        else 0
    )
    kosul = (
        sonuc["basarili"] is True
        and len(ayarlar["alici"]) == 6
        and len(yakalanan) == 1
        and yakalanan[0]["to"] == adresler
        and len(yakalanan[0]["attachments"]) == 1
        and ek.get("filename", "").endswith(".zip")
        and yakalanan[0]["subject"].endswith("(PDF + Excel)")
        and istek <= limit
        and all(g["basarili"] for g in sonuc["gonderimler"])
        and all(g["ekler"] == ["pdf", "excel"] for g in sonuc["gonderimler"])
    )
    return kosul, (
        f"alici={len(ayarlar['alici'])} gonderim={len(yakalanan)} "
        f"zip={ek.get('filename')} istek={istek} limit={limit} "
        f"to={yakalanan[0]['to'] if yakalanan else None}"
    )


def test_34_basari_tek_bildirim() -> tuple[bool, str]:
    veri = _hazirla("t34")
    ayarlar = _sentetik_ayarlar()
    indirmeler: list[int] = []
    mesajlar: list[str] = []
    with _bildirim_ortami(mesajlar):
        kod = _calistir(
            ["--ay", AY, "--zorla"],
            veri,
            _sahte_pdf_getir(indirmeler),
            _PostaSirasi([{}]),
            ayarlar=ayarlar,
        )
    manifest = _manifest(veri)
    beklenen = (
        f"✅ Mekanik birim fiyat tamamlandı: Aralık 2026 — "
        f"{manifest['poz_sayisi']} poz, {len(ayarlar['alici'])} alıcı."
    )
    kosul = kod == 0 and mesajlar == [beklenen]
    return kosul, f"exit={kod} mesaj={mesajlar}"


def test_35_hata_gun_alti_sessiz() -> tuple[bool, str]:
    veri = _hazirla("t35")
    mesajlar: list[str] = []

    def getir(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        raise csb.YayinlanmamisHata("test")

    class Gun4(datetime):
        @classmethod
        def now(cls, tz: Any = None) -> datetime:
            return datetime(2026, 12, 4, 10, 0, tzinfo=tz)

    with _bildirim_ortami(mesajlar), _yamala(calistir, "datetime", Gun4), \
            _yamala(calistir, "_simdi",
                    lambda: Gun4.now(calistir.ISTANBUL)):
        kod = _calistir(["--ay", AY, "--zorla"], veri, getir)
    kosul = kod == 3 and mesajlar == []
    return kosul, f"exit={kod} mesaj={mesajlar}"


def test_36_hata_gun5_nedenli() -> tuple[bool, str]:
    veri = _hazirla("t36")
    mesajlar: list[str] = []

    def getir(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        raise csb.YayinlanmamisHata("test")

    class Gun5(datetime):
        @classmethod
        def now(cls, tz: Any = None) -> datetime:
            return datetime(2026, 12, 5, 10, 0, tzinfo=tz)

    with _bildirim_ortami(mesajlar), _yamala(calistir, "datetime", Gun5), \
            _yamala(calistir, "_simdi",
                    lambda: Gun5.now(calistir.ISTANBUL)):
        kod = _calistir(["--ay", AY, "--zorla"], veri, getir)
    beklenen = (
        "❌ Mekanik birim fiyat tamamlanamadı: Aralık 2026 — "
        "ayın 5'i geçti, liste bulunamadı"
    )
    kosul = kod == 4 and mesajlar == [beklenen]
    return kosul, f"exit={kod} mesaj={mesajlar}"


def test_37_zaten_tamam_sessiz() -> tuple[bool, str]:
    veri = _hazirla("t37")
    ayarlar = _sentetik_ayarlar()
    indirmeler: list[int] = []
    getir = _sahte_pdf_getir(indirmeler)
    sahte_posta = _PostaSirasi([{}])
    ilk = _calistir(
        ["--ay", AY, "--zorla"], veri, getir, sahte_posta, ayarlar=ayarlar
    )
    manifest = _manifest(veri)
    tamam = manifest["posta"]["gonderildi"] is True

    mesajlar: list[str] = []
    with _bildirim_ortami(mesajlar):
        kod = _calistir(["--ay", AY], veri, getir, sahte_posta, ayarlar=ayarlar)
    kosul = (
        ilk == 0
        and tamam
        and kod == 0
        and mesajlar == []
        and len(indirmeler) == 1
    )
    return kosul, (
        f"ilk={ilk} exit={kod} tamam={tamam} mesaj={mesajlar} "
        f"indirme={len(indirmeler)}"
    )


def test_38_kuru_sessiz() -> tuple[bool, str]:
    veri = _hazirla("t38")
    ayarlar = _sentetik_ayarlar()
    indirmeler: list[int] = []
    mesajlar: list[str] = []
    with _bildirim_ortami(mesajlar):
        kod = _calistir(
            ["--ay", AY, "--kuru", "--zorla"],
            veri,
            _sahte_pdf_getir(indirmeler),
            _PostaSirasi([{}]),
            ayarlar=ayarlar,
        )
    kosul = kod == 0 and mesajlar == [] and len(indirmeler) == 1
    return kosul, f"exit={kod} mesaj={mesajlar} indirme={len(indirmeler)}"


def test_39_herkese_ozet() -> tuple[bool, str]:
    veri = _hazirla("t39")
    ayarlar = _sentetik_ayarlar()
    ayarlar["posta"]["paket"] = "zip"
    for alici in ayarlar["alici"]:
        alici["ekler"] = ["pdf", "excel"]
    indirmeler: list[int] = []
    getir = _sahte_pdf_getir(indirmeler)
    sahte_posta = _PostaSirasi([{}])
    ilk = _calistir(
        ["--ay", AY, "--zorla"], veri, getir, sahte_posta, ayarlar=ayarlar
    )

    mesajlar: list[str] = []
    with _bildirim_ortami(mesajlar):
        kod = _calistir(
            ["--ay", AY, "--herkese"], veri, getir, sahte_posta, ayarlar=ayarlar
        )
    beklenen = (
        f"✅ Mekanik birim fiyat yeniden gönderildi: Aralık 2026 — "
        f"{_manifest(veri)['poz_sayisi']} poz, {len(ayarlar['alici'])} alıcı."
    )
    kosul = ilk == 0 and kod == 0 and mesajlar == [beklenen]
    return kosul, f"ilk={ilk} exit={kod} mesaj={mesajlar}"


def _kontrol(ad: str, kosul: bool, ayrinti: str) -> None:
    """Bir test sonucunu yazdırır ve kaydeder."""
    SONUCLAR.append(kosul)
    print(f"{'PASS' if kosul else 'FAIL'} - {ad} | {ayrinti}")


def _calistir_test(ad: str, fonksiyon: Callable[[], tuple[bool, str]]) -> None:
    """Bir testi hataya dayanıklı biçimde çalıştırır."""
    try:
        kosul, ayrinti = fonksiyon()
    except Exception as hata:  # testin kendisi çökerse FAIL sayılır
        kosul, ayrinti = False, f"{type(hata).__name__}: {hata}"
    _kontrol(ad, kosul, ayrinti)


def main() -> int:
    """Tüm testleri sırayla çalıştırır."""
    if not PDF.exists():
        print(f"FAIL - test PDF bulunamadı: {PDF}")
        return 1

    testler = [
        ("01 kesik PDF reddi", test_01_kesik_pdf),
        ("02 bozuk PDF imzası", test_02_imza_bozuk),
        ("03 %%EOF yok", test_03_eof_yok),
        ("04 kuru posta göndermez", test_04_kuru_posta_yok),
        ("05 ikinci kuru indirmez", test_05_ikinci_kuru_indirmez),
        ("06 posta hatası exit 5", test_06_posta_hatasi),
        ("07 yalnız başarısız alıcı", test_07_yalniz_basarisiza),
        ("08 tamam idempotent", test_08_tamam_idempotent),
        ("09 ekler ve gövde", test_09_ekler_ve_govde),
        ("10 rolling 3 ay", test_10_rolling),
        ("11 exit 3 ve exit 4", test_11_yayin_yok),
        ("12 eksik poz metriği", test_12_eksik_poz_metrigi),
        ("13 PDF link seçimi", test_13_pdf_linki_secimi),
        ("14 küçük tek mail", test_14_kucuk_tek_mail),
        ("15 eksik JSON tekrarı", test_15_eksik_json_tekrar),
        ("16 tek ek limiti", test_16_tek_ek_limiti),
        ("17 kuru posta korunur", test_17_kuru_posta_korunur),
        ("18 gerçek ayarlarda JSON eki yok", test_18_gercek_ayarlarda_json_ekli_yok),
        ("19 yeni alıcıya yalnız gönderim", test_19_yeni_aliciya_yalniz_gonderim),
        ("20 gerçek ayarlarda 6 alıcı", test_20_gercek_ayarlar_alici_listesi),
        ("21 Excel üretimi", test_21_excel_uretimi),
        ("22 pdf+excel alıcısı", test_22_pdf_excel_alicisi),
        ("23 Excel eki yoksa", test_23_excel_eksi_yok),
        ("24 Excel saklama", test_24_excel_saklama),
        ("25 tek mail çok alıcı", test_25_tek_mail_cok_alici),
        ("26 limit aşımı bölme", test_26_limit_asimi_bolme),
        ("27 karışık ek setleri", test_27_karisik_setler),
        ("28 herkese yeniden gönderim", test_28_herkese_yeniden_gonderim),
        ("29 herkese geçersiz kombinasyon", test_29_herkese_gecersiz_kombinasyon),
        ("30 istek boyutu muhasebesi", test_30_istek_boyutu_muhasebesi),
        ("31 PDF tek başına sınır altı", test_31_pdf_tek_basina_sinir_alti),
        ("32 ZIP paketleme", test_32_zip_paketleme),
        ("33 gerçek 6 alıcı tek ZIP", test_33_gercek_6_alici_tek_zip),
        ("34 başarı tek bildirim", test_34_basari_tek_bildirim),
        ("35 hata gün<5 sessiz", test_35_hata_gun_alti_sessiz),
        ("36 hata gün>=5 nedenli", test_36_hata_gun5_nedenli),
        ("37 zaten tamam sessiz", test_37_zaten_tamam_sessiz),
        ("38 kuru sessiz", test_38_kuru_sessiz),
        ("39 herkese özet", test_39_herkese_ozet),
    ]
    for ad, fonksiyon in testler:
        _calistir_test(ad, fonksiyon)

    print(f"\n{sum(SONUCLAR)}/{len(SONUCLAR)} PASS")
    return 0 if all(SONUCLAR) else 1


if __name__ == "__main__":
    sys.exit(main())
