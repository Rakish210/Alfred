"""Modül 1 — Çekirdek psikrometri (SI birimleri).

Formüller: ASHRAE Handbook — Fundamentals (2017), Chapter 1.
Katsayılar ve eşikler PsychroLib 2.5.0 kaynak koduyla çapraz kontrol edildi.
Kaynaklar: KAYNAKLAR.md

Tasarım kararları:
  * Basınç (P_kPa) hiçbir fonksiyonda varsayılan değil: irtifa etkisi sessizce kaybolmasın.
  * irtifa -> basınç dönüşümü ICAO standart atmosfer ile yapılır; DEM/datum/belirsizlik
    Modül 4'ün işidir, burada üretilmez.
  * bağıl nem 0..1 aralığındaki kesirdir (yüzde değil).
  * Dış bağımlılık YOK; psychrolib yalnızca testlerde doğrulama oracle'ıdır.
"""

from __future__ import annotations

import math

SIFIR_SANTIGRAT_K = 273.15
SU_UCUNLU_NOKTA_C = 0.01  # ASHRAE formülleri 0 °C'de değil 0.01 °C'de dal değiştirir
SU_DONMA_NOKTASI_C = 0.0  # yaş termometre dalı için eşik (ASHRAE eş. 33/35)
MIN_SICAKLIK_C = -100.0
MAX_SICAKLIK_C = 200.0

ORAN_MW_MDA = 0.621945      # su buharı / kuru hava molekül ağırlığı oranı
CP_KURU_HAVA = 1.006        # kJ/(kg.K)
CP_SU_BUHARI = 1.86         # kJ/(kg.K)
H_FG_0C = 2501.0            # kJ/kg, 0 °C'de buharlaşma gizli ısısı
CP_SIVI_SU = 4.186          # kJ/(kg.K)
H_SUB_0C = 2830.0           # kJ/kg, 0 °C'de sublimasyon gizli ısısı
CP_BUZ = 2.1                # kJ/(kg.K)

# ln(Pws) = C1/T + C2 + C3*T + C4*T^2 + C5*T^3 + C6*T^4 + C7*ln(T), T [K], Pws [Pa]
_KATSAYI_SIVI = (
    -5.8002206e3, 1.3914993, -4.8640239e-2, 4.1764768e-5,
    -1.4452093e-8, 0.0, 6.5459673,
)
_KATSAYI_BUZ = (
    -5.6745359e3, 6.3925247, -9.677843e-3, 6.2215701e-7,
    2.0747825e-9, -9.484024e-13, 4.1635019,
)

# ICAO 1993 / ISO 2533 troposfer sabitleri (yalnızca P_kPa türetimi için)
_P0_KPA = 101.325
_T0_K = 288.15
_L_K_M = 0.0065
_G_M_S2 = 9.80665
_M_KG_MOL = 0.0289644
_R_J_MOL_K = 8.3144598
_USS = _G_M_S2 * _M_KG_MOL / (_R_J_MOL_K * _L_K_M)


def _sicakligi_dogrula(T_C: float) -> None:
    if not MIN_SICAKLIK_C <= T_C <= MAX_SICAKLIK_C:
        raise ValueError(f"Sıcaklık [-100, 200] °C aralığında olmalı: {T_C}")


def _basinci_dogrula(P_kPa: float) -> float:
    if P_kPa <= 0:
        raise ValueError(f"Mutlak basınç pozitif olmalı: {P_kPa} kPa")
    return P_kPa * 1000.0


def _nem_oranini_dogrula(W: float) -> None:
    if W < 0:
        raise ValueError(f"Nem oranı negatif olamaz: {W}")


def _katsayi_sec(T_C: float) -> tuple[float, ...]:
    return _KATSAYI_BUZ if T_C <= SU_UCUNLU_NOKTA_C else _KATSAYI_SIVI


def doygun_buhar_basinci_Pa(T_C: float) -> float:
    """Doymuş su buharı basıncı [Pa]; ASHRAE 2017 Ch.1 eş. 5 (buz) / 6 (sıvı)."""
    _sicakligi_dogrula(T_C)
    T = T_C + SIFIR_SANTIGRAT_K
    c1, c2, c3, c4, c5, c6, c7 = _katsayi_sec(T_C)
    ln_pws = (
        c1 / T + c2 + c3 * T + c4 * T**2 + c5 * T**3 + c6 * T**4 + c7 * math.log(T)
    )
    return math.exp(ln_pws)


def _d_ln_pws_dT(T_K: float) -> float:
    """ln(Pws)'nin sıcaklığa göre analitik türevi; çiy noktası NR iterasyonu için."""
    c1, c2, c3, c4, c5, c6, c7 = _katsayi_sec(T_K - SIFIR_SANTIGRAT_K)
    return -c1 / T_K**2 + c3 + 2 * c4 * T_K + 3 * c5 * T_K**2 + 4 * c6 * T_K**3 + c7 / T_K


def buhar_basinci_ilave_nem_orani(W: float, P_kPa: float) -> float:
    """Nem oranından buhar kısmi basıncı [Pa]; ASHRAE 2017 Ch.1 eş. 20."""
    _nem_oranini_dogrula(W)
    P_Pa = _basinci_dogrula(P_kPa)
    return P_Pa * W / (ORAN_MW_MDA + W)


def nem_orani_ilave_buhar_basinci(Pv_Pa: float, P_kPa: float) -> float:
    """Kısmi buhar basıncından nem oranı [kg/kg]; ASHRAE 2017 Ch.1 eş. 20."""
    P_Pa = _basinci_dogrula(P_kPa)
    if not 0 <= Pv_Pa < P_Pa:
        raise ValueError(f"Buhar basıncı [0, P) aralığında olmalı: {Pv_Pa} Pa")
    return ORAN_MW_MDA * Pv_Pa / (P_Pa - Pv_Pa)


def nem_orani_yas_kuru(T_db_C: float, T_wb_C: float, P_kPa: float) -> float:
    """Kuru/yaş termometre ve basınçtan nem oranı [kg/kg].

    ASHRAE 2017 Ch.1 eş. 33 (0 °C üstü) ve eş. 35 (0 °C altı, buz dalı).
    """
    _sicakligi_dogrula(T_db_C)
    _sicakligi_dogrula(T_wb_C)
    P_Pa = _basinci_dogrula(P_kPa)
    if T_wb_C > T_db_C:
        raise ValueError("Yaş termometre sıcaklığı kuru termometreyi aşamaz")

    pws_wb = doygun_buhar_basinci_Pa(T_wb_C)
    if pws_wb >= P_Pa:
        raise ValueError("Ortam basıncı yaş termometrede doymuş buhar basıncından küçük")
    Ws_star = ORAN_MW_MDA * pws_wb / (P_Pa - pws_wb)

    if T_wb_C >= SU_DONMA_NOKTASI_C:
        pay = (H_FG_0C - (CP_SIVI_SU - CP_SU_BUHARI) * T_wb_C) * Ws_star
        pay -= CP_KURU_HAVA * (T_db_C - T_wb_C)
        payda = H_FG_0C + CP_SU_BUHARI * T_db_C - CP_SIVI_SU * T_wb_C
    else:
        pay = (H_SUB_0C - 0.24 * T_wb_C) * Ws_star
        pay -= CP_KURU_HAVA * (T_db_C - T_wb_C)
        payda = H_SUB_0C + CP_SU_BUHARI * T_db_C - CP_BUZ * T_wb_C

    W = pay / payda
    if W < 0:
        raise ValueError(f"Fiziksel olmayan negatif nem oranı: {W}")
    return W


def nem_orani_bagil_nem(T_db_C: float, RH: float, P_kPa: float) -> float:
    """Kuru sıcaklık ve bağıl nem kesrinden nem oranı [kg/kg]; RH 0..1."""
    _sicakligi_dogrula(T_db_C)
    if not 0.0 <= RH <= 1.0:
        raise ValueError(f"Bağıl nem 0..1 aralığında olmalı: {RH}")
    P_Pa = _basinci_dogrula(P_kPa)
    Pv_Pa = RH * doygun_buhar_basinci_Pa(T_db_C)
    return nem_orani_ilave_buhar_basinci(Pv_Pa, P_Pa / 1000.0)


def bagil_nem(T_db_C: float, W: float, P_kPa: float) -> float:
    """Nem oranından bağıl nem kesri [0..1]; ASHRAE 2017 Ch.1 eş. 20 + 5/6."""
    _sicakligi_dogrula(T_db_C)
    _nem_oranini_dogrula(W)
    Pv_Pa = buhar_basinci_ilave_nem_orani(W, P_kPa)
    return Pv_Pa / doygun_buhar_basinci_Pa(T_db_C)


def entalpi_kJ_kg(T_db_C: float, W: float) -> float:
    """Nemli hava entalpisi [kJ/kg kuru hava]; ASHRAE 2017 Ch.1 eş. 30."""
    _sicakligi_dogrula(T_db_C)
    _nem_oranini_dogrula(W)
    return CP_KURU_HAVA * T_db_C + W * (H_FG_0C + CP_SU_BUHARI * T_db_C)


def ciy_noktasi(T_db_C: float, W: float, P_kPa: float) -> float:
    """Çiy noktası [°C]; Pws(T)=Pv denkleminin Newton-Raphson ters çözümü.

    ASHRAE 2017 Ch.1 eş. 5/6'nın ters çevrimi. Doymuş buhar basıncı
    regresyonları (eş. 37/38) yerine türev analitik kullanılır; PsychroLib
    GetTDewPointFromVapPres ile aynı yaklaşım.
    """
    _nem_oranini_dogrula(W)
    Pv_Pa = buhar_basinci_ilave_nem_orani(W, P_kPa)
    if not doygun_buhar_basinci_Pa(MIN_SICAKLIK_C) <= Pv_Pa <= doygun_buhar_basinci_Pa(MAX_SICAKLIK_C):
        raise ValueError("Buhar basıncı formül geçerlilik aralığının dışında")

    T = T_db_C
    ln_pv = math.log(Pv_Pa)
    for _ in range(100):
        T_K = T + SIFIR_SANTIGRAT_K
        f = math.log(doygun_buhar_basinci_Pa(T)) - ln_pv
        turev = _d_ln_pws_dT(T_K)
        yeni = T - f / turev
        yeni = max(MIN_SICAKLIK_C, min(MAX_SICAKLIK_C, yeni))
        if abs(yeni - T) <= 1e-9:
            return min(yeni, T_db_C)
        T = yeni
    raise ValueError("Çiy noktası yakınsamadı")


def standart_atmosfer_basinci_kPa(z_m: float) -> float:
    """ICAO standart atmosfer troposfer basıncı [kPa].

    P = P0 * (1 - L*z/T0)^(g*M/(R*L)). Yalnızca irtifa->basınç kolaylığıdır;
    DEM kaynağı, datum (EGM96/EGM2008) ve belirsizlik bandı Modül 4'te ele alınır.
    """
    if not -5000.0 <= z_m <= 11000.0:
        raise ValueError("Troposfer modeli [-5000, 11000] m aralığında geçerli")
    return _P0_KPA * (1 - _L_K_M * z_m / _T0_K) ** _USS


def psikrometrik_durum(T_db_C: float, T_wb_C: float, P_kPa: float) -> dict:
    """Kuru/yaş termometre -> tüm durum büyüklükleri (tek çağrı)."""
    W = nem_orani_yas_kuru(T_db_C, T_wb_C, P_kPa)
    return {
        "T_db_C": T_db_C,
        "T_wb_C": T_wb_C,
        "P_kPa": P_kPa,
        "W_kg_kg": W,
        "RH": bagil_nem(T_db_C, W, P_kPa),
        "h_kJ_kg": entalpi_kJ_kg(T_db_C, W),
        "T_ciy_C": ciy_noktasi(T_db_C, W, P_kPa),
    }
