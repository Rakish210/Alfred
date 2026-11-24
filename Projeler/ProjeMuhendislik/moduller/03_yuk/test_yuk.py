"""Modül 3 testleri — önce yazıldı, uygulama yokken RED kanıtı alındı.

Dış kaynaklar: ASHRAE Ch.1 Tablo 5 (yoğunluk), Ch.18 (U·A·ΔT, infiltrasyon
duyarlı/gizli ayrımı, ACH), Ch.17 (SHGC·A·I). Ayrıntı: KAYNAKLAR.md.
Testteki kişi/aydınlatma/ekipman sayıları SÖZLEŞMEYE GİRDİ VERİSİDİR;
ASHRAE tablo değeri olarak sunulmaz (kaynaksız katsayı üretilmez).
"""

import importlib.util
import unittest

import yuk as yk

psi = yk.psi
km = yk.km  # Modül 2'nin SHR fonksiyonu, yeniden yazılmadan kullanılır


def _oracle():
    if importlib.util.find_spec("psychrolib") is None:
        return None
    import psychrolib

    psychrolib.SetUnitSystem(psychrolib.SI)
    return psychrolib


KONF = {
    "P_kPa": 101.325,
    "T_dis_C": 35.0,
    "RH_dis": 0.4,
    "T_icin_C": 24.0,
    "RH_icin": 0.5,
    "V_oda_m3": 60.0,
    "ACH": 0.5,
    "yuzeyler": [
        {"U_W_m2K": 2.5, "A_m2": 12.0},
        {"U_W_m2K": 0.3, "A_m2": 18.0},
    ],
    "pencereler": [{"A_m2": 4.0, "SHGC": 0.4, "I_W_m2": 600.0}],
    # Aşağıdaki değerler TEST GİRDİSİDİR, ASHRAE tablosundan alınmış katsayı değildir.
    "kisi_sayisi": 2,
    "kisi_basina_duyulur_W": 75.0,
    "kisi_basina_gizli_W": 55.0,
    "aydinlatma_W": 100.0,
    "ekipman_duyulur_W": 200.0,
    "ekipman_gizli_W": 20.0,
}


class TestYogunluk(unittest.TestCase):
    def test_kuru_hava_yogunlugu_ASHRAE_tablo(self):
        # ASHRAE 2021 Ch.1 Tablo 5, 21 °C satırı: kuru hava yoğunluğu 1.200 kg/m³.
        self.assertAlmostEqual(
            yk.kuru_hava_yogunlugu_kg_m3(101.325, 21.0, 0.0), 1.200, delta=0.001
        )

    def test_yogunluk_nem_ve_basinc_ile_degisir(self):
        kuru = yk.kuru_hava_yogunlugu_kg_m3(101.325, 21.0, 0.0)
        nemli = yk.kuru_hava_yogunlugu_kg_m3(101.325, 21.0, 0.010)
        yuksek = yk.kuru_hava_yogunlugu_kg_m3(89.875, 21.0, 0.0)
        self.assertLess(nemli, kuru)
        self.assertLess(yuksek, kuru)

    def test_yogunlukta_P_kPa_zorunlu(self):
        with self.assertRaises(TypeError):
            yk.kuru_hava_yogunlugu_kg_m3(21.0, 0.0)


class TestIletim(unittest.TestCase):
    def test_U_A_deltaT(self):
        self.assertAlmostEqual(yk.iletim_yuku_W(2.5, 12.0, 35.0, 24.0), 330.0, delta=1e-12)

    def test_ters_sicaklik_farki_negatif(self):
        self.assertAlmostEqual(yk.iletim_yuku_W(2.5, 12.0, 20.0, 24.0), -120.0, delta=1e-12)

    def test_negatif_U_reddedilir(self):
        with self.assertRaises(ValueError):
            yk.iletim_yuku_W(-1.0, 12.0, 35.0, 24.0)


class TestPencere(unittest.TestCase):
    def test_SGC_x_I(self):
        self.assertAlmostEqual(yk.pencere_gunes_yuku_W(4.0, 0.4, 600.0), 960.0, delta=1e-12)

    def test_SHGC_aralik_disi(self):
        with self.assertRaises(ValueError):
            yk.pencere_gunes_yuku_W(4.0, 1.4, 600.0)


class TestInfiltrasyon(unittest.TestCase):
    def test_duyarli_gizli_toplam_dengesi(self):
        inf = yk.infiltrasyon_yuku(0.5, 60.0, 35.0, 0.4, 24.0, 0.5, 101.325)
        self.assertAlmostEqual(inf["q_s_W"] + inf["q_l_W"], inf["q_t_W"], delta=1e-9)
        self.assertGreater(inf["q_s_W"], 0.0)
        self.assertGreater(inf["q_l_W"], 0.0)

    def test_hava_degisimi_hacim_akisi(self):
        inf = yk.infiltrasyon_yuku(0.5, 60.0, 35.0, 0.4, 24.0, 0.5, 101.325)
        self.assertAlmostEqual(inf["Vdot_m3_s"], 0.5 * 60.0 / 3600.0, delta=1e-15)
        self.assertAlmostEqual(
            inf["m_da_kg_s"],
            yk.kuru_hava_yogunlugu_kg_m3(101.325, 35.0, inf["W_dis_kg_kg"]) * inf["Vdot_m3_s"],
            delta=1e-12,
        )

    def test_basinc_akisa_iletildi(self):
        deniz = yk.infiltrasyon_yuku(0.5, 60.0, 35.0, 0.4, 24.0, 0.5, 101.325)
        yuksek = yk.infiltrasyon_yuku(
            0.5, 60.0, 35.0, 0.4, 24.0, 0.5, psi.standart_atmosfer_basinci_kPa(1000.0)
        )
        self.assertNotAlmostEqual(deniz["q_t_W"], yuksek["q_t_W"], delta=1e-6)

    def test_P_kPa_zorunli(self):
        with self.assertRaises(TypeError):
            yk.infiltrasyon_yuku(0.5, 60.0, 35.0, 0.4, 24.0, 0.5)


class TestIcKazanc(unittest.TestCase):
    def test_toplam_duyarli_ve_gizli(self):
        ic = yk.ic_kazanclar_W(2, 75.0, 55.0, 100.0, 200.0, 20.0)
        self.assertAlmostEqual(ic["q_s_W"], 2 * 75.0 + 100.0 + 200.0, delta=1e-12)
        self.assertAlmostEqual(ic["q_l_W"], 2 * 55.0 + 20.0, delta=1e-12)
        self.assertAlmostEqual(ic["q_t_W"], ic["q_s_W"] + ic["q_l_W"], delta=1e-12)


class TestToplamYuk(unittest.TestCase):
    def test_toplam_ve_SHR_modul2den(self):
        bilesenler = [{"q_s_W": 300.0, "q_l_W": 100.0}, {"q_s_W": 150.0, "q_l_W": 50.0}]
        t = yk.toplam_yuk(bilesenler)
        self.assertAlmostEqual(t["q_sensible_W"], 450.0, delta=1e-12)
        self.assertAlmostEqual(t["q_latent_W"], 150.0, delta=1e-12)
        self.assertAlmostEqual(t["q_total_W"], 600.0, delta=1e-12)
        self.assertAlmostEqual(t["SHR"], km.shr(450.0, 600.0), delta=1e-15)
        self.assertAlmostEqual(t["SHR"], 0.75, delta=1e-12)

    def test_SHR_W_ve_kW_birimlerinde_ayni(self):
        w = yk.toplam_yuk([{"q_s_W": 300.0, "q_l_W": 100.0}])
        kw = yk.toplam_yuk([{"q_s_W": 0.300, "q_l_W": 0.100}])
        self.assertAlmostEqual(w["SHR"], kw["SHR"], delta=1e-15)


class TestOda(unittest.TestCase):
    def test_oda_yuku_bilesen_toplami(self):
        sonuc = yk.oda_yuku(KONF)
        iletim = sum(
            yk.iletim_yuku_W(y["U_W_m2K"], y["A_m2"], KONF["T_dis_C"], KONF["T_icin_C"])
            for y in KONF["yuzeyler"]
        )
        gunes = sum(yk.pencere_gunes_yuku_W(p["A_m2"], p["SHGC"], p["I_W_m2"]) for p in KONF["pencereler"])
        inf = yk.infiltrasyon_yuku(
            KONF["ACH"], KONF["V_oda_m3"], KONF["T_dis_C"], KONF["RH_dis"],
            KONF["T_icin_C"], KONF["RH_icin"], KONF["P_kPa"],
        )
        ic = yk.ic_kazanclar_W(
            KONF["kisi_sayisi"], KONF["kisi_basina_duyulur_W"], KONF["kisi_basina_gizli_W"],
            KONF["aydinlatma_W"], KONF["ekipman_duyulur_W"], KONF["ekipman_gizli_W"],
        )
        self.assertAlmostEqual(sonuc["iletim_W"], iletim, delta=1e-9)
        self.assertAlmostEqual(sonuc["gunes_W"], gunes, delta=1e-12)
        self.assertAlmostEqual(sonuc["infiltrasyon_W"], inf["q_t_W"], delta=1e-9)
        self.assertAlmostEqual(sonuc["ic_kazanc_W"], ic["q_t_W"], delta=1e-12)
        self.assertAlmostEqual(
            sonuc["q_sensible_W"],
            iletim + gunes + inf["q_s_W"] + ic["q_s_W"], delta=1e-9,
        )
        self.assertAlmostEqual(
            sonuc["q_latent_W"], inf["q_l_W"] + ic["q_l_W"], delta=1e-9
        )
        self.assertAlmostEqual(
            sonuc["SHR"], km.shr(sonuc["q_sensible_W"], sonuc["q_total_W"]), delta=1e-15
        )


@unittest.skipUnless(_oracle() is not None, "psychrolib kurulu değil")
class TestOracle(unittest.TestCase):
    def test_infiltrasyon_entalpisi_psychrolib_ile(self):
        p = _oracle()
        P_Pa = 101.325 * 1000.0
        W_d = p.GetHumRatioFromRelHum(35.0, 0.4, P_Pa)
        W_i = p.GetHumRatioFromRelHum(24.0, 0.5, P_Pa)
        h_d = p.GetMoistAirEnthalpy(35.0, W_d) / 1000.0
        h_i = p.GetMoistAirEnthalpy(24.0, W_i) / 1000.0
        rho_da = (P_Pa - p.GetVapPresFromHumRatio(W_d, P_Pa)) / (
            yk.R_D_J_KG_K * (35.0 + psi.SIFIR_SANTIGRAT_K)
        )
        m_da = rho_da * (0.5 * 60.0 / 3600.0)
        beklenen_qt_W = m_da * (h_d - h_i) * 1000.0
        inf = yk.infiltrasyon_yuku(0.5, 60.0, 35.0, 0.4, 24.0, 0.5, 101.325)
        self.assertAlmostEqual(inf["q_t_W"], beklenen_qt_W, delta=1e-6)
        self.assertAlmostEqual(inf["W_dis_kg_kg"], W_d, delta=1e-12)
        self.assertAlmostEqual(inf["W_icin_kg_kg"], W_i, delta=1e-12)


if __name__ == "__main__":
    unittest.main()
