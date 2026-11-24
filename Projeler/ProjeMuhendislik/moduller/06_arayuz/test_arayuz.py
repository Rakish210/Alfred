"""Modül 6 testleri — GERÇEK HTTP isteği atılır, yanıt JSON'u doğrulanır.

Sunucu bir thread'de gerçek bir sokete bağlanır (port=0), urllib ile GET/POST
yapılır ve fixture sonunda kapatılır. 'Dosya yazıldı' demek kanıt değildir.

Formül portu kontrolü: index.html içinde fiziksel katsayı/formül sayısal
sabitlerinden hiçbiri bulunmaz; hesap yalnızca Python modüllerindedir.
"""

import json
import math
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

import arayuz as az
import irtifa as ir
import psikrometri as psi

_INDEX = Path(__file__).resolve().parent / "index.html"
# İstemcide görünmemesi gereken, modüllerden kopyalanmış fiziksel sabitler.
_FORMUL_IZLERI = (
    "0.621945", "5.25577", "2.25577", "101.325", "2501.0",
    "1.3914993", "4.1635019", "9.80665", "287.05287",
)


@pytest.fixture(scope="module")
def taban_url():
    """Gerçek ThreadingHTTPServer + gerçek soket; test bitince kapatılır."""
    sunucu = az.sunucu_olustur(port=0)
    konis = threading.Thread(target=sunucu.serve_forever, daemon=True)
    konis.start()
    port = sunucu.server_address[1]
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        sunucu.shutdown()
        sunucu.server_close()
        konis.join(timeout=5)


def _get(taban_url, yol):
    with urllib.request.urlopen(taban_url + yol, timeout=5) as yanit:
        return yanit.status, yanit.read(), yanit.headers.get("Content-Type", "")


def _post(taban_url, yol, veri):
    istek = urllib.request.Request(
        taban_url + yol,
        data=json.dumps(veri, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(istek, timeout=5) as yanit:
            return yanit.status, json.loads(yanit.read().decode("utf-8"))
    except urllib.error.HTTPError as hata:
        return hata.code, json.loads(hata.read().decode("utf-8"))


class TestGercekHTTP:
    def test_get_index_html(self, taban_url):
        durum, govde, tur = _get(taban_url, "/")
        metin = govde.decode("utf-8")
        assert durum == 200
        assert "text/html" in tur
        assert "<form" in metin
        assert "P_kPa" in metin and "z_m" in metin
        assert "fetch(" in metin  # formu sunucuya gönderiyor

    def test_bilinmeyen_yol_404(self, taban_url):
        with pytest.raises(urllib.error.HTTPError) as hata:
            _get(taban_url, "/bu-yol-yok")
        assert hata.value.code == 404

    def test_post_yanlis_yol_404(self, taban_url):
        durum, jsonnesne = _post(taban_url, "/api/yok", {"T_db_C": 35})
        assert durum == 404
        assert jsonnesne["ok"] is False


class TestPBasinciSozlesmesi:
    def test_P_kPa_ile_gercek_sonuc(self, taban_url):
        P = ir.P_ISA_modul1_kPa(1000.0)
        durum, jsonnesne = _post(taban_url, "/api/hesap", {
            "T_db_C": 35.0, "T_wb_C": 19.0, "P_kPa": P,
        })
        assert durum == 200
        assert jsonnesne["ok"] is True
        assert jsonnesne["P_kPa_uretilen"] is False
        assert "kullanıcı girdisi" in jsonnesne["P_kPa_kaynagi"]
        assert math.isclose(jsonnesne["P_kPa"], P, rel_tol=1e-12)
        ref = psi.psikrometrik_durum(35.0, 19.0, P)
        for anahtar, deger in ref.items():
            assert math.isclose(jsonnesne["psikrometrik_durum"][anahtar], deger,
                                rel_tol=1e-12, abs_tol=1e-12)

    def test_irtifa_ile_P_modul4_uretiliyor(self, taban_url):
        durum, jsonnesne = _post(taban_url, "/api/hesap", {
            "T_db_C": 35.0, "T_wb_C": 19.0, "z_m": 1000.0,
        })
        assert durum == 200
        assert jsonnesne["ok"] is True
        assert jsonnesne["P_kPa_uretilen"] is True
        assert "Modül 4" in jsonnesne["P_kPa_kaynagi"]
        assert math.isclose(jsonnesne["P_kPa"], ir.P_ISA_modul1_kPa(1000.0), rel_tol=1e-12)
        assert jsonnesne["girdi_ozeti"]["P_kPa_gonderildi"] is None

    def test_P_kPa_zorunlu(self, taban_url):
        durum, jsonnesne = _post(taban_url, "/api/hesap", {
            "T_db_C": 35.0, "T_wb_C": 19.0,
        })
        assert durum == 400
        assert jsonnesne["ok"] is False
        assert "P_kPa zorunludur" in jsonnesne["hata"]

    def test_gecersiz_yas_termometre_reddedilir(self, taban_url):
        durum, jsonnesne = _post(taban_url, "/api/hesap", {
            "T_db_C": 20.0, "T_wb_C": 30.0, "P_kPa": 101.325,
        })
        assert durum == 400
        assert jsonnesne["ok"] is False
        assert "yaş termometre" in jsonnesne["hata"].lower()

    def test_geçersiz_json_reddedilir(self, taban_url):
        istek = urllib.request.Request(
            taban_url + "/api/hesap", data=b"{bozuk",
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as hata:
            urllib.request.urlopen(istek, timeout=5)
        assert hata.value.code == 400


class TestTekKaynakVeBilinmeyenler:
    def test_istemcide_formul_portu_yok(self):
        metin = _INDEX.read_text(encoding="utf-8")
        bulunan = [iz for iz in _FORMUL_IZLERI if iz in metin]
        assert bulunan == [], f"JS/HTML içinde formül izi: {bulunan}"

    def test_bilinmeyenler_dogrulanamadi_tasiyor(self, taban_url):
        durum, jsonnesne = _post(taban_url, "/api/hesap", {
            "T_db_C": 35.0, "T_wb_C": 19.0, "z_m": 1000.0,
        })
        assert durum == 200
        assert len(jsonnesne["bilinmeyenler"]) >= 5
        for b in jsonnesne["bilinmeyenler"]:
            assert b["durum"] == "doğrulanamadı"
            assert b["sebep"].strip()
        assert "Python modüllerinde" in jsonnesne["not"]

    def test_sunucu_ayni_sonucu_tekrar_veriyor(self, taban_url):
        girdi = {"T_db_C": 35.0, "T_wb_C": 19.0, "z_m": 1000.0}
        _, bir = _post(taban_url, "/api/hesap", girdi)
        _, iki = _post(taban_url, "/api/hesap", girdi)
        assert bir["psikrometrik_durum"] == iki["psikrometrik_durum"]
        assert bir["P_kPa"] == iki["P_kPa"]
