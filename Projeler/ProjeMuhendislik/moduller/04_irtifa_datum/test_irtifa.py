"""Modül 4 testleri — önce yazıldı, uygulama yokken ERROR/FAILED beklenir.

Dış doğrulama kaynakları (gerçek komut çıktıları, uydurma değil):
  * ISA tablo değerleri: Springer "The Standard Atmosphere" Appendix A
    (0 m -> 101325 Pa, 1000 m -> 89874.57 Pa, 5000 m -> 54019.91 Pa).[7]
  * ISA sabitleri (g0=9.80665, p0=101325, T0=288.15, gradyan=-6.5e-3,
    R=287.05287): arXiv:2101.10744 Tablo, ICAO Doc 7488/3 atfı.[5]
  * EGM96 "better than one meter": NASA TP-1998-206861.[2]
  * EGM2008 ±5..10 cm, EGM96'ya göre 6 kat çözünürlük: Pavlis vd. 2012.[3]
  * h = H + N: NOAA/NGS Milbert & Smith.[8]
  * Çalışma zamanı oracle (kuruluysa): PsychroLib 2.5.0
    GetStandardAtmPressure = ASHRAE 2017 Ch.1 eş.3 (yuvarlatılmış katsayılar).

Testlerdeki geoid sayıları SENTETİK GİRDİDİR; gerçek EGM96/EGM2008
ölçümü değildir. Modül, gerçek noktasal geoid verisi gelmediğinde bunu
açıkça 'veri yok' olarak bildirmek zorundadır.
"""

import importlib.util
import math
import unittest

import irtifa as ir
import psikrometri as psi


def _psychrolib():
    if importlib.util.find_spec("psychrolib") is None:
        return None
    import psychrolib

    psychrolib.SetUnitSystem(psychrolib.SI)
    return psychrolib


REF_MODUL1_P1000_PA = 89874.75171767913  # Modül 1 testinden, gerçek çıktı
REF_ISA_TABLO_P1000_PA = 89874.57  # Springer Appendix A [7]
REF_ISA_TABLO_P5000_PA = 54019.91  # Springer Appendix A [7]
REF_ASHRAE_EQ3_P1000_PA = 89874.51941577366  #PsychroLib gerçek çıktısı
REF_ASHRAE_EQ3_P5000_PA = 54019.750715419774


# ------------------------------------------------------------------- basınç
class TestISAFormulleri(unittest.TestCase):
    def test_modul1_forward_ile_ayni_sonuc(self):
        for z in (0.0, 100.0, 1000.0, 5000.0, 11000.0):
            with self.subTest(z=z):
                self.assertAlmostEqual(
                    ir.P_ISA_modul1_kPa(z) * 1000.0,
                    psi.standart_atmosfer_basinci_kPa(z) * 1000.0,
                    delta=1e-9,
                )

    def test_modul1_1000m_referansi(self):
        self.assertAlmostEqual(ir.P_ISA_modul1_kPa(1000.0) * 1000.0, REF_MODUL1_P1000_PA, delta=1e-6)

    def test_klasik_ISA_tablo_1000m(self):
        self.assertAlmostEqual(ir.P_ISA_klasik_kPa(1000.0) * 1000.0, REF_ISA_TABLO_P1000_PA, delta=0.02)

    def test_klasik_ISA_tablo_5000m(self):
        self.assertAlmostEqual(ir.P_ISA_klasik_kPa(5000.0) * 1000.0, REF_ISA_TABLO_P5000_PA, delta=0.05)

    def test_ASHRAE_es3_katsayilari_ile_1000m(self):
        self.assertAlmostEqual(ir.P_ASHRAE_es3_kPa(1000.0) * 1000.0, REF_ASHRAE_EQ3_P1000_PA, delta=1e-6)

    def test_uygulama_farki_saklanmiyor(self):
        """Modül 1 ile klasik ISA arasındaki gerçek fark ölçülüp raporlanır."""
        fark_kPa = ir.ISA_farki_kPa(1000.0)  # kPa cinsinden (0.1888 Pa)
        self.assertAlmostEqual(fark_kPa, 0.0001888014595721188, delta=1e-10)
        self.assertGreater(fark_kPa, 0.0)

    def test_klasik_ISA_gecerlilik_araligi(self):
        with self.assertRaises(ValueError):
            ir.P_ISA_klasik_kPa(12000.0)
        with self.assertRaises(ValueError):
            ir.P_ISA_klasik_kPa(-6000.0)


class TestTersDonusum(unittest.TestCase):
    def test_gidis_donus_modul1(self):
        for z in (0.0, 100.0, 1000.0, 5000.0, 10000.0):
            with self.subTest(z=z):
                P = ir.P_ISA_modul1_kPa(z)
                self.assertAlmostEqual(ir.basinctan_irtifa_m(P), z, delta=1e-6)

    def test_gidis_donus_klasik_ISA(self):
        P = ir.P_ISA_klasik_kPa(1000.0)
        self.assertAlmostEqual(ir.basinctan_irtifa_m(P, "klasik"), 1000.0, delta=1e-6)

    def test_gecersiz_basinc(self):
        for P in (0.0, -1.0, 200.0):
            with self.assertRaises(ValueError):
                ir.basinctan_irtifa_m(P)

    def test_bilinmeyen_model(self):
        with self.assertRaises(ValueError):
            ir.basinctan_irtifa_m(101.325, "bilinmeyen")


# -------------------------------------------------------------------- datum
class TestDatum(unittest.TestCase):
    def test_isaret_NOAA_esitliginden(self):
        # h = H + N  =>  H08 - H96 = N96 - N08 [8]. Sentetik girdi.
        self.assertAlmostEqual(ir.datum_duzeltmesi_m(-20.0, -30.0), 10.0, delta=1e-12)

    def test_esit_geoidde_duzeltme_sifir(self):
        self.assertAlmostEqual(ir.datum_duzeltmesi_m(-25.0, -25.0), 0.0, delta=1e-12)

    def test_geoid_sayisi_eksikse_hata(self):
        with self.assertRaises(ValueError):
            ir.datum_duzeltmesi_m(None, -30.0)
        with self.assertRaises(ValueError):
            ir.datum_duzeltmesi_m(-20.0, None)


# --------------------------------------------------------------- satır sözleşmesi
class TestSatirSozlesmesi(unittest.TestCase):
    def _girdi(self, **ek):
        d = dict(
            z_m=1000.0,
            dem_kaynagi="sentetik-test-DEM",
            dem_dogruluk_m=5.0,
            referans_datum="EGM96",
            kapsama_katsayisi=1.0,
            egm96_geoid_m=-20.0,
            egm2008_geoid_m=-30.0,
            egm96_dogruluk_m=0.5,
            egm2008_dogruluk_m=0.1,
        )
        d.update(ek)
        return d

    def test_dort_zorunlu_alan_var(self):
        satir = ir.irtifa_satiri(**self._girdi())
        for alan in ("z_m", "P_kPa", "dem_kaynagi", "belirsizlik_bandi"):
            self.assertIn(alan, satir)
        self.assertEqual(satir["z_m"], 1000.0)
        self.assertEqual(satir["dem_kaynagi"], "sentetik-test-DEM")

    def test_dem_kaynagi_bos_olamaz(self):
        for k in ("", "   ", None):
            with self.subTest(k=k), self.assertRaises(ValueError):
                ir.irtifa_satiri(**self._girdi(dem_kaynagi=k))

    def test_dem_dogruluk_zorunlu(self):
        g = self._girdi()
        del g["dem_dogruluk_m"]
        with self.assertRaises(TypeError):
            ir.irtifa_satiri(**g)

    def test_kapsama_katsayisi_zorunlu_ve_pozitif(self):
        g = self._girdi()
        del g["kapsama_katsayisi"]
        with self.assertRaises(TypeError):
            ir.irtifa_satiri(**g)
        with self.assertRaises(ValueError):
            ir.irtifa_satiri(**self._girdi(kapsama_katsayisi=0.0))

    def test_referans_datum_dogrulanir(self):
        with self.assertRaises(ValueError):
            ir.irtifa_satiri(**self._girdi(referans_datum="bilinmeyen"))

    def test_tek_geoid_degeri_reddedilir(self):
        with self.assertRaises(ValueError):
            ir.irtifa_satiri(**self._girdi(egm2008_geoid_m=None))

    def test_olumsuz_dogruluk_reddedilir(self):
        with self.assertRaises(ValueError):
            ir.irtifa_satiri(**self._girdi(dem_dogruluk_m=-1.0))


# ------------------------------------------------------------- belirsizlik
class TestBelirsizlik(unittest.TestCase):
    def _girdi(self, **ek):
        d = dict(
            z_m=1000.0, dem_kaynagi="sentetik-test-DEM", dem_dogruluk_m=5.0,
            referans_datum="EGM96", kapsama_katsayisi=2.0,
            egm96_geoid_m=-20.0, egm2008_geoid_m=-30.0,
            egm96_dogruluk_m=0.5, egm2008_dogruluk_m=0.1,
        )
        d.update(ek)
        return d

    def test_noktasal_band_RSS_ile_hesaplanir(self):
        b = ir.irtifa_satiri(**self._girdi())["belirsizlik_bandi"]
        beklenen_z = 2.0 * math.sqrt(5.0**2 + 0.5**2 + 0.1**2)
        self.assertEqual(b["durum"], "noktasal")
        self.assertAlmostEqual(b["z_bandi_m"], beklenen_z, delta=1e-9)
        self.assertIsNotNone(b["P_bandi_kPa"])
        self.assertGreater(b["P_bandi_kPa"], 0.0)

    def test_P_bandi_turevle_tutali(self):
        satir = ir.irtifa_satiri(**self._girdi())
        b = satir["belirsizlik_bandi"]
        z = satir["z_duzeltilmis_m"]
        h = 1e-3
        turev = (ir.P_ISA_modul1_kPa(z + h) - ir.P_ISA_modul1_kPa(z - h)) / (2 * h)
        self.assertAlmostEqual(b["P_bandi_kPa"], abs(turev) * b["z_bandi_m"], delta=1e-8)

    def test_geoid_veri_yoksa_genis_band(self):
        satir = ir.irtifa_satiri(**self._girdi(egm96_geoid_m=None, egm2008_geoid_m=None))
        b = satir["belirsizlik_bandi"]
        self.assertEqual(b["durum"], "genis_model_dogrulugu")
        self.assertIsNone(satir["datum"]["datum_duzeltmesi_m"])
        # En kötü durum toplamı RSS'den büyük olmalı -> gerçekten "geniş"
        self.assertGreater(b["z_bandi_m"], 2.0 * math.sqrt(5.0**2 + 0.5**2 + 0.1**2))
        self.assertAlmostEqual(b["z_bandi_m"], 2.0 * (5.0 + 0.5 + 0.1), delta=1e-9)

    def test_hicbir_geoid_verisi_yoksa_band_null(self):
        g = self._girdi(egm96_geoid_m=None, egm2008_geoid_m=None,
                        egm96_dogruluk_m=None, egm2008_dogruluk_m=None)
        satir = ir.irtifa_satiri(**g)
        b = satir["belirsizlik_bandi"]
        self.assertEqual(b["durum"], "veri_yok")
        self.assertIsNone(b["z_bandi_m"])
        self.assertIsNone(b["P_bandi_kPa"])
        self.assertIn("veri yok", b["not"])

    def test_buyuk_dem_hatasi_buyuk_band(self):
        kucuk = ir.irtifa_satiri(**self._girdi(dem_dogruluk_m=1.0))["belirsizlik_bandi"]
        buyuk = ir.irtifa_satiri(**self._girdi(dem_dogruluk_m=10.0))["belirsizlik_bandi"]
        self.assertGreater(buyuk["z_bandi_m"], kucuk["z_bandi_m"])
        self.assertGreater(buyuk["P_bandi_kPa"], kucuk["P_bandi_kPa"])


# ------------------------------------------------------ Modül 1 entegrasyonu
class TestEntegrasyon(unittest.TestCase):
    def _girdi(self, **ek):
        d = dict(
            z_m=1000.0, dem_kaynagi="sentetik-test-DEM", dem_dogruluk_m=5.0,
            referans_datum="elipsoidal", kapsama_katsayisi=1.0,
            egm96_geoid_m=None, egm2008_geoid_m=None,
            egm96_dogruluk_m=None, egm2008_dogruluk_m=None,
            T_db_C=35.0, T_wb_C=19.0,
        )
        d.update(ek)
        return d

    def test_P_uretilip_modul1e_geciiyor(self):
        satir = ir.irtifa_satiri(**self._girdi())
        durum = satir["psikrometrik_durum"]
        self.assertIsNotNone(durum)
        self.assertAlmostEqual(durum["P_kPa"], satir["P_kPa"], delta=0.0)
        dogrudan = psi.psikrometrik_durum(35.0, 19.0, satir["P_kPa"])
        for anahtar in ("W_kg_kg", "RH", "h_kJ_kg", "T_ciy_C"):
            with self.subTest(anahtar=anahtar):
                self.assertAlmostEqual(durum[anahtar], dogrudan[anahtar], delta=1e-12)

    def test_P_basincsiz_cagri_reddedilir(self):
        with self.assertRaises(TypeError):
            psi.nem_orani_yas_kuru(35.0, 19.0)

    def test_21_kas_duzeltilmemis_irtifa_W_h_eksik_verir(self):
        """21 Kas bulgusu: 1000 m'de P0 kullanımı W ve h'yi eksik hesaplar."""
        yanlis = psi.psikrometrik_durum(35.0, 19.0, 101.325)
        dogru = ir.irtifa_satiri(**self._girdi())["psikrometrik_durum"]
        dW = (dogru["W_kg_kg"] - yanlis["W_kg_kg"]) * 1000.0
        dh = dogru["h_kJ_kg"] - yanlis["h_kJ_kg"]
        self.assertAlmostEqual(dW, 1.7792906404571736, delta=1e-9)
        self.assertAlmostEqual(dh, 4.56583771247718, delta=1e-6)

    def test_sicaklik_eksikse_psikrometri_null(self):
        g = self._girdi()
        del g["T_db_C"]
        del g["T_wb_C"]
        self.assertIsNone(ir.irtifa_satiri(**g)["psikrometrik_durum"])

    def test_sicaklik_tek_basina_verilirse_hata(self):
        with self.assertRaises(ValueError):
            ir.irtifa_satiri(**self._girdi(T_wb_C=None))


@unittest.skipUnless(_psychrolib() is not None, "psychrolib kurulu değil")
class TestPsychrolibOracle(unittest.TestCase):
    """ASHRAE 2017 Ch.1 eş.3 (yuvarlatılmış) ile canlı karşılaştırma."""

    def test_ASHRAE_es3_canli_oracle(self):
        p = _psychrolib()
        for z in (0.0, 250.0, 1000.0, 2500.0, 5000.0, 8000.0):
            with self.subTest(z=z):
                self.assertAlmostEqual(ir.P_ASHRAE_es3_kPa(z) * 1000.0, p.GetStandardAtmPressure(z), delta=1e-8)

    def test_uc_formul_araligi_bilinerek_kaydedilir(self):
        z = 1000.0
        p = _psychrolib()
        degerler = [
            ir.P_ISA_modul1_kPa(z) * 1000.0,
            ir.P_ISA_klasik_kPa(z) * 1000.0,
            p.GetStandardAtmPressure(z),
        ]
        self.assertGreater(max(degerler) - min(degerler), 0.1)
        self.assertLess(max(degerler) - min(degerler), 1.0)


if __name__ == "__main__":
    unittest.main()
