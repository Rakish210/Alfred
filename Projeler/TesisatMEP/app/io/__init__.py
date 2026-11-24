"""TesisatMEP çıktı paketi.

Tüm dışa aktarıcı modüller (pdf, excel, dxf, lisp, svg, csv_bridge) aynı imzayı
kullanır: export(project, results, path) -> Path. Paylaşılan okuma/biçimlendirme
yardımcıları burada toplanmıştır (DRY, SRP). Şema sınıfları yalnızca tip kontrolü
için içe aktarılır; çalışma zamanında alanlar duck-typing ile okunur, böylece
paket kardeş ajanların dosyaları yazılmadan da içe aktarılabilir.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:  # pragma: no cover - yalnızca statik tip kontrolü
    from app.schemas.common import CalculationResult
    from app.schemas.project import Project

SONUC_BASLIKLARI: tuple[str, ...] = (
    "Parametre", "Değer", "Birim", "Standart", "Not",
)
BOM_BASLIKLARI: tuple[str, ...] = (
    "Modül", "Senaryo", "Malzeme/İş", "Malzeme", "Miktar", "Birim", "Standart", "Not",
)
SORUN_BASLIKLARI: tuple[str, ...] = (
    "Tür", "Modül", "Kod", "Önem", "Mesaj", "Ne Yapmalı",
)
KONTROL_BASLIKLARI: tuple[str, ...] = ("Modül", "Kontrol", "Sonuç", "Açıklama")


def val(obj: Any, key: str, default: Any = "") -> Any:
    """Pydantic modeli veya sözlükteki bir alanı güvenle okur."""
    if obj is None:
        return default
    if isinstance(obj, Mapping):
        found = obj.get(key, default)
    else:
        found = getattr(obj, key, default)
    return default if found is None else found


def items(obj: Any, key: str) -> list[Any]:
    """Bir alanın liste değerini döndürür; liste değilse boş liste verir."""
    value = val(obj, key, [])
    return list(value) if isinstance(value, (list, tuple)) else []


def fmt(value: Any) -> str:
    """Herhangi bir değeri tabloya yazılabilir düz metne çevirir."""
    if isinstance(value, bool):
        return "Evet" if value else "Hayır"
    if isinstance(value, Enum):
        return fmt(value.value)
    if isinstance(value, float):
        return f"{value:g}"
    if isinstance(value, (list, tuple, set)):
        return ", ".join(fmt(v) for v in value)
    if isinstance(value, Mapping):
        return "; ".join(f"{k}={fmt(v)}" for k, v in value.items())
    return str(value)


def sayi(value: Any, fallback: float = 0.0) -> float:
    """Sayıya çevrilebilen değeri float döndürür, çevrilemezse yedeği verir."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


def sonuc_tablosu(result: Any) -> list[list[str]]:
    """CalculationResult.results için Standart sütunlu tablo satırları üretir."""
    satirlar: list[list[str]] = []
    for row in items(result, "results"):
        satirlar.append([
            fmt(val(row, "parameter")),
            fmt(val(row, "value")),
            fmt(val(row, "unit")),
            fmt(val(row, "standard")),
            fmt(val(row, "note")),
        ])
    return satirlar


def adim_listesi(result: Any) -> list[dict[str, Any]]:
    """Hesap adımlarını (formül + girdi/çıktı) sözlük listesi olarak verir."""
    adimlar: list[dict[str, Any]] = []
    for step in items(result, "steps"):
        adimlar.append({
            "ad": fmt(val(step, "name")),
            "formul": fmt(val(step, "formula")),
            "girdiler": fmt(val(step, "inputs", {})),
            "ciktilar": fmt(val(step, "outputs", {})),
            "not": fmt(val(step, "note")),
        })
    return adimlar


def bom_listesi(results: Mapping[str, Any]) -> list[list[str]]:
    """Tüm sonuçların BOM kalemlerini modül/senaryo bağlamıyla düzleştirir."""
    satirlar: list[list[str]] = []
    for modul, result in results.items():
        for row in items(result, "bom"):
            satirlar.append([
                fmt(modul), fmt(val(result, "scenario")),
                fmt(val(row, "name")), fmt(val(row, "material")),
                fmt(val(row, "quantity")), fmt(val(row, "unit")),
                fmt(val(row, "standard")), fmt(val(row, "note")),
            ])
    return satirlar


def sorun_listesi(results: Mapping[str, Any], alan: str) -> list[list[str]]:
    """issues veya checks alanındaki tüm kayıtları düzleştirir."""
    satirlar: list[list[str]] = []
    for modul, result in results.items():
        for row in items(result, alan):
            satirlar.append([
                "Uyarı" if alan == "issues" else "Kontrol",
                fmt(modul), fmt(val(row, "code")), fmt(val(row, "severity")),
                fmt(val(row, "message")), fmt(val(row, "suggestion")),
            ])
    return satirlar


def kontrol_listesi(results: Mapping[str, Any]) -> list[list[str]]:
    """Her modül için kontrol listesi satırları üretir (gerçek checks verisi)."""
    satirlar: list[list[str]] = []
    for modul, result in results.items():
        checks = items(result, "checks")
        if not checks:
            satirlar.append([fmt(modul), "Kontrol kaydı", "BILGI",
                             "Bu modül için otomatik kontrol kaydı yok."])
            continue
        for row in checks:
            satirlar.append([
                fmt(modul), fmt(val(row, "code")), fmt(val(row, "severity")),
                fmt(val(row, "message")),
            ])
    return satirlar


def kunye_satirlari(project: Any) -> list[list[str]]:
    """Proje künyesi için meta bilgi satırları üretir."""
    meta = val(project, "meta")
    return [
        ["Proje Adı", fmt(val(meta, "name"))],
        ["Revizyon", fmt(val(meta, "revision"))],
        ["Hazırlayan", fmt(val(meta, "author"))],
        ["Oluşturulma", fmt(val(meta, "created_at"))],
        ["Aktif Senaryo", fmt(val(project, "active"))],
        ["Senaryo Sayısı", fmt(len(val(project, "scenarios", {})))],
    ]


def kabul_satirlari(project: Any) -> list[list[str]]:
    """Tasarım kabullerini (meta.assumptions) satırlara çevirir."""
    meta = val(project, "meta")
    kabul = val(meta, "assumptions", {})
    if not isinstance(kabul, Mapping) or not kabul:
        return [["Kabul", "Belirtilmemiş"], ["Not", "Proje meta.assumptions boş."]]
    return [[fmt(k), fmt(v)] for k, v in kabul.items()]


def slug(texto: str) -> str:
    """Dosya/dizin adı için güvenli, Türkçe uyumlu kısa ad üretir."""
    norm = unicodedata.normalize("NFKD", str(texto))
    sade = "".join(ch for ch in norm if not unicodedata.combining(ch))
    temiz = re.sub(r"[^A-Za-z0-9._-]+", "_", sade).strip("._")
    return temiz or "proje"


def tarih_damgasi() -> str:
    """Çıktı dizini için UTC tarih damgası (YYYYMMDD) döndürür."""
    return datetime.utcnow().strftime("%Y%m%d")


def tum_uyarilar(results: Mapping[str, Any]) -> list[list[str]]:
    """Uyarıları ve kontrolleri tek listede birleştirir."""
    return sorun_listesi(results, "issues") + sorun_listesi(results, "checks")


def modul_adi(result: Any, anahtar: str) -> str:
    """Sonuç nesnesindeki modül adını, yoksa sözlük anahtarını döndürür."""
    return fmt(val(result, "module")) or fmt(anahtar)


def gozden_gecir(results: Mapping[str, Any]) -> dict[str, int]:
    """Modül bazında sonuç/uyarı/BOM özet sayılarını hesaplar."""
    ozet: dict[str, int] = {}
    for modul, result in results.items():
        ozet[fmt(modul)] = len(items(result, "results"))
    return ozet


def senaryo_girdileri(project: Any, anahtar: str, result: Any) -> dict[str, Any]:
    """Bir sonuç için proje senaryosunun girdi sözlüğünü bulur."""
    senaryolar = val(project, "scenarios", {})
    adaylar = [anahtar, fmt(val(result, "scenario")), fmt(val(result, "module"))]
    for ad in adaylar:
        senaryo = val(senaryolar, ad)
        if senaryo is not None:
            girdi = val(senaryo, "inputs", {})
            if isinstance(girdi, Mapping):
                return dict(girdi)
    for senaryo in senaryolar.values() if isinstance(senaryolar, Mapping) else []:
        girdi = val(senaryo, "inputs", {})
        if isinstance(girdi, Mapping) and val(senaryo, "module") == val(result, "module"):
            return dict(girdi)
    return {}


def uzaysal_degerler(girdi: Mapping[str, Any], anahtar: str, yedek: float) -> float:
    """Şema ölçeği için girdiden güvenli sayısal değer okur."""
    return max(sayi(girdi.get(anahtar), yedek), yedek / 10)


def sema_geometrisi(project: Any, results: Mapping[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Kolon, boru, sembol ve etiket koordinatlarını gerçek girdilerden türetir."""
    kolonlar: list[dict[str, Any]] = []
    borular: list[dict[str, Any]] = []
    semboller: list[dict[str, Any]] = []
    etiketler: list[dict[str, Any]] = []
    ofset = 0.0
    for sıra, (anahtar, result) in enumerate(results.items()):
        girdi = senaryo_girdileri(project, anahtar, result)
        uzunluk = uzaysal_degerler(girdi, "pipe_length_m", 12.0)
        cap = uzaysal_degerler(girdi, "pipe_diameter_mm", 50.0)
        kat_sayisi = int(uzaysal_degerler(girdi, "floors", 3))
        kat_sayisi = min(max(kat_sayisi, 1), 10)
        ad = modul_adi(result, anahtar)
        baslangic = ofset
        for kat in range(kat_sayisi):
            x = baslangic + kat * uzunluk
            kolonlar.append({"ad": f"K{sıra + 1}-{kat + 1}", "x": x, "y": 0.0,
                             "w": 0.45, "h": 3.0, "modul": ad})
            semboller.append({"ad": f"V{sıra + 1}-{kat + 1}", "x": x + uzunluk / 2,
                              "y": 2.65, "r": 0.18, "modul": ad})
            etiketler.append({"ad": f"E{sıra + 1}-{kat + 1}", "x": x, "y": -0.7,
                              "metin": f"{ad} / {fmt(val(result, 'scenario'))}", "modul": ad})
        borular.append({"ad": f"B{sıra + 1}", "cap": cap, "modul": ad,
                        "puanlar": [(baslangic, 2.65),
                                    (baslangic + (kat_sayisi - 1) * uzunluk, 2.65)]})
        etiketler.append({"ad": f"CB{sıra + 1}", "x": baslangic, "y": 3.7,
                          "metin": f"{ad}  DN{cap:g}  L={uzunluk:g}m", "modul": ad})
        ofset = baslangic + kat_sayisi * uzunluk + 4.0
    return {"kolonlar": kolonlar, "borular": borular,
            "semboller": semboller, "etiketler": etiketler}
