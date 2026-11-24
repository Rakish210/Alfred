"""Modül 6 — stdlib ``http.server`` tabanlı, hesaplamayı Python'a bırakan arayüz.

TEK KAYNAK İLKESİ
-----------------
İstemcide (HTML/JS) HİÇBİR formül veya fiziksel katsayı YOKTUR. Form yalnızca
girdi toplar, ``POST /api/hesap`` ile sunucuya gönderir; tüm hesap Modül 1
(psikrometri) ve Modül 4 (irtifa/datum) fonksiyonlarında yapılır. Böylece
çift kod (JS + Python) drift'i oluşmaz.

P_kPa sözleşmesi
----------------
``P_kPa`` zorunlu alandır; hiçbir yerde varsayılan verilmez. İstemci ``z_m``
irtifasını gönderirse ``P_kPa`` Modül 4'ün ``P_ISA_modul1_kPa`` fonksiyonuyla
ÜRETİLİR ve yanıtta kaynağıyla birlikte kullanıcıya gösterilir. Ne ``P_kPa``
ne ``z_m`` verilirse istek ``400`` ile reddedilir.

Bilinmeyen EGM/IAC/kişi katsayıları ve belirsizlik bandı uydurulmaz;
Modül 5'in ``BILINMEYENLER`` listesi yanıtta ``doğrulanamadı`` olarak taşınır.

Kaynaklar ve doğrulama kanıtı: KAYNAKLAR.md
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

_KOK = Path(__file__).resolve().parent
_MODULLER = _KOK.parent
_INDEX = _KOK / "index.html"


def _dosyadan_modul(ad: str, yol: Path):
    """Modülleri cwd/sys.path'e bağımlı olmadan dosya yolundan yükler."""
    spec = importlib.util.spec_from_file_location(ad, yol)
    if spec is None or spec.loader is None:
        raise ImportError(f"Modül yüklenemedi: {yol}")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


psi = _dosyadan_modul("psi_arayuz", _MODULLER / "01_psikrometri" / "psikrometri.py")
ir = _dosyadan_modul("irtifa_arayuz", _MODULLER / "04_irtifa_datum" / "irtifa.py")
rp = _dosyadan_modul("rapor_arayuz", _MODULLER / "05_rapor" / "rapor.py")


def _sayi(deger, ad: str) -> float:
    """Zorunlu sayısal alan doğrulaması; boş/None değer için varsayılan YOK."""
    if deger is None or (isinstance(deger, str) and not deger.strip()):
        raise ValueError(f"{ad} zorunludur; varsayılan yok")
    if isinstance(deger, bool):
        raise ValueError(f"{ad} sayı olmalı: {deger!r}")
    try:
        sonuc = float(deger)
    except (TypeError, ValueError):
        raise ValueError(f"{ad} sayı olmalı: {deger!r}") from None
    if not math.isfinite(sonuc):
        raise ValueError(f"{ad} sonlu olmalı: {deger!r}")
    return sonuc


def hesapla(girdi: dict) -> dict:
    """Form girdisini tek kaynak modüllere geçirir, JSON yanıtı üretir.

    ``z_m`` verilmişse ``P_kPa`` Modül 4 ile üretilir; verilmemişse ``P_kPa``
    kullanıcıdan zorunlu olarak istenir. Psikrometrik durum Modül 1'den gelir.
    """
    if not isinstance(girdi, dict):
        raise ValueError("İstek gövdesi JSON nesnesi olmalı")

    T_db_C = _sayi(girdi.get("T_db_C"), "T_db_C")
    T_wb_C = _sayi(girdi.get("T_wb_C"), "T_wb_C")
    z_ham = girdi.get("z_m")
    P_ham = girdi.get("P_kPa")

    z_verildi = not (z_ham is None or (isinstance(z_ham, str) and not z_ham.strip()))
    P_verildi = not (P_ham is None or (isinstance(P_ham, str) and not P_ham.strip()))

    if not z_verildi and not P_verildi:
        raise ValueError("P_kPa zorunludur (z_m verilmediyse); varsayılan yok")

    if z_verildi:
        z_m = _sayi(z_ham, "z_m")
        P_kPa = ir.P_ISA_modul1_kPa(z_m)  # Modül 4 — katsayı burada tekrarlanmaz
        kaynak = f"Modül 4 — P_ISA_modul1_kPa({z_m:g} m), ICAO/ISA"
        uretilen = True
    else:
        z_m = None
        P_kPa = _sayi(P_ham, "P_kPa")
        kaynak = "kullanıcı girdisi (doğrudan ölçüm/Component P_kPa)"
        uretilen = False

    durum = psi.psikrometrik_durum(T_db_C, T_wb_C, P_kPa)  # Modül 1 — tek kaynak

    return {
        "ok": True,
        "girdi_ozeti": {
            "T_db_C": T_db_C,
            "T_wb_C": T_wb_C,
            "z_m": z_m,
            "P_kPa_gonderildi": None if uretilen else P_kPa,
        },
        "P_kPa": P_kPa,
        "P_kPa_kaynagi": kaynak,
        "P_kPa_uretilen": uretilen,
        "psikrometrik_durum": durum,
        "bilinmeyenler": [dict(b) for b in rp.BILINMEYENLER],
        "not": "Hesap yalnızca Python modüllerinde yapılır; istemcide formül/katsayı yoktur.",
    }


class HesapHandler(BaseHTTPRequestHandler):
    """GET / → index.html; POST /api/hesap → JSON. Başka yol 404."""

    server_version = "ProjeMuhendislik-Arayuz/1.0"

    def _gonder(self, durum_kodu: int, govde: bytes, icerik_tipi: str) -> None:
        self.send_response(durum_kodu)
        self.send_header("Content-Type", icerik_tipi)
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)

    def _json_gonder(self, durum_kodu: int, nesne: dict) -> None:
        govde = json.dumps(nesne, ensure_ascii=False).encode("utf-8")
        self._gonder(durum_kodu, govde, "application/json; charset=utf-8")

    def do_GET(self) -> None:
        yol = urlparse(self.path).path
        if yol in ("/", "/index.html"):
            if not _INDEX.exists():
                self._json_gonder(500, {"ok": False, "hata": "index.html bulunamadı"})
                return
            self._gonder(200, _INDEX.read_bytes(), "text/html; charset=utf-8")
        else:
            self._json_gonder(404, {"ok": False, "hata": "Bulunamadı"})

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/hesap":
            self._json_gonder(404, {"ok": False, "hata": "Bulunamadı"})
            return
        try:
            uzunluk = int(self.headers.get("Content-Length", "0"))
            ham = self.rfile.read(uzunluk).decode("utf-8")
            girdi = json.loads(ham) if ham else {}
        except (ValueError, UnicodeDecodeError):
            self._json_gonder(400, {"ok": False, "hata": "Geçerli JSON gövdesi gerekli"})
            return
        try:
            sonuc = hesapla(girdi)
        except (ValueError, TypeError, KeyError, ZeroDivisionError) as exc:
            self._json_gonder(400, {"ok": False, "hata": str(exc)})
            return
        self._json_gonder(200, sonuc)

    def log_message(self, format: str, *args) -> None:
        # Test çıktısını gürültüyle doldurma; hatalar yine yanıtta görünür.
        return


def sunucu_olustur(port: int = 0, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    """Testler için gerçek sunucu nesnesi (port=0 → boş port, gerçek soket)."""
    return ThreadingHTTPServer((host, port), HesapHandler)


def sunucu_calistir(port: int = 8765, host: str = "127.0.0.1") -> None:
    """CLI: arayüzü başlatır ve Ctrl+C'ye kadar çalışır."""
    sunucu = ThreadingHTTPServer((host, port), HesapHandler)
    print(f"ProjeMuhendislik arayüzü: http://{host}:{sunucu.server_port}/", flush=True)
    print("Hesap tek kaynak: Python modülleri (Modül 1 + Modül 4).", flush=True)
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        sunucu.server_close()


def main(argv=None) -> None:
    ayr = argparse.ArgumentParser(description="ProjeMuhendislik HTML/JS arayüz sunucusu")
    ayr.add_argument("--port", type=int, default=8765, help="dinlenecek port (öntanımlı 8765)")
    ayr.add_argument("--host", default="127.0.0.1", help="bağlanacak adres")
    args = ayr.parse_args(argv)
    sunucu_calistir(args.port, args.host)


if __name__ == "__main__":
    main()
