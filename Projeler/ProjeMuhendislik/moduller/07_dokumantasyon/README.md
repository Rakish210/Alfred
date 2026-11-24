# ProjeMuhendislik — README

Hesaplama aracıdır; veri üretme aracı değildir. Tüm formüller Python
modüllerindedir, referans değerler yalnızca testlerde ve kaynaklıdır.
Ücretli model kullanılmaz. Git işlemleri Alfred'e aittir.

## Hızlı başlangıç — ilk adım

1. **`py mvp.py` → arayüz otomatik açılır** (Linux/macOS: `python3 mvp.py`).
   Tarayıcı `http://127.0.0.1:8765` adresine yönlendirilir; kapatmak için
   terminalde **Ctrl+C** tuşlarına basın. Hiçbir parametre veya `Help`
   adımı gerekmez — varsayılan davranış arayüzdür.
2. Arayüzde `P_kPa` zorunludur. `z_m` (irtifa) girerseniz basınç Modül 4 ile
   üretilir ve kaynağı ekranda gösterilir.

İkincil seçenekler (yalnızca arayüz gerektirmeyen işler için):

- `py mvp.py --selftest` — 5 modül zinciri + gerçek JSON/XLSX/HTML raporu.
- `py mvp.py --ornek` — 21 Kas senaryosu + belirsizlik bandı + doğrulanamadılar.
- `py mvp.py --help` — tüm seçenekler. **İlk adım değildir**; varsayılan zaten arayüzdür.

## Kurulum

- Python 3.11+ yeterlidir (bu ortamda doğrulanan sürüm: **3.14.9**).
- Çekirdek modüller (Modül 1–4) ve arayüz sunucusu **yalnızca standart
  kütüphane** kullanır; ek kurulum gerekmez.
- Modül 5 (rapor) için `openpyxl` gereklidir; bu ortamda **3.1.5** zaten
  kuruluydu, kurulum yapılmadı (PEP 668 hatası alınmadı).
  `python3 -c "import openpyxl; print(openpyxl.__version__)"`
- Harici ağ erişimi gerekmez. İsteğe bağlı dış doğrulama oracle'ı
  PsychroLib 2.5.0, `/opt/data/cache/scratch/psy_lib` altındadır; kurulu
  olmadığında ilgili testler `skip` olur, sabit referanslı testler çalışır.

```bash
cd /opt/data/Alfredx/Projeler/ProjeMuhendislik
```

## Tek komutla test

```bash
python3 -m pytest -q moduller/*/test_*.py
```

Dış oracle'ı açıkça dahil etmek için:

```bash
PYTHONPATH=/opt/data/cache/scratch/psy_lib python3 -m pytest -q moduller/*/test_*.py
```

Son regresyon (gerçek çıktı — Modül 1–5 doğrulaması, bu tur öncesi taban):

| komut | sonuç |
|---|---|
| `python3 -m pytest -q moduller/*/test_*.py` | `111 passed, 8 skipped, 20 subtests passed in 0.61s` |
| `PYTHONPATH=... python3 -m pytest -q moduller/*/test_*.py` | `119 passed, 39 subtests passed in 0.59s` |

Modül 6 tek başına `11 passed in 0.75s` (gerçek HTTP sunucusu + urllib
istekleri), Modül 7 tek başına `14 passed in 0.02s`. Bu tur sonunda **tüm
modüllerle** gerçek çıktı:

| komut | sonuç |
|---|---|
| `python3 -m pytest -q moduller/*/test_*.py` | `136 passed, 8 skipped, 20 subtests passed in 1.21s` |
| `PYTHONPATH=/opt/data/cache/scratch/psy_lib python3 -m pytest -q moduller/*/test_*.py` | `144 passed, 39 subtests passed in 1.31s` |
| `python3 -m py_compile mvp.py moduller/*/*.py` | temiz (exit 0) |

## CLI kullanımı (mvp.py)

```bash
python3 mvp.py                       # VARSAYILAN: arayüz + otomatik tarayıcı (8765)
python3 mvp.py --selftest            # ikincil: 5 modül zinciri + gerçek JSON/XLSX/HTML raporu
python3 mvp.py --ornek               # ikincil: 21 Kas senaryosu + belirsizlik bandı
python3 mvp.py --serve --port 8765   # arayüz, tarayıcı açmadan
python3 mvp.py --serve --port 8765 --host 127.0.0.1
python3 mvp.py --help                # tüm seçenekler (ilk adım DEĞİL)
```

Argümansız çağrı artık help göstermez: doğrudan sunucuyu bağlar, tarayıcıyı
açar ve konsola `ARAYUZ: http://127.0.0.1:8765 — kapatmak icin Ctrl+C`
mesajını basar. Başsız ortamda tarayıcı açılamazsa sunucu yine çalışır.

Arayüz açıldıktan sonra `http://127.0.0.1:8765/` adresine gitin (tarayıcı
zaten açılır). `P_kPa`
zorunludur; `z_m` (irtifa) girerseniz basınç Modül 4 ile üretilir ve kaynağı
ekranda gösterilir.

## Modüller

| dizin | iş |
|---|---|
| [`01_psikrometri`](../01_psikrometri/KAYNAKLAR.md) | W, RH, h, çiy noktası; `P_kPa` zorunlu |
| [`02_karisim`](../02_karisim/KAYNAKLAR.md) | adyabatik karışım, prosesler, SHR |
| [`03_yuk`](../03_yuk/KAYNAKLAR.md) | iletim, güneş, infiltrasyon, iç kazanç |
| [`04_irtifa_datum`](../04_irtifa_datum/KAYNAKLAR.md) | ISA basınç, datum, belirsizlik bandı |
| [`05_rapor`](../05_rapor/KAYNAKLAR.md) | sürümlü JSON + stilli XLSX (formüller hardcoded değil) |
| [`06_arayuz`](../06_arayuz/KAYNAKLAR.md) | stdlib HTTP sunucu + bağımlılıksız HTML/SVG |
| [`07_dokumantasyon`](./formul_kaynak_tablosu.md) | bu belgeler ve doğrulama testi |

Formül → kaynak eşlemesi: [`formul_kaynak_tablosu.md`](./formul_kaynak_tablosu.md).
Doğrulanamayan alanlar: [`bilinmeyenler.md`](./bilinmeyenler.md).

## Sınırlar

- `P_kPa` hiçbir fonksiyonda/arayüzde varsayılan almaz.
- EGM96/EGM2008 noktasal grid'i, jeopotansiyel↔ortometrik dönüşüm, IAC/güneş
  açısı, kişi/ekipman katsayıları ve Modül 2/3 belirsizlik yayılımı
  **doğrulanamadı**; sayı üretilmez, `null` / "doğrulanamadı" taşınır.
- İstemcide formül portu yoktur: hesap tek kaynak olarak Python modüllerindedir.
- Excel formüllerinin önbellek değeri `null`'dur (openpyxl formülü hesaplamaz;
  `fullCalcOnLoad=True`).
- 21 Kas senaryosu kayıtlı olmadığı için T_db=35 °C / T_wb=19 °C test girdisidir,
  ölçüm sonucu değildir.

## Doğrulama

Son turun gerçek komut çıktıları, ölçüm satırları ve regresyon sayıları
[`Progress/olcum.md`](../../Progress/olcum.md) dosyasındadır. Düzeltme ve
geliştirme önerileri: [`Progress/gelistirme_onerileri.md`](../../Progress/gelistirme_onerileri.md).

## Sources

- [Python http.server](https://docs.python.org/3/library/http.server.html)
- [pytest](https://docs.pytest.org/)
- [openpyxl](https://openpyxl.readthedocs.io/en/stable)
