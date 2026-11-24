"""Modül 4 — İrtifa / datum düzeltmesi ve belirsizlik bandı (SI birimleri).

Formüller ve kaynaklar (tam kaynak listesi: KAYNAKLAR.md):
  * ICAO/ISA troposfer basıncı: Modül 1'in ``standart_atmosfer_basinci_kPa``
    fonksiyonu doğrudan kullanılır; katsayılar burada tekrar yazılmaz.
  * Klasik ISA karşılaştırma formülü: g0=9.80665, p0=101325, T0=288.15,
    -6.5e-3 K/m, R_d=287.05287 J/(kg.K) — ICAO Doc 7488/3, arXiv:2101.10744.[5]
  * ASHRAE 2017 Ch.1 eş.3 (yuvarlatılmış 2.25577e-5 / 5.2559), PsychroLib
    2.5.0 kaynak kodundan okundu; yalnızca dış doğrulama içindir.[9]
  * Geoid yüksekliği ilişkisi h ≈ H + N — NOAA/NGS.[8]
  * EGM96/EGM2008 doğruluk ve çözünürlük bilgileri NASA/NGA yayınlarındandır.[1][2][3]
    Bu modül EGM katsayısı veya noktasal geoid değeri ÜRETMEZ.

Tasarım kararları:
  * ``irtifa_satiri`` çıktısında ``z_m``, ``P_kPa``, ``dem_kaynağı`` ve
    ``belirsizlik_bandi`` zorunludur; eksik girdi ya TypeError/ValueError ya
    da açık ``null`` üretir. Sessiz varsayılan YOK.
  * EGM96/EGM2008 noktasal değeri yoksa geoid düzeltmesi ``null`` bırakılır;
    yalnızca model doğrulukları verilmişse band en kötü durum toplamıyla
    GENİŞLETİLİR, hiçbiri yoksa band ``null`` olur ("veri yok").
  * Üretilen ``P_kPa`` doğrudan Modül 1'e geçirilebilir.
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

_MODULLER = Path(__file__).resolve().parents[1]


def _dosyadan_modul(ad: str, yol: Path):
    spec = importlib.util.spec_from_file_location(ad, yol)
    if spec is None or spec.loader is None:
        raise ImportError(f"Modül yüklenemedi: {yol}")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


psi = _dosyadan_modul("psikrometri", _MODULLER / "01_psikrometri" / "psikrometri.py")

# Klasik ISA sabitleri — [5]. Modül 1'in molar sabitlerinden TÜRETLİLMEDİ;
# bağımsız yayın kaynağından alındı ve fark testlerde ölçülüyor.
P0_KPA = 101.325
T0_K = 288.15
L_K_M = 0.0065
G_M_S2 = 9.80665
R_D_ISA_J_KG_K = 287.05287
Z_MIN_M = -5000.0
Z_MAX_M = 11000.0

# ASHRAE 2017 Ch.1 eş.3 katsayıları (PsychroLib 2.5.0 kaynak kodu [9]).
_ASHRAE_ES3_CARPAN = 2.25577e-5
_ASHRAE_ES3_US = 5.2559

_REFERANS_DATUMLAR = ("EGM96", "EGM2008", "elipsoidal")
_MODELLER = ("modul1", "klasik")
_TUREV_ADIMI_M = 1e-3  # sayısal türev için merkezi fark adımı (yöntem sabiti)


def _sayi(yol: str, deger) -> float:
    if deger is None:
        raise TypeError(f"{yol} zorunludur; varsayılan yok")
    if isinstance(deger, bool) or not isinstance(deger, (int, float)):
        raise ValueError(f"{yol} sayı olmalı: {deger!r}")
    if not math.isfinite(deger):
        raise ValueError(f"{yol} sonlu olmalı: {deger!r}")
    return float(deger)


def _irtifa_araligi(z_m: float) -> None:
    if not Z_MIN_M <= z_m <= Z_MAX_M:
        raise ValueError(f"Troposfer modeli [{Z_MIN_M}, {Z_MAX_M}] m aralığında geçerli: {z_m}")


def P_ISA_modul1_kPa(z_m: float) -> float:
    """Birincir basınç modeli: Modül 1'in ICAO/ISA fonksiyonu (hat değiştirmez)."""
    return psi.standart_atmosfer_basinci_kPa(_sayi("z_m", z_m))


def P_ISA_klasik_kPa(z_m: float) -> float:
    """Klasik ISA: P = P0·(1 − L·z/T0)^(g/(R_d·L)) [kPa], R_d kaynaklı.[5]"""
    z = _sayi("z_m", z_m)
    _irtifa_araligi(z)
    us = G_M_S2 / (R_D_ISA_J_KG_K * L_K_M)
    return P0_KPA * (1.0 - L_K_M * z / T0_K) ** us


def P_ASHRAE_es3_kPa(z_m: float) -> float:
    """ASHRAE 2017 Ch.1 eş.3, yuvarlatılmış katsayılar — dış doğrulama içindir.[9]"""
    z = _sayi("z_m", z_m)
    _irtifa_araligi(z)
    return P0_KPA * (1.0 - _ASHRAE_ES3_CARPAN * z) ** _ASHRAE_ES3_US


def ISA_farki_kPa(z_m: float) -> float:
    """Modül 1 ile klasik ISA arasındaki gerçek fark; gizlenmez, raporlanır."""
    return P_ISA_modul1_kPa(z_m) - P_ISA_klasik_kPa(z_m)


def basinctan_irtifa_m(P_kPa: float, model: str = "modul1") -> float:
    """Basınç -> irtifa; seçilen forward fonksiyonunun sayısal (ikiye bölme) tersi.

    Katsayı tekrarı yoktur: ters çözüm doğrudan ``P_ISA_modul1_kPa`` veya
    ``P_ISA_klasik_kPa`` üzerinde yapılır, böylece Modül 1 ile sapma olasılığı
    kalmaz. 80 iterasyon aralığı 1e-12 m altına indirir.
    """
    P = _sayi("P_kPa", P_kPa)
    if model not in _MODELLER:
        raise ValueError(f"model {_MODELLER} içinden olmalı: {model!r}")
    fn = P_ISA_modul1_kPa if model == "modul1" else P_ISA_klasik_kPa
    alt, ust = Z_MIN_M, Z_MAX_M
    P_alt, P_ust = fn(alt), fn(ust)  # basınç irtifayla azalır
    if not P_ust <= P <= P_alt:
        raise ValueError(f"Basınç troposfer aralığının dışında: {P} kPa")
    for _ in range(80):
        orta = (alt + ust) / 2.0
        if fn(orta) > P:
            alt = orta
        else:
            ust = orta
    return (alt + ust) / 2.0


def datum_duzeltmesi_m(egm96_geoid_m: float, egm2008_geoid_m: float) -> float:
    """EGM96 ortometrik yüksekliğini EGM2008'e çevirmek için eklenecek düzeltme.

    NOAA/NGS: h ≈ H + N  =>  H2008 − H1996 = N1996 − N2008.[8]
    Girdiler iki modelin AYNI noktadaki geoid yükseklikleridir (metre).
    Bu fonksiyon geoid değeri üretmez; yalnızca verilen iki değerin farkını alır.
    """
    if egm96_geoid_m is None or egm2008_geoid_m is None:
        raise ValueError("EGM96 ve EGM2008 geoid değerleri zorunludur; eksik veri sessizce varsayılmayacak")
    N96 = _sayi("egm96_geoid_m", egm96_geoid_m)
    N08 = _sayi("egm2008_geoid_m", egm2008_geoid_m)
    return N96 - N08


def _basinc_turevi_kPa_m(z_m: float) -> float:
    """dP/dz, Modül 1 forward fonksiyonunun merkezi farkı (yeni katsayı yok)."""
    return (
        P_ISA_modul1_kPa(z_m + _TUREV_ADIMI_M) - P_ISA_modul1_kPa(z_m - _TUREV_ADIMI_M)
    ) / (2.0 * _TUREV_ADIMI_M)


def irtifa_satiri(
    z_m: float,
    dem_kaynagi: str,
    dem_dogruluk_m: float,
    *,
    referans_datum: str,
    kapsama_katsayisi: float,
    egm96_geoid_m: float | None = None,
    egm2008_geoid_m: float | None = None,
    egm96_dogruluk_m: float | None = None,
    egm2008_dogruluk_m: float | None = None,
    T_db_C: float | None = None,
    T_wb_C: float | None = None,
) -> dict:
    """Tek hesap satırı: irtifa + datum + basınç + belirsizlik + Modül 1 durumu.

    Zorunlu: ``z_m``, ``dem_kaynagi``, ``dem_dogruluk_m``, ``referans_datum``,
    ``kapsama_katsayisi``. EGM çifti yarım verilirse ValueError; hiç verilmezse
    düzeltme ``null`` kalır. Sıcaklık çifti verilirse Modül 1 çağrılır.
    """
    z = _sayi("z_m", z_m)
    _irtifa_araligi(z)

    if not isinstance(dem_kaynagi, str) or not dem_kaynagi.strip():
        raise ValueError(f"dem_kaynağı boş olamaz: {dem_kaynagi!r}")
    u_dem = _sayi("dem_dogruluk_m", dem_dogruluk_m)
    if u_dem < 0:
        raise ValueError(f"dem_dogruluk_m negatif olamaz: {u_dem}")
    if referans_datum not in _REFERANS_DATUMLAR:
        raise ValueError(f"referans_datum {_REFERANS_DATUMLAR} içinden olmalı: {referans_datum!r}")
    k = _sayi("kapsama_katsayisi", kapsama_katsayisi)
    if k <= 0:
        raise ValueError(f"kapsama_katsayisi pozitif olmalı: {k}")

    N96_veri = egm96_geoid_m is not None
    N08_veri = egm2008_geoid_m is not None
    if N96_veri != N08_veri:
        raise ValueError("EGM96 ve EGM2008 geoid değerleri birlikte verilmeli (biri eksik)")
    u96_veri = egm96_dogruluk_m is not None
    u08_veri = egm2008_dogruluk_m is not None
    if u96_veri != u08_veri:
        raise ValueError("EGM96 ve EGM2008 doğruluk değerleri birlikte verilmeli")
    if N96_veri and not u96_veri:
        raise ValueError("Noktasal geoid verisiyle birlikte model doğrulukları zorunludur")

    u96 = _sayi("egm96_dogruluk_m", egm96_dogruluk_m) if u96_veri else None
    u08 = _sayi("egm2008_dogruluk_m", egm2008_dogruluk_m) if u08_veri else None
    for ad, u in (("egm96_dogruluk_m", u96), ("egm2008_dogruluk_m", u08)):
        if u is not None and u < 0:
            raise ValueError(f"{ad} negatif olamaz: {u}")

    if (T_db_C is None) != (T_wb_C is None):
        raise ValueError("T_db_C ve T_wb_C birlikte verilmeli (biri eksik)")

    # Datum düzeltmesi: hedef her zaman EGM2008 çerçevesidir.
    if N96_veri:
        if egm96_geoid_m is None or egm2008_geoid_m is None:
            raise ValueError("EGM geoid çifti eksik")
        dz = datum_duzeltmesi_m(egm96_geoid_m, egm2008_geoid_m)
        if referans_datum != "EGM96":
            dz = 0.0  # EGM2008 veya elipsoidal girdide EGM2008'e çevirme gerekmez
        z_duzeltilmis = z + dz
        P_dz = P_ISA_modul1_kPa(z_duzeltilmis) - P_ISA_modul1_kPa(z)
        datum_durum = "noktasal" if referans_datum == "EGM96" else "duzeltme_gerekmedi"
        datum_not = "h ≈ H + N; H2008 - H1996 = N1996 - N2008 [8]"
    else:
        dz = None
        z_duzeltilmis = z
        P_dz = None
        datum_durum = "veri_yok"
        datum_not = (
            "EGM96/EGM2008 noktasal geoid verisi yok; datum düzeltmesi yapılamadı. "
            "ISA denklemi jeopotansiyel yükseklik kullanır; ortometrik yüksekliğin "
            "jeopotansiyel farkı nicelenemedi."
        )

    P_kPa = P_ISA_modul1_kPa(z_duzeltilmis)

    # Belirsizlik bandı — katsayı yok, girdi doğruluklarından türetilir.
    if N96_veri:
        if u96 is None or u08 is None:
            raise ValueError("Noktasal geoid verisi için doğruluk çifti zorunludur")
        z_band = k * math.sqrt(u_dem**2 + u96**2 + u08**2)
        band_durum = "noktasal"
        band_not = (
            "Bağımsız DEM/EGM96/EGM2008 hataları kareler toplamı (RSS) ile birleştirildi; "
            "model doğrulukları çağıran tarafın kaynaklı girdisidir."
        )
    elif u96_veri:
        if u96 is None or u08 is None:
            raise ValueError("Model doğruluk çifti eksik")
        z_band = k * (u_dem + u96 + u08)  # en kötü durum: doğrusal toplam
        band_durum = "genis_model_dogrulugu"
        band_not = (
            "Noktasal geoid verisi yok; yalnızca yayınlanmış model doğrulukları var. "
            "Korelasyon bilinmediği için RSS yerine en kötü durum toplamı kullanıldı "
            "(bilinçli olarak geniş band). Bu bir ölçüm değil, model sınırıdır."
        )
    else:
        z_band = None
        band_durum = "veri_yok"
        band_not = (
            "veri yok: ne noktasal EGM96/EGM2008 değeri ne de model doğruluğu verildi; "
            "geoid katkısı nicelenemediği için band null bırakıldı (geniş/yoksayılamaz)."
        )
    P_band = abs(_basinc_turevi_kPa_m(z_duzeltilmis)) * z_band if z_band is not None else None

    psikrometri = None
    if T_db_C is not None:
        psikrometri = psi.psikrometrik_durum(T_db_C, T_wb_C, P_kPa)

    return {
        "z_m": z,
        "z_duzeltilmis_m": z_duzeltilmis,
        "P_kPa": P_kPa,
        "dem_kaynagi": dem_kaynagi,
        "belirsizlik_bandi": {
            "durum": band_durum,
            "kapsama_katsayisi": k,
            "dem_dogruluk_m": u_dem,
            "egm96_dogruluk_m": u96,
            "egm2008_dogruluk_m": u08,
            "z_bandi_m": z_band,
            "P_bandi_kPa": P_band,
            "not": band_not,
        },
        "datum": {
            "referans_datum": referans_datum,
            "hedef_datum": "EGM2008",
            "egm96_geoid_m": egm96_geoid_m if N96_veri else None,
            "egm2008_geoid_m": egm2008_geoid_m if N08_veri else None,
            "datum_duzeltmesi_m": dz,
            "P_duzeltmesi_kPa": P_dz,
            "durum": datum_durum,
            "not": datum_not,
        },
        "P_kaynagi": "ICAO/ISA troposfer; Modül 1 standart_atmosfer_basinci_kPa [5][7]",
        "psikrometrik_durum": psikrometri,
    }
