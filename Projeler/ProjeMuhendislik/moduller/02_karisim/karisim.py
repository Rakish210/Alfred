"""Modül 2 — Hava karışımı ve prosesler (SI birimleri).

Formüller: ASHRAE Handbook Fundamentals 2021 Ch.1 (adıyabatik karışım, eş. 44;
entalpi eş. 30) ve Ch.18 (SHR = qs/qt). Katsayılar Modül 1'den (``psi``)
alınır; bu modülde yeni sayısal katsayı üretilmez. Kaynaklar: KAYNAKLAR.md

Tasarım kararları:
  * ``P_kPa`` hiçbir fonksiyonda varsayılan değildir.
  * Karışımda W ve h kuru hava kütlesiyle ağırlıklandırılır; RH ve çiy noktası
    karışım basıncında Modül 1 ile yeniden türetilir.
  * Saf duyarlı proseslerde W sabittir; gizli ısı içeren proses için
    ``nemlendirme`` giriş/çıkış W'sini açıkça alır.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

_PSI_YOLU = Path(__file__).resolve().parents[1] / "01_psikrometri" / "psikrometri.py"


def _dosyadan_modul(ad: str, yol: Path):
    """Modül 1'i dosya yolundan yükler; cwd/sys.path'e bağımlı değil."""
    spec = importlib.util.spec_from_file_location(ad, yol)
    if spec is None or spec.loader is None:
        raise ImportError(f"Modül yüklenemedi: {yol}")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


psi = _dosyadan_modul("psikrometri", _PSI_YOLU)


def _basinci_dogrula(P_kPa: float) -> None:
    # Modül 1'in basınç doğrulamasını yeniden kullan (0 W -> Pv = 0).
    psi.buhar_basinci_ilave_nem_orani(0.0, P_kPa)


def _durum(T_db_C: float, W_kg_kg: float, P_kPa: float) -> dict:
    """Modül 1 ile tutarlı tam durum sözlüğü (RH/çiy karışım basıncında)."""
    RH = psi.bagil_nem(T_db_C, W_kg_kg, P_kPa)  # aynı zamanda girdi doğrulaması
    if RH > 1.0 + 1e-12:
        raise ValueError(f"Fiziksel olmayan aşırı doygun durum: RH={RH}")
    return {
        "T_db_C": T_db_C,
        "W_kg_kg": W_kg_kg,
        "h_kJ_kg": psi.entalpi_kJ_kg(T_db_C, W_kg_kg),
        "RH": min(RH, 1.0),
        "T_ciy_C": psi.ciy_noktasi(T_db_C, W_kg_kg, P_kPa),
        "P_kPa": P_kPa,
    }


def karisim(ak1: dict, ak2: dict, P_kPa: float) -> dict:
    """İki nemli hava akışının adıyabatik karışımı (ASHRAE Ch.1 eş. 44).

    ``ak`` sözlükleri ``T_db_C``, ``W_kg_kg`` ve ``m_da_kg_s`` (kuru hava
    kütle akışı, kg/s) anahtarlarını içermelidir. W ve h kuru hava kütlesiyle
    ağırlıklandırılır; kuru termometre eş. 30'un analitik ters çözümüdür.
    """
    _basinci_dogrula(P_kPa)
    m1, m2 = ak1["m_da_kg_s"], ak2["m_da_kg_s"]
    if m1 <= 0 or m2 <= 0:
        raise ValueError("Kütle akışları pozitif olmalı")
    toplam = m1 + m2

    h1 = psi.entalpi_kJ_kg(ak1["T_db_C"], ak1["W_kg_kg"])
    h2 = psi.entalpi_kJ_kg(ak2["T_db_C"], ak2["W_kg_kg"])
    W = (m1 * ak1["W_kg_kg"] + m2 * ak2["W_kg_kg"]) / toplam
    h = (m1 * h1 + m2 * h2) / toplam
    T_db = (h - psi.H_FG_0C * W) / (psi.CP_KURU_HAVA + psi.CP_SU_BUHARI * W)

    c = _durum(T_db, W, P_kPa)
    c["m_da_kg_s"] = toplam
    return c


def isitma(giris: dict, T_cikis_C: float, P_kPa: float) -> dict:
    """Sabit nem oranında duyarlı ısıtma; ``q_kJ_kg`` entalpi artışıdır."""
    _basinci_dogrula(P_kPa)
    if T_cikis_C <= giris["T_db_C"]:
        raise ValueError("Isıtma çıkış sıcaklığı girişten yüksek olmalı")
    cikis = _durum(T_cikis_C, giris["W_kg_kg"], P_kPa)
    cikis["q_kJ_kg"] = cikis["h_kJ_kg"] - psi.entalpi_kJ_kg(
        giris["T_db_C"], giris["W_kg_kg"]
    )
    return cikis


def sogutma(giris: dict, T_cikis_C: float, P_kPa: float) -> dict:
    """Sabit nem oranında duyarlı soğutma (yoğuşma kapsam dışı)."""
    _basinci_dogrula(P_kPa)
    if T_cikis_C >= giris["T_db_C"]:
        raise ValueError("Soğutma çıkış sıcaklığı girişten düşük olmalı")
    if T_cikis_C < psi.ciy_noktasi(giris["T_db_C"], giris["W_kg_kg"], P_kPa):
        raise ValueError("Çiy noktası altı: yoğuşmalı soğutma bu modülde yok")
    cikis = _durum(T_cikis_C, giris["W_kg_kg"], P_kPa)
    cikis["q_kJ_kg"] = cikis["h_kJ_kg"] - psi.entalpi_kJ_kg(
        giris["T_db_C"], giris["W_kg_kg"]
    )
    return cikis


def nemlendirme(giris: dict, W_cikis: float, T_cikis_C: float, P_kPa: float) -> dict:
    """Nemlendirme: çıkış W ve kuru termometre açıkça verilir (buhar püskürtme varsayılmaz)."""
    _basinci_dogrula(P_kPa)
    if W_cikis <= giris["W_kg_kg"]:
        raise ValueError("Nemlendirmede çıkış nem oranı girişten yüksek olmalı")
    cikis = _durum(T_cikis_C, W_cikis, P_kPa)
    cikis["q_kJ_kg"] = cikis["h_kJ_kg"] - psi.entalpi_kJ_kg(
        giris["T_db_C"], giris["W_kg_kg"]
    )
    return cikis


def shr(sensible: float, total: float) -> float:
    """Duyarlı/total oranı; iki girdi aynı birimde (kJ/kg veya kW) olmalı."""
    if total == 0:
        raise ValueError("Toplam ısı sıfır: SHR tanımsız")
    return sensible / total


def shr_proses(giris: dict, cikis: dict, P_kPa: float) -> float:
    """İki durum arasındaki SHR (ASHRAE Ch.18 / Engineering Toolbox eş. 2).

    qs = (1.006 + 1.86*W) * ΔT  [kJ/kg kuru hava]; qt = Δh [kJ/kg kuru hava].
    Katsayılar Modül 1'den gelir; oran birimsizdir, kütle akışıyla değişmez.
    """
    g = _durum(giris["T_db_C"], giris["W_kg_kg"], P_kPa)
    c = _durum(cikis["T_db_C"], cikis["W_kg_kg"], P_kPa)
    cp_nemli = psi.CP_KURU_HAVA + psi.CP_SU_BUHARI * g["W_kg_kg"]
    qs = cp_nemli * (c["T_db_C"] - g["T_db_C"])
    qt = c["h_kJ_kg"] - g["h_kJ_kg"]
    return shr(qs, qt)
