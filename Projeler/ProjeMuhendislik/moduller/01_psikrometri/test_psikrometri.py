"""Modül 1 testleri — önce yazıldı, uygulama yokken FAILED/ERROR alındı.

Referans değerlerin kaynağı (her sayı gerçek komutla üretildi, uydurulmadı):
  PsychroLib 2.5.0 (https://github.com/psychrometrics/psychrolib, v2.5.0),
  ASHRAE Handbook Fundamentals 2017 Ch.1 katsayılarını uygular.
  Üretim komutu:  PYTHONPATH=/opt/data/cache/scratch/psy_lib python3 -c \
    "import psychrolib as p; p.SetUnitSystem(p.SI); ..."
  Ayrıntı ve tam formüller: KAYNAKLAR.md

Toleranslar, referansların yazıldığı ondalık basamağa göre seçildi (9 basamak -> 1e-8).
"""

import importlib.util
import math
import unittest

import psikrometri as psi


def _psychrolib():
    """Doğrulama oracle'ı: kuruluysa döndür, yoksa None."""
    if importlib.util.find_spec("psychrolib") is None:
        return None
    import psychrolib
    psychrolib.SetUnitSystem(psychrolib.SI)
    return psychrolib


# Referanslar: PsychroLib 2.5.0, SI. Basınçlar Pa; W kg/kg; h kJ/kg; T °C.
REF_PWS_20C = 2338.8037000739814
REF_PWS_0C = 611.1535708907679
REF_PWS_MINUS10C = 259.9028649521791
REF_P1000_PA = 89874.75171767913

REF = {
    "sea_30_20": {
        "P_kPa": 101.325,
        "W": 0.010516728,
        "RH": 0.396807555,
        "h": 57.069170865,
        "Tdp": 14.811527886,
    },
    "alt_30_20": {
        "P_kPa": REF_P1000_PA / 1000.0,
        "W": 0.012424476,
        "RH": 0.414562887,
        "h": 61.946899902,
        "Tdp": 15.492016800,
    },
    "sea_25_15": {
        "P_kPa": 101.325,
        "W": 0.006518989,
        "RH": 0.331638183,
        "h": 41.757123264,
        "Tdp": 7.698709420,
    },
    "sea_5_2": {
        "P_kPa": 101.325,
        "W": 0.003147634,
        "RH": 0.584786870,
        "h": 12.931504651,
        "Tdp": -2.174440325,
    },
    "ice_-5_-8": {
        "P_kPa": 101.325,
        "W": 0.000841184,
        "RH": 0.340641612,
        "h": -2.934020837,
        "Tdp": -17.030227961,
    },
    "sat_20_20": {
        "P_kPa": 101.325,
        "W": 0.014695052,
        "RH": 1.0,
        "h": 57.418980097,
        "Tdp": 20.0,
    },
    "sea_35_19": {"P_kPa": 101.325, "W": 0.007151217734871914, "h": 53.56073982945482},
    "alt_35_19": {
        "P_kPa": REF_P1000_PA / 1000.0,
        "W": 0.008930508375329087,
        "h": 58.12657754193197,
    },
}


class TestDoygunBuharBasinci(unittest.TestCase):
    def test_20_derece_sivi_dali_referans(self):
        self.assertAlmostEqual(psi.doygun_buhar_basinci_Pa(20.0), REF_PWS_20C, delta=1e-6)

    def test_0_derece_buz_dali_referans(self):
        # 0 °C < 0.01 °C (üçlü nokta)olduğu için buz katsayıları kullanılır.
        self.assertAlmostEqual(psi.doygun_buhar_basinci_Pa(0.0), REF_PWS_0C, delta=1e-6)

    def test_minus10_derece_referans(self):
        self.assertAlmostEqual(psi.doygun_buhar_basinci_Pa(-10.0), REF_PWS_MINUS10C, delta=1e-6)


class TestNemOrani(unittest.TestCase):
    def test_yas_kuru_deniz_seviyesi_referans(self):
        r = REF["sea_30_20"]
        self.assertAlmostEqual(
            psi.nem_orani_yas_kuru(30.0, 20.0, r["P_kPa"]), r["W"], delta=1e-8
        )

    def test_yas_kuru_1000m_referans(self):
        r = REF["alt_30_20"]
        self.assertAlmostEqual(
            psi.nem_orani_yas_kuru(30.0, 20.0, r["P_kPa"]), r["W"], delta=1e-8
        )

    def test_yas_kuru_buz_dali_referans(self):
        r = REF["ice_-5_-8"]
        self.assertAlmostEqual(
            psi.nem_orani_yas_kuru(-5.0, -8.0, r["P_kPa"]), r["W"], delta=1e-8
        )

    def test_bagil_nemden_referans(self):
        w = psi.nem_orani_bagil_nem(35.0, 0.4, 101.325)
        self.assertAlmostEqual(w, 0.01413165383445261, delta=1e-8)


class TestTurevMiktarlar(unittest.TestCase):
    def test_bagil_nem_referans(self):
        r = REF["sea_30_20"]
        w = psi.nem_orani_yas_kuru(30.0, 20.0, r["P_kPa"])
        self.assertAlmostEqual(psi.bagil_nem(30.0, w, r["P_kPa"]), r["RH"], delta=1e-8)

    def test_entalpi_referans(self):
        r = REF["sea_30_20"]
        w = psi.nem_orani_yas_kuru(30.0, 20.0, r["P_kPa"])
        self.assertAlmostEqual(psi.entalpi_kJ_kg(30.0, w), r["h"], delta=1e-8)

    def test_ciy_noktasi_referans(self):
        r = REF["sea_30_20"]
        w = psi.nem_orani_yas_kuru(30.0, 20.0, r["P_kPa"])
        self.assertAlmostEqual(psi.ciy_noktasi(30.0, w, r["P_kPa"]), r["Tdp"], delta=1e-6)

    def test_doygunlukta_rh_bir_ve_ciy_noktasi_kuru_termini(self):
        r = REF["sat_20_20"]
        w = psi.nem_orani_yas_kuru(20.0, 20.0, r["P_kPa"])
        self.assertAlmostEqual(psi.bagil_nem(20.0, w, r["P_kPa"]), 1.0, delta=1e-8)
        self.assertAlmostEqual(psi.ciy_noktasi(20.0, w, r["P_kPa"]), 20.0, delta=1e-6)

    def test_buz_dali_entalpi_ve_ciy_noktasi(self):
        r = REF["ice_-5_-8"]
        w = psi.nem_orani_yas_kuru(-5.0, -8.0, r["P_kPa"])
        self.assertAlmostEqual(psi.entalpi_kJ_kg(-5.0, w), r["h"], delta=1e-8)
        self.assertAlmostEqual(psi.ciy_noktasi(-5.0, w, r["P_kPa"]), r["Tdp"], delta=1e-4)


class TestIrtifa(unittest.TestCase):
    def test_standart_atmosfer_deniz_seviyesi(self):
        self.assertAlmostEqual(psi.standart_atmosfer_basinci_kPa(0.0), 101.325, delta=1e-9)

    def test_standart_atmosfer_1000m(self):
        self.assertAlmostEqual(
            psi.standart_atmosfer_basinci_kPa(1000.0) * 1000.0, REF_P1000_PA, delta=1e-6
        )

    def test_deniz_seviyesi_basinci_1000m_de_W_ve_h_eksik_hesaplar(self):
        """21 Kas bulgusu: 1000 m'de deniz seviyesi P kullanımı W ve h'yi eksik verir."""
        d = psi.psikrometrik_durum(35.0, 19.0, psi.standart_atmosfer_basinci_kPa(1000.0))
        sea = psi.psikrometrik_durum(35.0, 19.0, 101.325)
        dW_g_kg = (d["W_kg_kg"] - sea["W_kg_kg"]) * 1000.0
        dh_kJ_kg = d["h_kJ_kg"] - sea["h_kJ_kg"]
        self.assertGreater(dW_g_kg, 1.5)
        self.assertGreater(dh_kJ_kg, 4.0)
        self.assertAlmostEqual(sea["W_kg_kg"], REF["sea_35_19"]["W"], delta=1e-8)
        self.assertAlmostEqual(d["W_kg_kg"], REF["alt_35_19"]["W"], delta=1e-8)
        self.assertAlmostEqual(sea["h_kJ_kg"], REF["sea_35_19"]["h"], delta=1e-8)
        self.assertAlmostEqual(d["h_kJ_kg"], REF["alt_35_19"]["h"], delta=1e-8)

    def test_P_kPa_zorunli_ve_gecersiz_basinc_reddedilir(self):
        with self.assertRaises(TypeError):
            psi.nem_orani_yas_kuru(30.0, 20.0)  # basınç yok -> varsayılan olmamalı
        with self.assertRaises(ValueError):
            psi.nem_orani_bagil_nem(30.0, 0.5, -1.0)


class TestGirdiDogrulama(unittest.TestCase):
    def test_yas_termometre_kuru_termini_asmamaz(self):
        with self.assertRaises(ValueError):
            psi.nem_orani_yas_kuru(20.0, 21.0, 101.325)

    def test_bagil_nem_aralik_disi(self):
        with self.assertRaises(ValueError):
            psi.nem_orani_bagil_nem(20.0, 1.5, 101.325)

    def test_sicaklik_aralik_disi(self):
        with self.assertRaises(ValueError):
            psi.doygun_buhar_basinci_Pa(300.0)

    def test_psikrometrik_durum_butun_alanlari_dondurur(self):
        d = psi.psikrometrik_durum(30.0, 20.0, 101.325)
        self.assertEqual(
            set(d), {"T_db_C", "T_wb_C", "P_kPa", "W_kg_kg", "RH", "h_kJ_kg", "T_ciy_C"}
        )


@unittest.skipUnless(_psychrolib() is not None, "psychrolib kurulu değil")
class TestPsychrolibCarpismaKontrolu(unittest.TestCase):
    """Kuruluysa her senaryoyu canlı oracle ile karşılaştır; hardcode referans değil."""

    CASES = [
        (30.0, 20.0, 101.325),
        (30.0, 20.0, REF_P1000_PA / 1000.0),
        (25.0, 15.0, 101.325),
        (5.0, 2.0, 101.325),
        (-5.0, -8.0, 101.325),
        (20.0, 20.0, 101.325),
    ]

    def test_tum_ciktilar_psychrolib_ile_uysuyor(self):
        p = _psychrolib()
        for tdb, twb, pkpa in self.CASES:
            P = pkpa * 1000.0
            w_ref = p.GetHumRatioFromTWetBulb(tdb, twb, P)
            rh_ref = p.GetRelHumFromHumRatio(tdb, w_ref, P)
            h_ref = p.GetMoistAirEnthalpy(tdb, w_ref) / 1000.0
            dp_ref = p.GetTDewPointFromVapPres(tdb, p.GetVapPresFromHumRatio(w_ref, P))
            got = psi.psikrometrik_durum(tdb, twb, pkpa)
            with self.subTest(tdb=tdb, twb=twb, P_kPa=pkpa):
                self.assertAlmostEqual(got["W_kg_kg"], w_ref, delta=1e-9)
                self.assertAlmostEqual(got["RH"], rh_ref, delta=1e-8)
                self.assertAlmostEqual(got["h_kJ_kg"], h_ref, delta=1e-8)
                self.assertAlmostEqual(got["T_ciy_C"], dp_ref, delta=1e-4)

    def test_doygun_buhar_basinci_psychrolib_ile_uysuyor(self):
        p = _psychrolib()
        for t in (-20.0, -10.0, 0.0, 0.01, 10.0, 20.0, 50.0):
            with self.subTest(T=t):
                self.assertAlmostEqual(
                    psi.doygun_buhar_basinci_Pa(t), p.GetSatVapPres(t), delta=1e-8
                )


if __name__ == "__main__":
    unittest.main()
