"""Modül 5 testleri — önce yazıldı, uygulama yokken ERROR/FAILED beklenir.

Testler gerçek dosya yazar ve GERİ OKUR: JSON parse, xlsx openpyxl ile
data_only=True/False okuma. 'Dosya yazıldı, exit code 0' yeterli kanıt değildir.

Girdiler Modül 1-4 testlerinde kullanılan gerçek senaryo değerleridir;
kaynaksız katsayı veya uydurma referans sonucu içermez.
"""

import importlib.util
import json
import math
import zipfile
from pathlib import Path

import openpyxl
import pytest

import rapor as rp


def _psychrolib():
    if importlib.util.find_spec("psychrolib") is None:
        return None
    import psychrolib

    psychrolib.SetUnitSystem(psychrolib.SI)
    return psychrolib


@pytest.fixture(scope="module")
def rapor():
    return rp.birlesik_rapor(rp.ornek_girdi())


@pytest.fixture(scope="module")
def json_dosya(tmp_path_factory, rapor):
    yol = tmp_path_factory.mktemp("json") / "rapor.json"
    rp.json_yaz(rapor, yol)
    return yol


@pytest.fixture(scope="module")
def excel_dosya(tmp_path_factory, rapor):
    yol = tmp_path_factory.mktemp("xlsx") / "rapor.xlsx"
    rp.excel_yaz(rapor, yol)
    return yol


# ------------------------------------------------------------------ sözleşme
class TestRaporSozlesmesi:
    def test_sema_surumu_ayrim_ve_gecerli(self, rapor):
        assert rapor["sema_surumu"] == rp.JSON_SCHEMA_VERSION
        assert rapor["birim_sistemi"] == "SI"

    def test_butun_satirlarda_kaynak_ve_belirsizlik_alani(self, rapor):
        satirlar = rapor["hesap_satirlari"]
        assert len(satirlar) >= 15
        for s in satirlar:
            assert s["kaynak"].strip(), s
            assert "belirsizlik_bandi" in s, s
            assert s["durum"] in ("hesaplandi", "dogrlanamadi", "veri_yok"), s

    def test_modul_kapsamasi_dort(self, rapor):
        moduller = {s["modul"] for s in rapor["hesap_satirlari"]}
        assert moduller == {"01_psikrometri", "02_karisim", "03_yuk", "04_irtifa_datum"}

    def test_girdi_degistirilmiyor(self, rapor):
        g = rp.ornek_girdi()
        once = json.dumps(g, sort_keys=True)
        rp.birlesik_rapor(g)
        assert json.dumps(g, sort_keys=True) == once

    def test_kaynak_zorunlu(self):
        with pytest.raises(ValueError):
            rp.hesap_satiri("m", "a", "b", 1.0, "birim", "   ", None)

    def test_bilinmeyenler_acik_liste(self, rapor):
        bilinmeyenler = rapor["bilinmeyenler"]
        assert bilinmeyenler
        for b in bilinmeyenler:
            assert b["durum"] == "doğrulanamadı"
            assert b["sebep"].strip()

    def test_P_basinci_irtifadan_geliyor(self, rapor):
        by = {(s["modul"], s["ad"], s["alan"]): s["deger"] for s in rapor["hesap_satirlari"]}
        p4 = by[("04_irtifa_datum", "irtifa_satiri", "P_kPa")]
        p1 = by[("01_psikrometri", "psikrometrik_durum", "P_kPa")]
        p3 = rapor["yuk_sonucu"]["P_kPa"]
        assert p1 == p4
        assert p3 == p4

    def test_EGM_veri_yoksa_datum_null(self, rapor):
        d = rapor["irtifa_satiri"]["datum"]
        assert d["datum_duzeltmesi_m"] is None
        assert d["durum"] == "veri_yok"
        assert rapor["irtifa_satiri"]["belirsizlik_bandi"]["z_bandi_m"] is None

    def test_enerji_dengesi_ve_SHR(self, rapor):
        t = rapor["yuk_sonucu"]
        assert math.isclose(t["q_sensible_W"] + t["q_latent_W"], t["q_total_W"], rel_tol=1e-12)
        km = rp.km  # Modül 2'nin SHR fonksiyonu, rapor nesnesine serileştirilmez
        assert math.isclose(t["SHR"], km.shr(t["q_sensible_W"], t["q_total_W"]), rel_tol=1e-12)


# ---------------------------------------------------------------------- JSON
class TestJSON:
    def test_dosya_gercekten_var(self, json_dosya):
        assert json_dosya.exists()
        assert json_dosya.stat().st_size > 1000

    def test_parse_ve_roundtrip(self, json_dosya, rapor):
        metin = json_dosya.read_text(encoding="utf-8")
        okunan = json.loads(metin)
        assert okunan == rapor
        assert rp.json_oku(json_dosya) == rapor

    def test_turkce_karakterler_bozulmadi(self, json_dosya):
        metin = json_dosya.read_text(encoding="utf-8")
        assert "doğrulanamadı" in metin
        assert "belirsizlik_bandi" in metin

    def test_yanlis_surum_reddedilir(self, tmp_path):
        yol = tmp_path / "yanlis.json"
        veri = {"sema_surumu": "0.0.0"}
        yol.write_text(json.dumps(veri), encoding="utf-8")
        with pytest.raises(ValueError):
            rp.json_oku(yol)

    def test_null_degerleri_korunuyor(self, json_dosya):
        okunan = json.loads(json_dosya.read_text(encoding="utf-8"))
        assert okunan["irtifa_satiri"]["datum"]["datum_duzeltmesi_m"] is None
        assert okunan["irtifa_satiri"]["belirsizlik_bandi"]["P_bandi_kPa"] is None


# ---------------------------------------------------------------------- Excel
class TestExcel:
    def test_dosya_gercek_xlsx(self, excel_dosya):
        assert excel_dosya.exists()
        assert excel_dosya.stat().st_size > 3000
        assert zipfile.is_zipfile(excel_dosya)

    def test_sayfa_isimleri(self, excel_dosya):
        wb = openpyxl.load_workbook(excel_dosya)
        assert wb.sheetnames == ["Ozet", "HesapSatirlari", "Bilinmeyenler", "Kaynaklar"]
        wb.close()

    def test_satir_sayisi_gercek_veriyle_uyuyor(self, excel_dosya, rapor):
        wb = openpyxl.load_workbook(excel_dosya, data_only=True)
        ws = wb["HesapSatirlari"]
        assert ws.max_row == len(rapor["hesap_satirlari"]) + 1
        wb.close()

    def test_geri_okuma_degerleri_eslesiyor(self, excel_dosya, rapor):
        wb = openpyxl.load_workbook(excel_dosya, data_only=True)
        ws = wb["HesapSatirlari"]
        basliklar = [c.value for c in ws[1]]
        idx_ad = basliklar.index("ad")
        idx_alan = basliklar.index("alan")
        idx_deger = basliklar.index("deger")
        bulunan = {}
        for satir in ws.iter_rows(min_row=2, values_only=True):
            bulunan[(satir[idx_ad], satir[idx_alan])] = satir[idx_deger]
        for s in rapor["hesap_satirlari"]:
            anahtar = (s["ad"], s["alan"])
            assert anahtar in bulunan, anahtar
            if s["deger"] is None:
                assert bulunan[anahtar] == "null"  # bilinmeyen açıkça null yazılır
            else:
                assert math.isclose(bulunan[anahtar], s["deger"], rel_tol=1e-12, abs_tol=1e-12)
        wb.close()

    def test_kaynak_ve_band_sutunlari_dolu(self, excel_dosya):
        wb = openpyxl.load_workbook(excel_dosya, data_only=True)
        ws = wb["HesapSatirlari"]
        basliklar = [c.value for c in ws[1]]
        ik = basliklar.index("kaynak")
        ib = basliklar.index("belirsizlik_bandi")
        for satir in ws.iter_rows(min_row=2, values_only=True):
            assert isinstance(satir[ik], str) and satir[ik].strip()
            assert isinstance(satir[ib], str) and satir[ib].strip()
        wb.close()

    def test_formuller_hardcoded_sonuc_degil(self, excel_dosya):
        wb = openpyxl.load_workbook(excel_dosya, data_only=False)
        ws = wb["Ozet"]
        assert ws["B7"].data_type == "f"
        assert ws["B7"].value == "=B5+B6"
        assert ws["B8"].data_type == "f"
        assert ws["B8"].value == "=B5/B7"
        assert wb.calculation.fullCalcOnLoad is True
        wb.close()

    def test_formul_hucrelerinin_onbellik_degeri_yok(self, excel_dosya):
        # openpyxl formülü değerlendirmez; bu yüzden cache null olmalı (skill kuralı).
        wb = openpyxl.load_workbook(excel_dosya, data_only=True)
        assert wb["Ozet"]["B7"].value is None
        assert wb["Ozet"]["B8"].value is None
        wb.close()

    def test_bilinmeyenler_sayfasi_null_ve_dogrulanamadi(self, excel_dosya):
        wb = openpyxl.load_workbook(excel_dosya, data_only=True)
        metinler = [str(c.value) for row in wb["Bilinmeyenler"].iter_rows() for c in row if c.value is not None]
        assert any("doğrulanamadı" in m for m in metinler)
        assert any("null" in m for m in metinler)
        wb.close()

    def test_stil_kurallari(self, excel_dosya):
        wb = openpyxl.load_workbook(excel_dosya)
        ws = wb["HesapSatirlari"]
        assert ws.freeze_panes == "A2"
        assert ws.auto_filter.ref is not None
        assert ws["A1"].font.bold is True
        assert ws["A2"].alignment.vertical == "center"
        assert ws.row_dimensions[2].height == 28
        wb.close()

    def test_skill_okuyucusuyla_geri_okuma(self, excel_dosya):
        skill = Path("/opt/data/Alfredx/skills/productivity/xlsx/scripts/xlsx_read.py")
        if not skill.exists():
            pytest.skip("xlsx skill okuyucusu bulunamadı")
        import subprocess
        import sys

        out = subprocess.run(
            [sys.executable, str(skill), str(excel_dosya), "--sheets"],
            capture_output=True, text=True, timeout=60,
        )
        assert out.returncode == 0, out.stderr
        assert "HesapSatirlari" in out.stdout


@pytest.mark.skipif(_psychrolib() is None, reason="psychrolib kurulu değil")
class TestOracle:
    def test_M1_W_psychrolib_ile(self, rapor):
        p = _psychrolib()
        by = {(s["modul"], s["ad"], s["alan"]): s["deger"] for s in rapor["hesap_satirlari"]}
        P_Pa = by[("04_irtifa_datum", "irtifa_satiri", "P_kPa")] * 1000.0
        ref = p.GetHumRatioFromTWetBulb(35.0, 19.0, P_Pa)
        assert math.isclose(by[("01_psikrometri", "psikrometrik_durum", "W_kg_kg")], ref, rel_tol=1e-9)
