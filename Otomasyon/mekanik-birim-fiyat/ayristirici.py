"""CSB makine tesisat birim fiyat PDF'ini koordinat tabanlı olarak JSON'a çevirir.

Satır ve kategori hiyerarşisi PDF'in koordinatları ile tablo çizgilerinden
çıkarılır. Sütun sınırları belgenin tamamındaki kelime izdüşümünden türetilir;
kategori/altkategori başlıkları birleştirilmiş hücre geometrisiyle bulunur.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pymupdf

POZ_DESENI = re.compile(r"^25\.\d{3}\.\d{4}$")
POZ_ARAMA = re.compile(r"25\.\d{3}\.\d{4}")
PARA_DESENI = re.compile(r"^\d{1,3}(?:\.\d{3})*,\d{2}$")

# Dipnot kuralı: "BFT <hedef> 'in aynı: BFT <kaynak> 'deki montajlı birim
# fiyatlar % <oran> eksiltilerek montaj bedelleri eksiltilmeden aynen uygulanır."
KURAL_DESENI = re.compile(
    r"BFT\s+(?P<hedef>25\.\d{3}\.\d{4})\s*'?\s*in\s+ayn[ıi]\s*:\s*"
    r"BFT\s+(?P<kaynak>25\.\d{3}\.\d{4})\s*'?\s*deki\s+montajl[ıi]\s+birim\s+fiyatlar\s*%\s*"
    r"(?P<oran>\d+)\s*(?P<yon>eksiltilerek|art[ıi]r[ıi]larak|artt[ıi]r[ıi]larak)"
    r"[^.]{0,200}?montaj\s+bedelleri\s+"
    r"(?P<montaj>eksiltilmeden|artt[ıi]r[ıi]lmadan|art[ıi]r[ıi]lmadan)"
    r"[^.]{0,80}?uygulan[ıi]r",
    re.I,
)


class AyristirmaHatasi(Exception):
    """PDF ayrıştırma yapılamadığında fırlatılır."""


def metin_tekle(metin: str) -> str:
    """Metindeki boşlukları tekleştirir ve baş/son boşlukları temizler."""
    return re.sub(r"\s+", " ", metin).strip()


def _buyuk_harf_orani(metin: str) -> float:
    """Metindeki harflerin büyük harf olma oranını döndürür."""
    harfler = [karakter for karakter in metin if karakter.isalpha()]
    if not harfler:
        return 0.0
    return sum(1 for karakter in harfler if karakter.isupper()) / len(harfler)


def _bolum_adayi(metin: str, ayarlar: dict[str, Any]) -> bool:
    """Satırın bölüm başlığı adayı olup olmadığını döndürür."""
    esikler = ayarlar["esikler"]
    return (
        len(metin.strip()) >= 4
        and _buyuk_harf_orani(metin) > esikler["buyuk_harf_orani"]
    )


def _para_ayristir(ham: str | None) -> float | None:
    """``1.382,19`` biçimindeki para metnini float'a çevirir."""
    if not ham:
        return None
    temiz = ham.strip()
    if PARA_DESENI.fullmatch(temiz):
        return float(temiz.replace(".", "").replace(",", "."))
    if re.fullmatch(r"\d+,\d{2}", temiz):
        return float(temiz.replace(",", "."))
    return None


def _sayfa_govdesi(
    sayfa: pymupdf.Page, ayarlar: dict[str, Any]
) -> tuple[list[tuple[Any, ...]], float] | None:
    """Sayfanın başlık üstü ve altbilgi dışı kelimelerini döndürür."""
    kelimeler = sayfa.get_text("words")
    poz_y = None
    for kelime in kelimeler:
        if kelime[4] == "Poz":
            poz_y = kelime[1]
            break
    if poz_y is None:
        return None
    esikler = ayarlar["esikler"]
    govde = [
        kelime
        for kelime in kelimeler
        if kelime[1] > poz_y + esikler["govde_ust_tolerans"]
        and kelime[3] < esikler["govde_alt_sinir"]
    ]
    return govde, poz_y


def _sutun_sinirlari(belge: pymupdf.Document, ayarlar: dict[str, Any]) -> list[float]:
    """Belgedeki tüm gövde kelimelerinden beş sütunun x sınırlarını türetir."""
    tolerans = ayarlar["esikler"]["sutun_birlestirme_tolerans"]
    araliklar: list[tuple[float, float]] = []
    for sayfa in belge:
        govde = _sayfa_govdesi(sayfa, ayarlar)
        if govde is None:
            continue
        araliklar.extend((kelime[0], kelime[2]) for kelime in govde[0])

    araliklar.sort()
    birlesik: list[tuple[float, float]] = []
    for bas, son in araliklar:
        if birlesik and bas <= birlesik[-1][1] + tolerans:
            birlesik[-1] = (birlesik[-1][0], max(birlesik[-1][1], son))
        else:
            birlesik.append((bas, son))

    if len(birlesik) != 5:
        raise AyristirmaHatasi(
            f"Beklenen 5 sütun bulunamadı; {len(birlesik)} kelime kümesi var"
        )
    return [
        (birlesik[i][1] + birlesik[i + 1][0]) / 2 for i in range(len(birlesik) - 1)
    ]


def _sutun_indeksi(x: float, sinirlar: list[float]) -> int:
    """Bir kelimenin x koordinatına göre sütun indeksini döndürür."""
    for indeks, sinir in enumerate(sinirlar):
        if x < sinir:
            return indeks
    return len(sinirlar)


def _satirlari_grupla(
    kelimeler: list[tuple[Any, ...]], tolerans: float
) -> list[dict[str, Any]]:
    """Aynı y hizasındaki kelimeleri satır nesnelerine gruplar."""
    satirlar: list[dict[str, Any]] = []
    for kelime in sorted(kelimeler, key=lambda k: (k[1], k[0])):
        for satir in satirlar:
            if abs(satir["y"] - kelime[1]) <= tolerans:
                satir["kelimeler"].append(kelime)
                break
        else:
            satirlar.append({"y": kelime[1], "kelimeler": [kelime]})

    for satir in satirlar:
        satir["kelimeler"].sort(key=lambda k: k[0])
        satir["metin"] = " ".join(k[4] for k in satir["kelimeler"])
        satir["x0"] = min(k[0] for k in satir["kelimeler"])
        satir["x1"] = max(k[2] for k in satir["kelimeler"])
    return satirlar


def _aralik_birlesik_uzunluk(araliklar: list[tuple[float, float]]) -> float:
    """Örtüşen x/y aralıklarının toplam birleşik uzunluğunu döndürür."""
    toplam = 0.0
    son: list[float] | None = None
    for bas, bitis in sorted(araliklar):
        if son is None:
            son = [bas, bitis]
        elif bas <= son[1] + 0.3:
            son[1] = max(son[1], bitis)
        else:
            toplam += son[1] - son[0]
            son = [bas, bitis]
    if son is not None:
        toplam += son[1] - son[0]
    return toplam


def _tablo_baslik_araliklari(
    sayfa: pymupdf.Page, sinirlar: list[float]
) -> list[tuple[int, float, float]]:
    """Tabloda dikey hücre çizgileri kaldırılmış başlık satırlarını bulur.

    PDF'teki bölüm ve alt bölüm satırları, poz/tanım/birim/fiyat sütunlarını
    ayıran dikey çizgiler olmadan tek hücre olarak çizilir. Bu yapısal özellik,
    başlık metninin büyük/küçük harf durumundan bağımsız olarak yakalanır.
    """
    yataylar: list[tuple[float, float, float]] = []
    dikeyler: list[tuple[float, float, float]] = []
    try:
        cizimler = sayfa.get_drawings()
    except (RuntimeError, ValueError):
        return []

    for cizim in cizimler:
        for oge in cizim.get("items", []):
            if oge[0] != "re":
                continue
            dikdortgen = oge[1]
            if dikdortgen.height <= 1.2 and dikdortgen.width >= 20:
                yataylar.append(
                    ((dikdortgen.y0 + dikdortgen.y1) / 2,
                     dikdortgen.x0, dikdortgen.x1)
                )
            if dikdortgen.width <= 1.2 and dikdortgen.height >= 5:
                dikeyler.append(
                    ((dikdortgen.x0 + dikdortgen.x1) / 2,
                     dikdortgen.y0, dikdortgen.y1)
                )

    if not yataylar or not dikeyler:
        return []

    # Sütun sınırlarına yakın çizgiler, tanım hücresinin iki yanı dâhil olmak
    # üzere dört iç ayırıcıyı verir. Bazı PDF çizimlerinde çizgi merkezi ile
    # metinden türetilen sınır arasında birkaç punto fark olabilir.
    x_kumeleri: list[list[float]] = []
    for x, _, _ in sorted(dikeyler):
        if not x_kumeleri or x - x_kumeleri[-1][0] > 1.5:
            x_kumeleri.append([x, 1.0])
        else:
            adet = x_kumeleri[-1][1]
            x_kumeleri[-1][0] = (x_kumeleri[-1][0] * adet + x) / (adet + 1)
            x_kumeleri[-1][1] = adet + 1
    x_merkezleri = [x[0] for x in x_kumeleri]
    ayiricilar: list[float] = []
    for sinir in sinirlar:
        aday = min(x_merkezleri, key=lambda x: abs(x - sinir))
        if abs(aday - sinir) <= 12 and all(abs(aday - x) > 2 for x in ayiricilar):
            ayiricilar.append(aday)
    ayiricilar.sort()
    if len(ayiricilar) < 3:
        return []

    # Yatay çizgiler hücre bazında ayrı dikdörtgenler olabilir. Aynı y'deki
    # parçalar birleştirilip gerçek tablo sınırı oldukları doğrulanır.
    y_kumeleri: list[list[float]] = []
    for y, _, _ in sorted(yataylar):
        if not y_kumeleri or y - y_kumeleri[-1][0] > 0.8:
            y_kumeleri.append([y, 1.0])
        else:
            adet = y_kumeleri[-1][1]
            y_kumeleri[-1][0] = (y_kumeleri[-1][0] * adet + y) / (adet + 1)
            y_kumeleri[-1][1] = adet + 1
    y_merkezleri = [y[0] for y in y_kumeleri]

    tablo_sol = min(ayiricilar) - 55
    tablo_sag = max(ayiricilar) + 55
    def dikey_kapsama(x: float, ust: float, alt: float) -> float:
        parcalar = [
            (max(bas, ust), min(bitis, alt))
            for merkez, bas, bitis in dikeyler
            if abs(merkez - x) <= 1.5 and bitis > ust and bas < alt
        ]
        return _aralik_birlesik_uzunluk(parcalar) / max(alt - ust, 0.1)

    def yatay_kapsama(y: float) -> float:
        parcalar = [
            (max(x0, tablo_sol), min(x1, tablo_sag))
            for yy, x0, x1 in yataylar
            if abs(yy - y) <= 0.8 and x1 > tablo_sol and x0 < tablo_sag
        ]
        return _aralik_birlesik_uzunluk(parcalar)

    uygun_y = [y for y in y_merkezleri if yatay_kapsama(y) >= 250]
    araliklar: list[tuple[int, float, float]] = []
    for ust, alt in zip(uygun_y, uygun_y[1:]):
        yukseklik = alt - ust
        if yukseklik < 8 or yukseklik > 60:
            continue
        kapsama = [dikey_kapsama(x, ust, alt) for x in ayiricilar]
        # En az üç iç ayırıcının satır boyunca kesilmiş olması, hücrenin
        # kategori/altkategori başlığı gibi birleştirildiğini gösterir.
        kesik_ayirici = sum(deger < 0.15 for deger in kapsama)
        if kesik_ayirici >= max(3, len(ayiricilar) - 1):
            araliklar.append((len(araliklar), ust, alt))
    return araliklar


def _baslik_turu(metin: str, ayarlar: dict[str, Any]) -> str:
    """Başlığı büyük harfli ana kategori veya alt kategori olarak sınıflandırır."""
    # Kategori başlıklarında açıklayıcı parantez içi (örn. İzole hariç) küçük
    # harfli olabileceğinden, büyük harf oranı ana başlık metninde hesaplanır.
    ana_metin = re.sub(r"\([^)]*\)", " ", metin)
    if _bolum_adayi(ana_metin, ayarlar):
        return "kategori"
    return "altkategori"


def _satirlari_siniflandir(
    satirlar: list[dict[str, Any]],
    poz_ys: list[float],
    ayarlar: dict[str, Any],
    baslik_araliklari: list[tuple[int, float, float]] | None = None,
    sinirlar: list[float] | None = None,
) -> None:
    """Satırları kategori/altkategori başlığı, poz yakını ve devam olarak işler."""
    esikler = ayarlar["esikler"]
    baslik_araliklari = baslik_araliklari or []
    tanim_merkezi = (
        (sinirlar[0] + sinirlar[1]) / 2
        if sinirlar is not None and len(sinirlar) >= 2
        else None
    )
    for satir in satirlar:
        satir["poz_yakin"] = any(
            abs(satir["y"] - y) <= esikler["poz_yakin_tolerans"] for y in poz_ys
        )
        satir["baslik"] = False
        satir["baslik_id"] = None
        if satir["poz_yakin"] or tanim_merkezi is None:
            continue
        satir_merkezi = (satir["x0"] + satir["x1"]) / 2
        for baslik_id, ust, alt in baslik_araliklari:
            if (
                ust - 1 <= satir["y"] <= alt + 1
                and abs(satir_merkezi - tanim_merkezi) <= 32
            ):
                satir["baslik"] = True
                satir["baslik_id"] = baslik_id
                break

    # Çizgi geometrisi bulunmayan PDF sayfaları için eski bölüm sezgiseli
    # korunur. Geometrisi olan sayfalarda gövde metnini yanlışlıkla başlık
    # saymamak için yalnızca birleştirilmiş hücre satırları esas alınır.
    if not baslik_araliklari:
        for satir in satirlar:
            satir["baslik"] = (
                _bolum_adayi(satir["metin"], ayarlar) and not satir["poz_yakin"]
            )
        for indeks, satir in enumerate(satirlar):
            if not satir["baslik"] or indeks == 0:
                continue
            onceki = satirlar[indeks - 1]
            devam = (
                satir["y"] - onceki["y"] <= esikler.get(
                    "bolum_devam_tolerans", esikler.get("satir_devam_tolerans", 12)
                )
                and not onceki["baslik"]
                and not onceki["poz_yakin"]
            )
            if devam:
                satir["baslik"] = False


def _baslik_gruplari(
    satirlar: list[dict[str, Any]], ayarlar: dict[str, Any]
) -> list[dict[str, Any]]:
    """Aynı birleştirilmiş tablo satırındaki metinleri tek başlık yapar."""
    gruplar: list[dict[str, Any]] = []
    satir_id_gruplari: dict[int, dict[str, Any]] = {}
    tolerans = ayarlar["esikler"].get("bolum_birlestirme_tolerans", 12)

    for satir in satirlar:
        if not satir.get("baslik"):
            continue
        satir_id = satir.get("baslik_id")
        if satir_id is not None:
            grup = satir_id_gruplari.get(satir_id)
            if grup is None:
                grup = {
                    "y": satir["y"],
                    "metin": satir["metin"],
                    "tur": _baslik_turu(satir["metin"], ayarlar),
                    "baslik_id": satir_id,
                }
                satir_id_gruplari[satir_id] = grup
                gruplar.append(grup)
            else:
                grup["metin"] = metin_tekle(grup["metin"] + " " + satir["metin"])
                grup["tur"] = _baslik_turu(grup["metin"], ayarlar)
            continue

        # Geometrik çizgilerin olmadığı sayfalarda eski sezgisel kategori
        # başlıklarının ardışık satırları aynı başlık altında birleştirilir.
        if (
            gruplar
            and gruplar[-1].get("baslik_id") is None
            and satir["y"] - gruplar[-1]["y"] <= tolerans
        ):
            gruplar[-1]["metin"] = metin_tekle(
                gruplar[-1]["metin"] + " " + satir["metin"]
            )
        else:
            gruplar.append(
                {
                    "y": satir["y"],
                    "metin": satir["metin"],
                    "tur": "kategori",
                    "baslik_id": None,
                }
            )

    return sorted(gruplar, key=lambda grup: grup["y"])


def _en_yakin_kelime(
    govde: list[tuple[Any, ...]],
    sinirlar: list[float],
    sutun: int,
    y: float,
    tolerans: float,
) -> str:
    """Verilen sütunda y koordinatına en yakın kelimeyi döndürür."""
    adaylar = [
        kelime
        for kelime in govde
        if _sutun_indeksi(kelime[0], sinirlar) == sutun
        and abs(kelime[1] - y) <= tolerans
    ]
    if not adaylar:
        return ""
    adaylar.sort(key=lambda kelime: abs(kelime[1] - y))
    return adaylar[0][4]


def _kayit_nesneleri(
    pozlar: list[tuple[float, str]],
) -> list[dict[str, Any]]:
    """Poz listesinden boş kayıt nesneleri üretir."""
    return [{"y": y, "poz": poz, "satirlar": []} for y, poz in pozlar]


def _satirlari_kayda_ata(
    kayitlar: list[dict[str, Any]],
    satirlar: list[dict[str, Any]],
    ayarlar: dict[str, Any],
) -> None:
    """Tanım satırlarını dikey yakınlığa göre kayıtlara bağlar."""
    esikler = ayarlar["esikler"]
    kullanilan: set[int] = set()

    for kayit in kayitlar:
        for indeks, satir in enumerate(satirlar):
            if satir.get("baslik"):
                continue
            if abs(satir["y"] - kayit["y"]) <= esikler["satir_ilk_tolerans"]:
                kayit["satirlar"].append((indeks, satir))
                kullanilan.add(indeks)

    for kayit in kayitlar:
        if not kayit["satirlar"]:
            continue
        son_y = max(satir["y"] for _, satir in kayit["satirlar"])
        while True:
            sonraki = _sonraki_satir(satirlar, kullanilan, son_y)
            if sonraki is None:
                break
            indeks, satir = sonraki
            if satir["y"] - son_y > esikler["satir_devam_tolerans"]:
                break
            if _baska_kayda_yakin(satir["y"], kayitlar, kayit, esikler):
                break
            kayit["satirlar"].append((indeks, satir))
            kullanilan.add(indeks)
            son_y = satir["y"]


def _sonraki_satir(
    satirlar: list[dict[str, Any]],
    kullanilan: set[int],
    son_y: float,
) -> tuple[int, dict[str, Any]] | None:
    """Kullanılmamış, başlık olmayan ve son y'den aşağıdaki ilk satırı bulur."""
    sonraki: tuple[int, dict[str, Any]] | None = None
    for indeks, satir in enumerate(satirlar):
        if indeks in kullanilan or satir.get("baslik") or satir["y"] <= son_y:
            continue
        if sonraki is None or satir["y"] < sonraki[1]["y"]:
            sonraki = (indeks, satir)
    return sonraki


def _baska_kayda_yakin(
    y: float,
    kayitlar: list[dict[str, Any]],
    kayit: dict[str, Any],
    esikler: dict[str, Any],
) -> bool:
    """Satırın başka bir kaydın ilk satır bölgesine girip girmediğini söyler."""
    return any(
        abs(y - diger["y"]) <= esikler["satir_ilk_tolerans"]
        for diger in kayitlar
        if diger is not kayit
    )


def _tanim_birlestir(kayit: dict[str, Any]) -> str:
    """Kayda bağlı tanım satırlarını tek metne dönüştürür."""
    parcalar = [
        satir["metin"]
        for _, satir in sorted(kayit["satirlar"], key=lambda ikili: ikili[1]["y"])
    ]
    return metin_tekle(" ".join(parcalar))


def _suphe_listesi(birim_fiyat: float | None) -> list[str]:
    """Fiyatı okunamayan kayıtları işaretler."""
    if birim_fiyat is None or birim_fiyat < 1:
        return ["fiyat_okunamadi"]
    return []


def _kayit_sozlugu(
    kayit: dict[str, Any],
    kategori: str,
    altkategori: str,
    govde: list[tuple[Any, ...]],
    sinirlar: list[float],
    ayarlar: dict[str, Any],
) -> dict[str, Any]:
    """Bir kayıt nesnesini JSON kaydına dönüştürür."""
    tolerans = ayarlar["esikler"]["fiyat_y_tolerans"]
    tanim = _tanim_birlestir(kayit)
    birim = _en_yakin_kelime(govde, sinirlar, 2, kayit["y"], tolerans)
    fiyat_ham = _en_yakin_kelime(govde, sinirlar, 3, kayit["y"], tolerans)
    montaj_ham = _en_yakin_kelime(govde, sinirlar, 4, kayit["y"], tolerans)
    birim_fiyat = _para_ayristir(fiyat_ham)
    montaj_bedeli = _para_ayristir(montaj_ham)
    bolum_anahtari = _bolum_anahtari(kayit["poz"])
    bolum = ayarlar.get("bolumler", {}).get(bolum_anahtari, bolum_anahtari)
    return {
        "poz": kayit["poz"],
        "bolum": bolum,
        "kategori": kategori,
        "altkategori": altkategori,
        "tanim": tanim,
        "birim": birim,
        "birim_fiyat": birim_fiyat,
        "montaj_bedeli": montaj_bedeli,
        "ham": {"birim_fiyat": fiyat_ham, "montaj_bedeli": montaj_ham},
        "supheli": _suphe_listesi(birim_fiyat),
    }


def _bolum_anahtari(poz: str) -> str:
    """Pozun yüz bloğunu (``25.255.2005`` -> ``25.2``) döndürür.

    Bölüm, poz numarasının yüzler basamağına göre belirlenir: 25.1xx, 25.2xx,
    ... 25.7xx olmak üzere yedi ana blok vardır. Blok adı ``ayarlar.json``
    içindeki ``bolumler`` eşlemesinden bir kez okunur; her kayda tekrar
    yazılmaz, böylece aylar arası kaymaz.
    """
    parcalar = str(poz).split(".")
    if len(parcalar) < 2 or not parcalar[1]:
        return ""
    return f"{parcalar[0]}.{parcalar[1][0]}"


def _sayfa_isle(
    sayfa: pymupdf.Page,
    sinirlar: list[float],
    ayarlar: dict[str, Any],
    mevcut_kategori: str,
    mevcut_altkategori: str,
) -> tuple[list[dict[str, Any]], str, str]:
    """Sayfayı işleyip kayıtları ve güncel kategori hiyerarşisini döndürür."""
    govde_bilgi = _sayfa_govdesi(sayfa, ayarlar)
    if govde_bilgi is None:
        return [], mevcut_kategori, mevcut_altkategori
    govde, _ = govde_bilgi

    pozlar = sorted(
        (kelime[1], kelime[4])
        for kelime in govde
        if POZ_DESENI.match(kelime[4]) and _sutun_indeksi(kelime[0], sinirlar) == 0
    )
    tanim_kelimeleri = [
        kelime for kelime in govde if _sutun_indeksi(kelime[0], sinirlar) == 1
    ]
    satirlar = _satirlari_grupla(tanim_kelimeleri, ayarlar["esikler"]["satir_y_tolerans"])
    baslik_araliklari = _tablo_baslik_araliklari(sayfa, sinirlar)
    _satirlari_siniflandir(
        satirlar, [poz[0] for poz in pozlar], ayarlar, baslik_araliklari, sinirlar
    )
    gruplar = _baslik_gruplari(satirlar, ayarlar)

    kayitlar = _kayit_nesneleri(pozlar)
    _satirlari_kayda_ata(kayitlar, satirlar, ayarlar)

    olaylar: list[tuple[float, int, str, Any]] = [
        (grup["y"], 0, "baslik", grup) for grup in gruplar
    ]
    olaylar.extend((kayit["y"], 1, "kayit", kayit) for kayit in kayitlar)
    olaylar.sort(key=lambda olay: (olay[0], olay[1]))

    sonuclar: list[dict[str, Any]] = []
    for _, _, tur, nesne in olaylar:
        if tur == "baslik":
            if nesne["tur"] == "kategori":
                mevcut_kategori = nesne["metin"]
                mevcut_altkategori = ""
            else:
                mevcut_altkategori = nesne["metin"]
            continue
        sonuclar.append(
            _kayit_sozlugu(
                nesne, mevcut_kategori, mevcut_altkategori, govde, sinirlar, ayarlar
            )
        )
    return sonuclar, mevcut_kategori, mevcut_altkategori


def _kural_oneki(tam_metin: str, baslangic: int) -> str:
    """Kural eşleşmesinden önceki açıklama cümlesini çıkarır."""
    onceki = tam_metin[max(0, baslangic - 400) : baslangic]
    parcalar = re.split(r"\d{1,3}(?:\.\d{3})*,\d{2}\s+", onceki)
    aday = parcalar[-1] if parcalar else ""
    aday = re.sub(r"^(?:\d[\d.,]*\s+)+", "", aday)
    return metin_tekle(aday)


def _turetilmis_kurallari_bul(tam_metin: str) -> list[dict[str, Any]]:
    """PDF metnindeki türetilmiş poz kurallarını bulur."""
    metin = metin_tekle(tam_metin)
    kurallar: list[dict[str, Any]] = []
    for eslesme in KURAL_DESENI.finditer(metin):
        kurallar.append(
            {
                "hedef": eslesme.group("hedef"),
                "kaynak": eslesme.group("kaynak"),
                "oran": int(eslesme.group("oran")),
                "yon": eslesme.group("yon").casefold(),
                "aciklama": _kural_oneki(metin, eslesme.start()),
                "metin": metin_tekle(eslesme.group(0)),
            }
        )
    return kurallar


def _turetilmis_kayitlar(
    kayitlar: list[dict[str, Any]],
    kurallar: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    """Türetilmiş poz kurallarını mevcut kayıtlara uygular."""
    mevcut = {kayit["poz"] for kayit in kayitlar}
    uretilen: list[dict[str, Any]] = []
    uyarilar: list[str] = []

    for kural in kurallar:
        hedef = kural["hedef"]
        kaynak = kural["kaynak"]
        if not (hedef.endswith("00") and kaynak.endswith("00")):
            uyarilar.append(
                f"Türetilmiş poz kuralı atlandı (taban '00' ile bitmiyor): {kural['metin'][:120]}"
            )
            continue
        kaynak_son = int(kaynak[-4:])
        hedef_son = int(hedef[-4:])
        faktor = (
            1 - kural["oran"] / 100
            if "eksilt" in kural["yon"]
            else 1 + kural["oran"] / 100
        )
        kaynak_kayitlar = [
            kayit
            for kayit in kayitlar
            if kayit["poz"][:7] == kaynak[:7]
            and kaynak_son < int(kayit["poz"][-4:]) < kaynak_son + 100
        ]
        if not kaynak_kayitlar:
            uyarilar.append(
                f"Türetilmiş poz kuralı uygulanamadı, kaynak seri boş: {kaynak}"
            )
            continue
        for kayit in kaynak_kayitlar:
            yeni_son = hedef_son + (int(kayit["poz"][-4:]) - kaynak_son)
            if yeni_son > 9999:
                continue
            yeni_poz = f"{hedef[:7]}{yeni_son:04d}"
            if yeni_poz in mevcut:
                continue
            yeni = {
                "poz": yeni_poz,
                "bolum": kayit["bolum"],
                "kategori": kayit["kategori"],
                "altkategori": kayit["altkategori"],
                "tanim": metin_tekle(f"{kural['aciklama']} {kayit['tanim']}"),
                "birim": kayit["birim"],
                "birim_fiyat": (
                    round(kayit["birim_fiyat"] * faktor, 2)
                    if kayit["birim_fiyat"] is not None
                    else None
                ),
                "montaj_bedeli": kayit["montaj_bedeli"],
                "ham": {
                    "birim_fiyat": kayit["ham"]["birim_fiyat"],
                    "montaj_bedeli": kayit["ham"]["montaj_bedeli"],
                },
                "supheli": list(kayit.get("supheli", [])),
                "turetilmis": True,
                "kaynak_poz": kayit["poz"],
                "kural": kural["metin"],
            }
            uretilen.append(yeni)
            mevcut.add(yeni_poz)
    return uretilen, uyarilar


def ayristir(pdf_yolu: Path, ayarlar: dict[str, Any]) -> dict[str, Any]:
    """PDF'i ayrıştırıp kayıt listesini ve ayrıştırma uyarılarını döndürür."""
    belge = pymupdf.open(pdf_yolu)
    try:
        sinirlar = _sutun_sinirlari(belge, ayarlar)
        kayitlar: list[dict[str, Any]] = []
        kategori = ""
        altkategori = ""
        for sayfa in belge:
            sayfa_kayitlari, kategori, altkategori = _sayfa_isle(
                sayfa, sinirlar, ayarlar, kategori, altkategori
            )
            kayitlar.extend(sayfa_kayitlari)
        tam_metin = "\n".join(sayfa.get_text() for sayfa in belge)
    finally:
        belge.close()

    kurallar = _turetilmis_kurallari_bul(tam_metin)
    turetilmis, uyarilar = _turetilmis_kayitlar(kayitlar, kurallar)
    if not kurallar:
        uyarilar.append("Türetilmiş poz kuralı PDF metninde bulunamadı")
    kayitlar.extend(turetilmis)

    eslenmemis = sorted(
        {
            anahtar
            for kayit in kayitlar
            for anahtar in [_bolum_anahtari(kayit["poz"])]
            if kayit["bolum"] == anahtar
        }
    )
    if eslenmemis:
        uyarilar.append(
            "Bölüm adı eşlenmemiş poz blokları: " + ", ".join(eslenmemis)
        )

    return {
        "kayitlar": kayitlar,
        "turetilmis_sayisi": len(turetilmis),
        "kurallar": kurallar,
        "uyarilar": uyarilar,
    }


def _bft_baglaminda(metin: str, poz: str) -> bool:
    """Pozun tüm geçişleri BFT referansı bağlamındaysa True döndürür."""
    for eslesme in POZ_ARAMA.finditer(metin):
        if eslesme.group(0) != poz:
            continue
        pencere = metin[max(0, eslesme.start() - 80) : eslesme.end() + 80]
        if "BFT" not in pencere.upper():
            return False
    return True


def dogrula(
    kayitlar: list[dict[str, Any]],
    pdf_yolu: Path,
    ayarlar: dict[str, Any],
) -> dict[str, Any]:
    """Ayrıştırma sonucunu PDF ham metniyle karşılaştırıp ölçümleri döndürür."""
    esikler = ayarlar["esikler"]
    belge = pymupdf.open(pdf_yolu)
    try:
        metin = metin_tekle("\n".join(sayfa.get_text() for sayfa in belge))
    finally:
        belge.close()

    temel = [kayit for kayit in kayitlar if not kayit.get("turetilmis")]
    turetilmis = [kayit for kayit in kayitlar if kayit.get("turetilmis")]
    tablo_pozlar = {kayit["poz"] for kayit in temel}
    ham_pozlar = set(POZ_ARAMA.findall(metin))
    satir_benzersiz = len(tablo_pozlar)
    satir_fark = satir_benzersiz - len(temel)
    ham_fark = len(ham_pozlar) - len(temel)
    gercek_eksik = sorted(
        poz
        for poz in ham_pozlar - tablo_pozlar
        if not _bft_baglaminda(metin, poz)
    )

    bos_fiyat = sum(1 for kayit in kayitlar if kayit["birim_fiyat"] is None)
    fiyat_okunamadi = sum(
        1 for kayit in kayitlar if "fiyat_okunamadi" in kayit.get("supheli", [])
    )
    dusuk_fiyat = sum(
        1
        for kayit in kayitlar
        if kayit["birim_fiyat"] is not None
        and kayit["birim_fiyat"] < esikler["dusuk_fiyat_esik"]
    )
    kategori_sayisi = len({kayit["kategori"] for kayit in kayitlar if kayit["kategori"]})
    altkategori_sayisi = len(
        {kayit["altkategori"] for kayit in kayitlar if kayit["altkategori"]}
    )
    bolum_sayisi = len({kayit["bolum"] for kayit in kayitlar if kayit["bolum"]})
    # Eski bolum_min/bolum_max eşikleri farklı bir sınıflandırmaya aitti;
    # yeni kategori sayımı ancak yeni şema eşikleri tanımlanmışsa denetlenir.
    kategori_min = esikler.get("kategori_min")
    kategori_max = esikler.get("kategori_max")

    uyarilar: list[str] = []
    if satir_fark > 0:
        uyarilar.append(
            f"Tablo satırı farkı: {satir_benzersiz} benzersiz poz, "
            f"{len(temel)} temel kayıt"
        )
    if gercek_eksik:
        ornek = ", ".join(gercek_eksik[:5])
        uyarilar.append(
            f"Tabloda bulunmayan {len(gercek_eksik)} gerçek poz var: {ornek}"
        )
    if bos_fiyat > 0:
        uyarilar.append(f"Birim fiyatı boş kayıt: {bos_fiyat}")
    if fiyat_okunamadi > 0:
        uyarilar.append(f"Fiyatı okunamayan kayıt: {fiyat_okunamadi}")
    if (
        kategori_min is not None
        and kategori_max is not None
        and not kategori_min <= kategori_sayisi <= kategori_max
    ):
        uyarilar.append(
            f"Kategori sayısı beklenen aralıkta değil: {kategori_sayisi} "
            f"({kategori_min}-{kategori_max})"
        )

    eksik_pozlar = satir_fark
    basarili = (
        eksik_pozlar + len(gercek_eksik) <= esikler["eksik_hata"]
        and len(kayitlar) >= esikler["min_poz"]
    )
    return {
        "basarili": basarili,
        "ham_benzersiz": len(ham_pozlar),
        "ham_fark": ham_fark,
        "satir_benzersiz": satir_benzersiz,
        "json_temel": len(temel),
        "json_turetilmis": len(turetilmis),
        "json_toplam": len(kayitlar),
        "eksik_pozlar": eksik_pozlar,
        "satir_fark": satir_fark,
        "gercek_eksik": gercek_eksik,
        "bos_fiyat": bos_fiyat,
        "fiyat_okunamadi": fiyat_okunamadi,
        "dusuk_fiyat": dusuk_fiyat,
        "kategori_sayisi": kategori_sayisi,
        "altkategori_sayisi": altkategori_sayisi,
        "bolum_sayisi": bolum_sayisi,
        "uyarilar": uyarilar,
    }
