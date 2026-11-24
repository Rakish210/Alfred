"""Modül 5 — Modül 1-4 sonuçlarını birleştiren JSON + Excel raporu.

Excel üretimi ``xlsx`` skill'inin openpyxl tabanlı kurallarıyla yapılır:
başlık satırı stilli, donmuş bölme (A2), autofilter, orta dikey hizalama,
28 piksel veri satırı, içeriğe göre sütun genişliği. Türev değerler
hardcode edilmez; "Ozet" sayfasında ``=B4+B5`` ve ``=B4/B6`` formülleri
yazılır ve ``fullCalcOnLoad`` açılır (openpyxl formülü hesaplamaz).

Kaynaklar ve bilinmeyenler: KAYNAKLAR.md.
Bilinmeyen alanlar ``null`` veya açık "doğrulanamadı" olarak taşınır.
"""

from __future__ import annotations

import copy
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

_MODULLER = Path(__file__).resolve().parents[1]
JSON_SCHEMA_VERSION = "1.0.0"

# Belirsizlik yayılımı için sayısal türev adımı [kPa] — yöntem sabiti,
# fiziksel katsayı değildir; XLS/JSON çıktısında kaynak olarak belirtilir.
_DP_KPA = 1e-4


def _dosyadan_modul(ad: str, yol: Path):
    spec = importlib.util.spec_from_file_location(ad, yol)
    if spec is None or spec.loader is None:
        raise ImportError(f"Modül yüklenemedi: {yol}")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


psi = _dosyadan_modul("psikrometri", _MODULLER / "01_psikrometri" / "psikrometri.py")
km = _dosyadan_modul("karisim", _MODULLER / "02_karisim" / "karisim.py")
yk = _dosyadan_modul("yuk", _MODULLER / "03_yuk" / "yuk.py")
ir = _dosyadan_modul("irtifa", _MODULLER / "04_irtifa_datum" / "irtifa.py")

KAYNAKLAR = [
    {
        "ad": "ASHRAE Handbook Fundamentals 2017, Ch.1",
        "surum": "2017",
        "url": "https://psychrometrics.github.io/psychrolib/_modules/psychrolib.html",
        "kullanim": "Modül 1 psikrometri formülleri (eş. 5/6, 20, 30, 33/35)",
    },
    {
        "ad": "ASHRAE Handbook Fundamentals 2021, Ch.17/18",
        "surum": "2021",
        "url": "https://handbook.ashrae.org/Handbooks/F21/SI/F21_Ch18/F21_Ch18_si.aspx",
        "kullanim": "Modül 3 yük bileşenleri; Modül 2 SHR",
    },
    {
        "ad": "ICAO Doc 7488/3 / ISA (arXiv:2101.10744)",
        "surum": "3. baskı, 2000",
        "url": "https://arxiv.org/html/2101.10744",
        "kullanim": "Modül 4 barometrik basınç ve ters çözüm",
    },
    {
        "ad": "NASA TP-1998-206861 (EGM96) / Pavlis vd. 2012 (EGM2008)",
        "surum": "1998 / 2012",
        "url": "https://ntrs.nasa.gov/citations/19980218814",
        "kullanim": "Modül 4 geoid modeli sınırları; noktasal veri yok",
    },
    {
        "ad": "NOAA/NGS — h = H + N",
        "surum": "1996",
        "url": "https://geodesy.noaa.gov/PUBS_LIB/gislis96.html",
        "kullanim": "Modül 4 datum düzeltmesinin işareti",
    },
]

BILINMEYENLER = [
    {
        "alan": "EGM96/EGM2008 noktasal geoid farkı",
        "durum": "doğrulanamadı",
        "sebep": "NGA grid dosyaları indirilmedi; datum_duzeltmesi_m alanı null bırakıldı.",
    },
    {
        "alan": "Jeopotansiyel ↔ ortometrik yükseklik farkı",
        "durum": "doğrulanamadı",
        "sebep": "ISA denklemi jeopotansiyel yükseklik ister; DEM ortometrik yüksekliğinin dönüşümü nicelenemedi.",
    },
    {
        "alan": "IAC / güneş geliş açısı etkisi",
        "durum": "doğrulanamadı",
        "sebep": "Modül 3 IAC=1 varsayar; kaynaklı açı tablosu seçilmedi.",
    },
    {
        "alan": "İnsan/ekipman iç kazanç katsayıları",
        "durum": "doğrulanamadı",
        "sebep": "Kaynaklı ASHRAE tablo sürümü seçilmedi; değerler zorunlu kullanıcı girdisidir.",
    },
    {
        "alan": "Modül 2/3 belirsizlik yayılımı",
        "durum": "doğrulanamadı",
        "sebep": "Karışım ve yük bileşenlerinin girdi hatalarından band üretimi bu sürümde tanımlı değil; band alanı null.",
    },
    {
        "alan": "21 Kas senaryo kaydı",
        "durum": "doğrulanamadı",
        "sebep": "Orijinal senaryo kaydı yok; T_db=35 °C / T_wb=19 °C Modül 1'den devralındı.",
    },
]


def ornek_girdi() -> dict:
    """Modül 1-4 testlerindeki gerçek senaryo değerleriyle örnek girdi.

    Sayılar ölçüm sonucu değil, hesap zincirini kanıtlayan Test GİRDİSİDİR.
    EGM ve iç kazanç katsayıları bilinmediği için açıkça ``None`` bırakılır.
    """
    return {
        "T_db_C": 35.0,
        "T_wb_C": 19.0,
        "z_m": 1000.0,
        "dem_kaynagi": "ornek-DEM (test girdisi; gerçek DEM değil)",
        "dem_dogruluk_m": 5.0,
        "referans_datum": "elipsoidal",
        "kapsama_katsayisi": 1.0,
        "egm96_geoid_m": None,
        "egm2008_geoid_m": None,
        "egm96_dogruluk_m": None,
        "egm2008_dogruluk_m": None,
        "karisim_ak1": {"T_db_C": 30.0, "W_kg_kg": 0.010516728, "m_da_kg_s": 0.5},
        "karisim_ak2": {"T_db_C": 15.0, "W_kg_kg": 0.006518989, "m_da_kg_s": 0.5},
        "yuk_konfig": {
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
            "kisi_sayisi": 2,
            "kisi_basina_duyulur_W": 75.0,
            "kisi_basina_gizli_W": 55.0,
            "aydinlatma_W": 100.0,
            "ekipman_duyulur_W": 200.0,
            "ekipman_gizli_W": 20.0,
        },
    }


def hesap_satiri(
    modul: str,
    ad: str,
    alan: str,
    deger,
    birim: str,
    kaynak: str,
    belirsizlik_bandi,
    durum: str = "hesaplandi",
    not_: str | None = None,
) -> dict:
    """Tek rapor satırı: kaynak/atıf ve belirsizlik bandı zorunlu anahtarlar."""
    if not isinstance(kaynak, str) or not kaynak.strip():
        raise ValueError(f"kaynak zorunludur: {kaynak!r}")
    return {
        "modul": modul,
        "ad": ad,
        "alan": alan,
        "deger": deger,
        "birim": birim,
        "kaynak": kaynak,
        "belirsizlik_bandi": belirsizlik_bandi,
        "durum": durum,
        "not": not_,
    }


def _psi_bandi(T_db_C: float, T_wb_C: float, P_kPa: float, P_bandi_kPa):
    """P belirsizliğinin psikrometrik çıktılara sayısal yayılımı.

    Merkezi fark ∂f/∂P · u_P; ``P_bandi_kPa is None`` ise yayılım yapılmaz,
    açık ``None`` döner (uydurma band üretilmez).
    """
    if P_bandi_kPa is None:
        return None
    arti = psi.psikrometrik_durum(T_db_C, T_wb_C, P_kPa + _DP_KPA)
    eksi = psi.psikrometrik_durum(T_db_C, T_wb_C, P_kPa - _DP_KPA)
    return {
        alan: abs((arti[alan] - eksi[alan]) / (2.0 * _DP_KPA)) * P_bandi_kPa
        for alan in ("W_kg_kg", "RH", "h_kJ_kg", "T_ciy_C")
    }


def birlesik_rapor(girdi: dict) -> dict:
    """Modül 1-4'ü sırayla çalıştırır, sürümlü bir rapor sözlüğü döndürür.

    Girdi kopyalanır; çağıranın sözlüğü değiştirilmez. Modül 4'ün ürettiği
    ``P_kPa`` hem Modül 1'e hem Modül 2 karışımına hem de Modül 3 yük
    konfigürasyonuna iletilir (21 Kas bulgusunun kapanışı).
    """
    g = copy.deepcopy(girdi)

    irtifa_satiri = ir.irtifa_satiri(
        g["z_m"],
        g["dem_kaynagi"],
        g["dem_dogruluk_m"],
        referans_datum=g["referans_datum"],
        kapsama_katsayisi=g["kapsama_katsayisi"],
        egm96_geoid_m=g.get("egm96_geoid_m"),
        egm2008_geoid_m=g.get("egm2008_geoid_m"),
        egm96_dogruluk_m=g.get("egm96_dogruluk_m"),
        egm2008_dogruluk_m=g.get("egm2008_dogruluk_m"),
        T_db_C=g["T_db_C"],
        T_wb_C=g["T_wb_C"],
    )
    P_kPa = irtifa_satiri["P_kPa"]
    band = irtifa_satiri["belirsizlik_bandi"]
    P_band = band["P_bandi_kPa"]
    psi_durum = irtifa_satiri["psikrometrik_durum"]
    if psi_durum is None:  # sıcaklık verilmediyse Modül 1 çağrılmaz
        psi_durum = psi.psikrometrik_durum(g["T_db_C"], g["T_wb_C"], P_kPa)
    psi_band = _psi_bandi(g["T_db_C"], g["T_wb_C"], P_kPa, P_band)

    karisim = km.karisim(g["karisim_ak1"], g["karisim_ak2"], P_kPa)
    yuk_konf = dict(g["yuk_konfig"])
    yuk_konf["P_kPa"] = P_kPa
    yuk_sonuc = yk.oda_yuku(yuk_konf)

    kaynak_psi = "ASHRAE 2017 Ch.1 (Modül 1); P Modül 4'ten"
    kaynak_ir = "ICAO Doc 7488/3; Modül 4; h≈H+N (NOAA/NGS)"
    kaynak_km = "ASHRAE 2021 Ch.1 eş.44 / Ch.18 SHR (Modül 2)"
    kaynak_yk = "ASHRAE 2021 Ch.17/18 (Modül 3); SHR Modül 2'den"
    band_yok = None
    not_band_yok = "Girdi belirsizlikleri sağlanmadı; band null, 'doğrulanamadı' (bkz. bilinmeyenler)."

    satirlar = [
        hesap_satiri("04_irtifa_datum", "irtifa_satiri", "z_m",
                     irtifa_satiri["z_m"], "m", kaynak_ir, band),
        hesap_satiri("04_irtifa_datum", "irtifa_satiri", "z_duzeltilmis_m",
                     irtifa_satiri["z_duzeltilmis_m"], "m", kaynak_ir, band,
                     not_=irtifa_satiri["datum"]["not"]),
        hesap_satiri("04_irtifa_datum", "irtifa_satiri", "P_kPa", P_kPa, "kPa",
                     kaynak_ir, band),
        hesap_satiri("04_irtifa_datum", "irtifa_satiri", "z_bandi_m",
                     band["z_bandi_m"], "m", kaynak_ir + "; RSS/en kötü durum", band),
        hesap_satiri("04_irtifa_datum", "irtifa_satiri", "P_bandi_kPa", P_band,
                     "kPa", kaynak_ir + "; dP/dz merkezi fark", band),
        hesap_satiri("01_psikrometri", "psikrometrik_durum", "P_kPa", P_kPa,
                     "kPa", kaynak_psi, band),
        hesap_satiri("01_psikrometri", "psikrometrik_durum", "W_kg_kg",
                     psi_durum["W_kg_kg"], "kg/kg", kaynak_psi,
                     psi_band["W_kg_kg"] if psi_band else None,
                     not_=None if psi_band else not_band_yok),
        hesap_satiri("01_psikrometri", "psikrometrik_durum", "RH",
                     psi_durum["RH"], "kesir (0..1)", kaynak_psi,
                     psi_band["RH"] if psi_band else None,
                     not_=None if psi_band else not_band_yok),
        hesap_satiri("01_psikrometri", "psikrometrik_durum", "h_kJ_kg",
                     psi_durum["h_kJ_kg"], "kJ/kg kuru hava", kaynak_psi,
                     psi_band["h_kJ_kg"] if psi_band else None,
                     not_=None if psi_band else not_band_yok),
        hesap_satiri("01_psikrometri", "psikrometrik_durum", "T_ciy_C",
                     psi_durum["T_ciy_C"], "°C", kaynak_psi,
                     psi_band["T_ciy_C"] if psi_band else None,
                     not_=None if psi_band else not_band_yok),
        hesap_satiri("02_karisim", "karisim", "W_kg_kg", karisim["W_kg_kg"],
                     "kg/kg", kaynak_km, band_yok, not_=not_band_yok),
        hesap_satiri("02_karisim", "karisim", "h_kJ_kg", karisim["h_kJ_kg"],
                     "kJ/kg kuru hava", kaynak_km, band_yok, not_=not_band_yok),
        hesap_satiri("02_karisim", "karisim", "RH", karisim["RH"],
                     "kesir (0..1)", kaynak_km, band_yok, not_=not_band_yok),
        hesap_satiri("02_karisim", "karisim", "T_ciy_C", karisim["T_ciy_C"],
                     "°C", kaynak_km, band_yok, not_=not_band_yok),
    ]
    for alan, birim in (
        ("iletim_W", "W"), ("gunes_W", "W"), ("infiltrasyon_W", "W"),
        ("ic_kazanc_W", "W"), ("q_sensible_W", "W"), ("q_latent_W", "W"),
        ("q_total_W", "W"), ("SHR", "birimsiz"),
    ):
        satirlar.append(
            hesap_satiri("03_yuk", "oda_yuku", alan, yuk_sonuc[alan], birim,
                         kaynak_yk, band_yok, not_=not_band_yok)
        )

    return {
        "sema_surumu": JSON_SCHEMA_VERSION,
        "olusturma_zamani_utc": datetime.now(timezone.utc).isoformat(),
        "birim_sistemi": "SI",
        "girdi_ozeti": {
            "T_db_C": g["T_db_C"],
            "T_wb_C": g["T_wb_C"],
            "z_m": g["z_m"],
            "dem_kaynagi": g["dem_kaynagi"],
            "referans_datum": g["referans_datum"],
            "kapsama_katsayisi": g["kapsama_katsayisi"],
            "P_kPa_kaynagi": "Modül 4 (IRTIFA) — sabit giriş değil",
        },
        "irtifa_satiri": irtifa_satiri,
        "psikrometrik_durum": psi_durum,
        "karisim_sonucu": karisim,
        "yuk_sonucu": yuk_sonuc,
        "hesap_satirlari": satirlar,
        "bilinmeyenler": copy.deepcopy(BILINMEYENLER),
        "kaynaklar": copy.deepcopy(KAYNAKLAR),
    }


def json_yaz(rapor: dict, yol: Path) -> Path:
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")
    return yol


def json_oku(yol: Path) -> dict:
    veri = json.loads(Path(yol).read_text(encoding="utf-8"))
    if not isinstance(veri, dict) or veri.get("sema_surumu") != JSON_SCHEMA_VERSION:
        raise ValueError(f"JSON şema sürümü beklenmedik: {veri.get('sema_surumu')!r}")
    return veri


def _excel_deger(deger):
    if deger is None:
        return "null"
    if isinstance(deger, (dict, list)):
        return json.dumps(deger, ensure_ascii=False, sort_keys=True)
    return deger


def _stil_uygula(ws, baslik_satiri: int = 1) -> None:
    """xlsx skill kuralları: stilli başlık, kenarlık, orta hizalama, genişlik."""
    ince = Side(style="thin", color="B0B0B0")
    kenarlik = Border(left=ince, right=ince, top=ince, bottom=ince)
    dolgu = PatternFill("solid", fgColor="1F4E78")
    for hucre in ws[baslik_satiri]:
        hucre.font = Font(bold=True, color="FFFFFF")
        hucre.fill = dolgu
        hucre.alignment = Alignment(horizontal="center", vertical="center")
        hucre.border = kenarlik
    for satir in ws.iter_rows(min_row=baslik_satiri + 1):
        for hucre in satir:
            hucre.alignment = Alignment(vertical="center", wrap_text=True)
            hucre.border = kenarlik
        ws.row_dimensions[satir[0].row].height = 28
    for sutun in range(1, ws.max_column + 1):
        en_uzun = max(
            (len(str(ws.cell(row=r, column=sutun).value or "")) for r in range(baslik_satiri, ws.max_row + 1)),
            default=8,
        )
        ws.column_dimensions[get_column_letter(sutun)].width = min(max(en_uzun + 2, 10), 55)
    ws.freeze_panes = f"A{baslik_satiri + 1}"
    ws.auto_filter.ref = f"A{baslik_satiri}:{get_column_letter(ws.max_column)}{ws.max_row}"


def excel_yaz(rapor: dict, yol: Path) -> Path:
    """Gerçek .xlsx dosyası üretir; türev hücreler Excel formülüdür."""
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()

    ws = wb.active
    ws.title = "Ozet"
    ws.append(["ProjeMuhendislik — Birleşik Rapor"])
    ws.merge_cells("A1:B1")
    ws["A1"].font = Font(bold=True, size=14)
    ws.append(["alan", "deger"])
    t = rapor["yuk_sonucu"]
    band = rapor["irtifa_satiri"]["belirsizlik_bandi"]
    ozet = [
        ("Şema sürümü", rapor["sema_surumu"]),
        ("Birim sistemi", rapor["birim_sistemi"]),
        ("Duyarlı yük [W]", t["q_sensible_W"]),
        ("Gizli yük [W]", t["q_latent_W"]),
        ("Toplam yük [W] (formül)", "=B5+B6"),
        ("SHR (formül)", "=B5/B7"),
        ("P_kPa (Modül 4)", rapor["irtifa_satiri"]["P_kPa"]),
        ("Belirsizlik bandı P [kPa]", _excel_deger(band["P_bandi_kPa"])),
        ("EGM veri durumu", rapor["irtifa_satiri"]["datum"]["durum"]),
    ]
    for ad, deger in ozet:
        ws.append([ad, deger])
    for hucre in ws[2]:
        hucre.font = Font(bold=True, color="FFFFFF")
        hucre.fill = PatternFill("solid", fgColor="1F4E78")
    for satir in ws.iter_rows(min_row=3):
        for hucre in satir:
            hucre.alignment = Alignment(vertical="center")
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 28

    ws = wb.create_sheet("HesapSatirlari")
    basliklar = ["modul", "ad", "alan", "deger", "birim", "kaynak", "belirsizlik_bandi", "durum", "not"]
    ws.append(basliklar)
    for s in rapor["hesap_satirlari"]:
        ws.append([
            s["modul"], s["ad"], s["alan"], _excel_deger(s["deger"]), s["birim"],
            s["kaynak"], _excel_deger(s["belirsizlik_bandi"]), s["durum"],
            _excel_deger(s["not"]),
        ])
    _stil_uygula(ws)

    ws = wb.create_sheet("Bilinmeyenler")
    ws.append(["alan", "durum", "sebep"])
    for b in rapor["bilinmeyenler"]:
        ws.append([b["alan"], b["durum"], b["sebep"]])
    _stil_uygula(ws)

    ws = wb.create_sheet("Kaynaklar")
    ws.append(["ad", "surum", "url", "kullanim"])
    for k in rapor["kaynaklar"]:
        ws.append([k["ad"], k["surum"], k["url"], k["kullanim"]])
    _stil_uygula(ws)

    wb.calculation.fullCalcOnLoad = True
    wb.save(yol)
    return yol
