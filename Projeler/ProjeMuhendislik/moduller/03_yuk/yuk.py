"""Modül 3 — Tek oda yük hesabı (SI birimleri).

Bileşenler: duvar/çatı iletimi, pencere güneş kazanımı, infiltrasyon (ACH),
iç kazanç (insan/aydınlatma/ekipman). Toplam duyarlı/gizli yük ve SHR.

Katsayı kaynakları ve dış doğrulama: KAYNAKLAR.md.
  * R_d = 287.05 J/(kg.K) — dış kaynak; Modül 1 sabitlerinden tahmin edilmedi.
  * U, SHGC, I, kişi başı ısı kazançları ve ACH HiÇBİR yerde varsayılan değil;
    çağıran tarafından girdi olarak verilir (ASHRAE tablo değeri üretilmez).
  * SHR, Modül 2'nin ``karisim.shr`` fonksiyonuyla hesaplanır (tekrar yazılmaz).
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

_MODLER = Path(__file__).resolve().parents[1]

# Kuru hava özkütle gaz sabiti [J/(kg.K)]. kaynak: Engineering Toolbox
# "R_air = 287.05 J/kg K", calctool ve Nature sc41597-026-08802-y. KAYNAKLAR.md.
R_D_J_KG_K = 287.05

SANIYE_SAAT = 3600.0  # h -> s birim dönüşümü (tanım gereği katsayı)
W_BASINA_KW = 1000.0  # kW -> W birim dönüşümü (tanım gereği katsayı)


def _dosyadan_modul(ad: str, yol: Path):
    spec = importlib.util.spec_from_file_location(ad, yol)
    if spec is None or spec.loader is None:
        raise ImportError(f"Modül yüklenemedi: {yol}")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


psi = _dosyadan_modul("psikrometri", _MODLER / "01_psikrometri" / "psikrometri.py")
km = _dosyadan_modul("karisim", _MODLER / "02_karisim" / "karisim.py")


def _negatif_olmadi(yol: str, deger: float) -> None:
    if deger < 0:
        raise ValueError(f"{yol} negatif olamaz: {deger}")


def kuru_hava_yogunlugu_kg_m3(P_kPa: float, T_C: float, W_kg_kg: float) -> float:
    """Kuru hava kısmı yoğunluğu: ρ_da = (P − Pv)/(R_d · T) [kg/m³].

    Pv ve sıcaklık sınır denetimi Modül 1'den; `P_kPa` zorunludur.
    """
    Pv_Pa = psi.buhar_basinci_ilave_nem_orani(W_kg_kg, P_kPa)
    T_K = T_C + psi.SIFIR_SANTIGRAT_K
    if T_K <= 0:
        raise ValueError("Mutlak sıcaklık pozitif olmalı")
    return (P_kPa * 1000.0 - Pv_Pa) / (R_D_J_KG_K * T_K)


def iletim_yuku_W(U_W_m2K: float, A_m2: float, T_dis_C: float, T_icin_C: float) -> float:
    """Duvar/çatı iletim yükü [W]: q = U·A·(T_dis − T_icin). U ve A girdidir."""
    _negatif_olmadi("U", U_W_m2K)
    _negatif_olmadi("A", A_m2)
    return U_W_m2K * A_m2 * (T_dis_C - T_icin_C)


def pencere_gunes_yuku_W(A_m2: float, SHGC: float, I_W_m2: float) -> float:
    """Pencere güneş kazanımı [W]: q = A·SHGC·I (gölge etkisi I'a dahil)."""
    _negatif_olmadi("A", A_m2)
    if not 0.0 <= SHGC <= 1.0:
        raise ValueError(f"SHGC 0..1 aralığında olmalı: {SHGC}")
    _negatif_olmadi("I", I_W_m2)
    return A_m2 * SHGC * I_W_m2


def infiltrasyon_yuku(
    ACH: float,
    V_oda_m3: float,
    T_dis_C: float,
    RH_dis: float,
    T_icin_C: float,
    RH_icin: float,
    P_kPa: float,
) -> dict:
    """Hava değişiminden duyarlı/gizli/toplam yük [W].

    V̇ = ACH·V/3600; ṁ_da = ρ_da(P, T_dis, W_dis)·V̇.
    q_t = ṁ_da·(h_dis − h_icin); q_s = ṁ_da·(1.006+1.86·W_icin)·ΔT;
    q_l = q_t − q_s (ASHRAE Ch.18 duyarlı/gizli ayrımı). `P_kPa` zorunludur.
    """
    _negatif_olmadi("ACH", ACH)
    _negatif_olmadi("V_oda_m3", V_oda_m3)
    W_dis = psi.nem_orani_bagil_nem(T_dis_C, RH_dis, P_kPa)
    W_icin = psi.nem_orani_bagil_nem(T_icin_C, RH_icin, P_kPa)
    Vdot = ACH * V_oda_m3 / SANIYE_SAAT
    rho_da = kuru_hava_yogunlugu_kg_m3(P_kPa, T_dis_C, W_dis)
    m_da = rho_da * Vdot

    h_dis = psi.entalpi_kJ_kg(T_dis_C, W_dis)
    h_icin = psi.entalpi_kJ_kg(T_icin_C, W_icin)
    qt_kW = m_da * (h_dis - h_icin)
    cp_nemli = psi.CP_KURU_HAVA + psi.CP_SU_BUHARI * W_icin
    qs_kW = m_da * cp_nemli * (T_dis_C - T_icin_C)
    ql_kW = qt_kW - qs_kW
    return {
        "q_s_W": qs_kW * W_BASINA_KW,
        "q_l_W": ql_kW * W_BASINA_KW,
        "q_t_W": qt_kW * W_BASINA_KW,
        "Vdot_m3_s": Vdot,
        "m_da_kg_s": m_da,
        "W_dis_kg_kg": W_dis,
        "W_icin_kg_kg": W_icin,
        "P_kPa": P_kPa,
    }


def ic_kazanclar_W(
    kisi_sayisi: float,
    kisi_basina_duyulur_W: float,
    kisi_basina_gizli_W: float,
    aydinlatma_W: float,
    ekipman_duyulur_W: float,
    ekipman_gizli_W: float,
) -> dict:
    """İç kazançlar [W]. Bütün katsayılar girdidir; ASHRAE tablosundan kopyalanmaz."""
    for ad, deger in (
        ("kisi_sayisi", kisi_sayisi),
        ("kisi_basina_duyulur_W", kisi_basina_duyulur_W),
        ("kisi_basina_gizli_W", kisi_basina_gizli_W),
        ("aydinlatma_W", aydinlatma_W),
        ("ekipman_duyulur_W", ekipman_duyulur_W),
        ("ekipman_gizli_W", ekipman_gizli_W),
    ):
        _negatif_olmadi(ad, deger)
    qs = kisi_sayisi * kisi_basina_duyulur_W + aydinlatma_W + ekipman_duyulur_W
    ql = kisi_sayisi * kisi_basina_gizli_W + ekipman_gizli_W
    return {"q_s_W": qs, "q_l_W": ql, "q_t_W": qs + ql}


def toplam_yuk(bilesenler: list[dict]) -> dict:
    """Bileşen yüklerini toplar; SHR'i Modül 2'den alır."""
    qs = sum(b["q_s_W"] for b in bilesenler)
    ql = sum(b["q_l_W"] for b in bilesenler)
    qt = qs + ql
    return {
        "q_sensible_W": qs,
        "q_latent_W": ql,
        "q_total_W": qt,
        "SHR": km.shr(qs, qt),  # Modül 2; burada yeniden yazılmadı
    }


def oda_yuku(konfig: dict) -> dict:
    """Tek oda modeli: dört bileşen + toplam. Tüm katsayılar ``konfig``'den gelir.

    Gerekli anahtarlar: P_kPa, T_dis_C, RH_dis, T_icin_C, RH_icin, V_oda_m3,
    ACH, yuzeyler[{U_W_m2K, A_m2}], pencereler[{A_m2, SHGC, I_W_m2}],
    kisi_sayisi, kisi_basina_duyulur_W, kisi_basina_gizli_W, aydinlatma_W,
    ekipman_duyulur_W, ekipman_gizli_W. Varsayılan değer YOK.
    """
    k = konfig
    iletim = sum(
        iletim_yuku_W(y["U_W_m2K"], y["A_m2"], k["T_dis_C"], k["T_icin_C"])
        for y in k["yuzeyler"]
    )
    gunes = sum(
        pencere_gunes_yuku_W(p["A_m2"], p["SHGC"], p["I_W_m2"]) for p in k["pencereler"]
    )
    inf = infiltrasyon_yuku(
        k["ACH"], k["V_oda_m3"], k["T_dis_C"], k["RH_dis"],
        k["T_icin_C"], k["RH_icin"], k["P_kPa"],
    )
    ic = ic_kazanclar_W(
        k["kisi_sayisi"], k["kisi_basina_duyulur_W"], k["kisi_basina_gizli_W"],
        k["aydinlatma_W"], k["ekipman_duyulur_W"], k["ekipman_gizli_W"],
    )
    toplam = toplam_yuk(
        [
            {"q_s_W": iletim, "q_l_W": 0.0},
            {"q_s_W": gunes, "q_l_W": 0.0},
            {"q_s_W": inf["q_s_W"], "q_l_W": inf["q_l_W"]},
            {"q_s_W": ic["q_s_W"], "q_l_W": ic["q_l_W"]},
        ]
    )
    return {
        "iletim_W": iletim,
        "gunes_W": gunes,
        "infiltrasyon_W": inf["q_t_W"],
        "ic_kazanc_W": ic["q_t_W"],
        "P_kPa": k["P_kPa"],
        **toplam,
    }
