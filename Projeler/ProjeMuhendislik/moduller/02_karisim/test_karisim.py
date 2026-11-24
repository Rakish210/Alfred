"""Modül 2 testleri — önce yazıldı, uygulama yokken RED kanıtı alındı.

Referans formüller ve dış doğrulama:
  * ASHRAE Handbook Fundamentals 2021 Ch.1 — Adiabatic Mixing of Two Moist
    Airstreams (eş. 44): karışım noktası (W, h) düzleminde iki noktayı birleştiren
    doğru üzerindedir ve kuru hava kütleleri oranında böler.
  * ASHRAE Ch.18 / Engineering Toolbox — SHR = qs/qt = cp*(to-ti)/(ho-hi).
  Ayrıntı ve bağlantılar: KAYNAKLAR.md.
"""

import importlib.util
import unittest

import karisim as km

psi = km.psi  # Modül 1 API'si değiştirilmeden kullanılır


def _oracle():
    """PsychroLib 2.5.0 varsa döndür; yoksa None (test skip olur)."""
    if importlib.util.find_spec("psychrolib") is None:
        return None
    import psychrolib

    psychrolib.SetUnitSystem(psychrolib.SI)
    return psychrolib


AK1 = {"T_db_C": 30.0, "W_kg_kg": 0.010516728, "m_da_kg_s": 0.6}
AK2 = {"T_db_C": 15.0, "W_kg_kg": 0.006000000, "m_da_kg_s": 0.4}
P_SEA = 101.325


class TestKaristir(unittest.TestCase):
    def test_karisim_entalpi_ve_kutle_dengesi(self):
        c = km.karisim(AK1, AK2, P_SEA)
        h1 = psi.entalpi_kJ_kg(AK1["T_db_C"], AK1["W_kg_kg"])
        h2 = psi.entalpi_kJ_kg(AK2["T_db_C"], AK2["W_kg_kg"])
        self.assertAlmostEqual(c["h_kJ_kg"], 0.6 * h1 + 0.4 * h2, delta=1e-12)
        self.assertAlmostEqual(c["W_kg_kg"], 0.6 * AK1["W_kg_kg"] + 0.4 * AK2["W_kg_kg"], delta=1e-12)

    def test_entalpi_dengesi_kW_cinsinden(self):
        c = km.karisim(AK1, AK2, P_SEA)
        h1 = psi.entalpi_kJ_kg(AK1["T_db_C"], AK1["W_kg_kg"])
        h2 = psi.entalpi_kJ_kg(AK2["T_db_C"], AK2["W_kg_kg"])
        # kJ/kg * kg/s = kW; ağırlıklı ortalama ile toplam güç aynı olmalı
        self.assertAlmostEqual(
            c["m_da_kg_s"] * c["h_kJ_kg"], 0.6 * h1 + 0.4 * h2, delta=1e-12
        )

    def test_karisim_sicakligi_entalpiden_turetilir(self):
        c = km.karisim(AK1, AK2, P_SEA)
        # ASHRAE eş. 30'un h ve W'ye göre analitik ters çözümü
        beklenen_T = (c["h_kJ_kg"] - psi.H_FG_0C * c["W_kg_kg"]) / (
            psi.CP_KURU_HAVA + psi.CP_SU_BUHARI * c["W_kg_kg"]
        )
        self.assertAlmostEqual(c["T_db_C"], beklenen_T, delta=1e-9)
        self.assertGreater(c["T_db_C"], AK2["T_db_C"])
        self.assertLess(c["T_db_C"], AK1["T_db_C"])

    def test_ashrae_dogrusalligi_e44(self):
        c = km.karisim(AK1, AK2, P_SEA)
        h1 = psi.entalpi_kJ_kg(AK1["T_db_C"], AK1["W_kg_kg"])
        h2 = psi.entalpi_kJ_kg(AK2["T_db_C"], AK2["W_kg_kg"])
        oran_W = (c["W_kg_kg"] - AK1["W_kg_kg"]) / (AK2["W_kg_kg"] - AK1["W_kg_kg"])
        oran_h = (c["h_kJ_kg"] - h1) / (h2 - h1)
        self.assertAlmostEqual(oran_W, AK2["m_da_kg_s"] / 1.0, delta=1e-9)
        self.assertAlmostEqual(oran_h, oran_W, delta=1e-9)

    def test_RH_ve_ciy_noktasi_karisim_basincinda(self):
        c = km.karisim(AK1, AK2, P_SEA)
        self.assertAlmostEqual(
            c["RH"], psi.bagil_nem(c["T_db_C"], c["W_kg_kg"], c["P_kPa"]), delta=1e-12
        )
        self.assertAlmostEqual(
            c["T_ciy_C"], psi.ciy_noktasi(c["T_db_C"], c["W_kg_kg"], c["P_kPa"]), delta=1e-9
        )

    def test_basinc_degisince_RH_ve_ciy_degisir(self):
        c_sea = km.karisim(AK1, AK2, P_SEA)
        c_alt = km.karisim(AK1, AK2, psi.standart_atmosfer_basinci_kPa(1000.0))
        self.assertNotAlmostEqual(c_sea["RH"], c_alt["RH"], delta=1e-6)
        self.assertNotAlmostEqual(c_sea["T_ciy_C"], c_alt["T_ciy_C"], delta=1e-6)

    def test_P_kPa_zorunlu_ve_gecersiz_basinc(self):
        with self.assertRaises(TypeError):
            km.karisim(AK1, AK2)  # basınç yok -> varsayılan olmamalı
        with self.assertRaises(ValueError):
            km.karisim(AK1, AK2, -1.0)

    def test_negatif_kutle_akisi_reddedilir(self):
        with self.assertRaises(ValueError):
            km.karisim({"T_db_C": 20.0, "W_kg_kg": 0.007, "m_da_kg_s": -1.0}, AK2, P_SEA)

    def test_asiri_doygunluk_karisimi_reddedilir(self):
        sicak = {
            "T_db_C": 30.0,
            "W_kg_kg": psi.nem_orani_bagil_nem(30.0, 1.0, P_SEA),
            "m_da_kg_s": 0.5,
        }
        soguk = {
            "T_db_C": 5.0,
            "W_kg_kg": psi.nem_orani_bagil_nem(5.0, 1.0, P_SEA),
            "m_da_kg_s": 0.5,
        }
        with self.assertRaises(ValueError):
            km.karisim(sicak, soguk, P_SEA)


@unittest.skipUnless(_oracle() is not None, "psychrolib kurulu değil")
class TestKaristirOracle(unittest.TestCase):
    def test_karisim_psychrolib_entalpisi_ile_uyuyor(self):
        p = _oracle()
        P_Pa = P_SEA * 1000.0
        h1 = p.GetMoistAirEnthalpy(AK1["T_db_C"], AK1["W_kg_kg"]) / 1000.0
        h2 = p.GetMoistAirEnthalpy(AK2["T_db_C"], AK2["W_kg_kg"]) / 1000.0
        beklenen_W = (0.6 * AK1["W_kg_kg"] + 0.4 * AK2["W_kg_kg"])
        beklenen_h = (0.6 * h1 + 0.4 * h2)
        c = km.karisim(AK1, AK2, P_SEA)
        self.assertAlmostEqual(c["W_kg_kg"], beklenen_W, delta=1e-12)
        self.assertAlmostEqual(c["h_kJ_kg"], beklenen_h, delta=1e-9)
        self.assertAlmostEqual(
            c["RH"], p.GetRelHumFromHumRatio(c["T_db_C"], c["W_kg_kg"], P_Pa), delta=1e-9
        )


class TestProsesler(unittest.TestCase):
    GIRIS = {"T_db_C": 20.0, "W_kg_kg": 0.007}

    def test_isitma_sabit_W_ve_entalpi_artisi(self):
        out = km.isitma(self.GIRIS, 30.0, P_SEA)
        self.assertAlmostEqual(out["W_kg_kg"], self.GIRIS["W_kg_kg"], delta=1e-15)
        self.assertAlmostEqual(
            out["q_kJ_kg"],
            psi.entalpi_kJ_kg(30.0, 0.007) - psi.entalpi_kJ_kg(20.0, 0.007),
            delta=1e-12,
        )
        self.assertGreater(out["q_kJ_kg"], 0.0)

    def test_sogutma_sabit_W_ve_entalpi_azalisi(self):
        out = km.sogutma(self.GIRIS, 15.0, P_SEA)
        self.assertAlmostEqual(out["W_kg_kg"], self.GIRIS["W_kg_kg"], delta=1e-15)
        self.assertLess(out["q_kJ_kg"], 0.0)
        self.assertAlmostEqual(
            out["q_kJ_kg"],
            psi.entalpi_kJ_kg(15.0, 0.007) - psi.entalpi_kJ_kg(20.0, 0.007),
            delta=1e-12,
        )

    def test_sogutma_ciy_noktasi_altinda_reddedilir(self):
        t_ciy = psi.ciy_noktasi(20.0, 0.014, P_SEA)
        with self.assertRaises(ValueError):
            km.sogutma({"T_db_C": 20.0, "W_kg_kg": 0.014}, t_ciy - 1.0, P_SEA)

    def test_nemlendirme_entalpi_dengesi(self):
        out = km.nemlendirme(self.GIRIS, 0.012, 24.0, P_SEA)
        self.assertAlmostEqual(out["W_kg_kg"], 0.012, delta=1e-15)
        self.assertAlmostEqual(
            out["q_kJ_kg"],
            psi.entalpi_kJ_kg(24.0, 0.012) - psi.entalpi_kJ_kg(20.0, 0.007),
            delta=1e-12,
        )
        self.assertGreater(out["q_kJ_kg"], 0.0)

    def test_nemlendirme_W_azalimi_reddedilir(self):
        with self.assertRaises(ValueError):
            km.nemlendirme(self.GIRIS, 0.005, 20.0, P_SEA)

    def test_proses_cikislari_RH_ciy_tutarli(self):
        for out in (
            km.isitma(self.GIRIS, 30.0, P_SEA),
            km.sogutma(self.GIRIS, 15.0, P_SEA),
            km.nemlendirme(self.GIRIS, 0.012, 24.0, P_SEA),
        ):
            with self.subTest(T=out["T_db_C"], W=out["W_kg_kg"]):
                self.assertAlmostEqual(
                    out["RH"],
                    psi.bagil_nem(out["T_db_C"], out["W_kg_kg"], P_SEA),
                    delta=1e-12,
                )
                self.assertAlmostEqual(
                    out["T_ciy_C"],
                    psi.ciy_noktasi(out["T_db_C"], out["W_kg_kg"], P_SEA),
                    delta=1e-9,
                )

    def test_proseslerde_P_kPa_zorunlu(self):
        with self.assertRaises(TypeError):
            km.isitma(self.GIRIS, 30.0)
        with self.assertRaises(TypeError):
            km.nemlendirme(self.GIRIS, 0.012, 24.0)


class TestSHR(unittest.TestCase):
    GIRIS = {"T_db_C": 30.0, "W_kg_kg": 0.010516728}
    CIKIS = {"T_db_C": 16.0, "W_kg_kg": 0.008000000}

    def test_saf_duyulur_proces_SHR_bir(self):
        cikis = {"T_db_C": 22.0, "W_kg_kg": self.GIRIS["W_kg_kg"]}
        self.assertAlmostEqual(km.shr_proses(self.GIRIS, cikis, P_SEA), 1.0, delta=1e-12)

    def test_sogutma_nem_alma_SHR_birden_kucuk(self):
        shr = km.shr_proses(self.GIRIS, self.CIKIS, P_SEA)
        self.assertGreater(shr, 0.0)
        self.assertLess(shr, 1.0)

    def test_SHR_kJ_kg_ve_kW_birimlerinde_ayni(self):
        cp = psi.CP_KURU_HAVA + psi.CP_SU_BUHARI * self.GIRIS["W_kg_kg"]
        qs_kJ_kg = cp * (self.CIKIS["T_db_C"] - self.GIRIS["T_db_C"])
        qt_kJ_kg = psi.entalpi_kJ_kg(
            self.CIKIS["T_db_C"], self.CIKIS["W_kg_kg"]
        ) - psi.entalpi_kJ_kg(self.GIRIS["T_db_C"], self.GIRIS["W_kg_kg"])
        m_da = 0.75  # kg/s
        shr_kJ_kg = km.shr(qs_kJ_kg, qt_kJ_kg)
        shr_kW = km.shr(qs_kJ_kg * m_da, qt_kJ_kg * m_da)  # kJ/kg * kg/s = kW
        self.assertAlmostEqual(shr_kW, shr_kJ_kg, delta=1e-15)
        self.assertAlmostEqual(km.shr_proses(self.GIRIS, self.CIKIS, P_SEA), shr_kJ_kg, delta=1e-12)

    def test_toplam_sifir_SHR_reddedilir(self):
        with self.assertRaises(ValueError):
            km.shr(10.0, 0.0)

    @unittest.skipUnless(_oracle() is not None, "psychrolib kurulu değil")
    def test_SHR_psychrolib_entalpisi_ile_uyuyor(self):
        p = _oracle()
        giris_h = p.GetMoistAirEnthalpy(self.GIRIS["T_db_C"], self.GIRIS["W_kg_kg"]) / 1000.0
        cikis_h = p.GetMoistAirEnthalpy(self.CIKIS["T_db_C"], self.CIKIS["W_kg_kg"]) / 1000.0
        cp = psi.CP_KURU_HAVA + psi.CP_SU_BUHARI * self.GIRIS["W_kg_kg"]
        beklenen = cp * (self.CIKIS["T_db_C"] - self.GIRIS["T_db_C"]) / (cikis_h - giris_h)
        self.assertAlmostEqual(km.shr_proses(self.GIRIS, self.CIKIS, P_SEA), beklenen, delta=1e-9)


if __name__ == "__main__":
    unittest.main()
