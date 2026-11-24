# Modül 1 — Kaynaklar ve formül eşlemesi

## 1. Birincil kaynak

PsychroLib 2.5.0 kaynak kodu, fonksiyonlarının çoğunun 2017 ASHRAE Handbook - Fundamentals formüllerini uyguladığını açıkça belirtir.[1] Kodumuzdaki katsayılar ve eşikler bu kaynak dosyadan okunmuştur; kütüphane çalışma zamanı bağımlılığı değil, yalnızca test oracle'ıdır.[1]

Doymuş buhar basıncı için ASHRAE eş. 5 (buz) ve eş. 6 (sıvı) katsayıları, eşik olarak donma noktası değil suyun üçlü noktası (0.01 °C) kullanılacak şekilde alınmıştır; aksi halde çiy noktası ters çözümü donma noktası civarında yakınsamaz.[1] Çiy noktası, ASHRAE'nin daha az isabetli eş. 37/38 regresyonları yerine ln(Pws) üzerinde Newton-Raphson ile ters çözülmüştür.[1]

ICAO standard atmosfer basınç ilişkisi (1013.25 hPa, 0.0065 K/m, 288.15 K ve 5.25588 üssü), Vaisala'nın ICAO Doc 9837 (2. baskı, 2011) tabanlı QNH hesaplayışıyla doğrulanmıştır.[7] Kodda üs, `g*M/(R*L)` ile 5.25578774... olarak hesaplanır; 5.25588 yuvarlamasıyla 1000 m'de fark 1 Pa'dan küçüktür.

## 2. Formül → kaynak tablosu

| `psikrometri.py` fonksiyonu | ASHRAE 2017 Ch.1 | Not |
|---|---|---|
| `doygun_buhar_basinci_Pa` | eş. 5 (buz), eş. 6 (sıvı) | Katsayılar PsychroLib 2.5.0 kaynak kodundan[1] |
| `nem_orani_ilave_buhar_basinci` | eş. 20 | W = 0.621945·Pv/(P−Pv) |
| `buhar_basinci_ilave_nem_orani` | eş. 20 (ters çözüm) | Pv = P·W/(0.621945+W) |
| `nem_orani_yas_kuru` | eş. 33 (sıvı), eş. 35 (buz) | 2501/2.326/1.006/1.86/4.186 ve 2830/0.24/2.1 katsayıları[1] |
| `entalpi_kJ_kg` | eş. 30 | h = 1.006·T + W·(2501 + 1.86·T) |
| `bagil_nem` | eş. 20 + eş. 5/6 | RH = Pv/Pws(Tdb), kesir 0..1 |
| `ciy_noktasi` | eş. 5/6 ters çözümü | Newton-Raphson, analitik türev[1] |
| `standart_atmosfer_basinci_kPa` | ICAO Doc 9837 / ISA | Troposfer; DEM/datum değil[7] |

Yaş termometre formülünün SI katsayıları bir ders notunda da aynı biçimde verilmiştir (2501−2.326·Twb, 1.006, 1.86, 4.186). Bu belge birincil kaynak değil, çapraz okuma içindir.

## 3. Referans değerlerin üretimi (uydurma değil)

Test dosyasındaki `REF` sözlüğü aşağıdaki gerçek komutla üretilmiştir:

```
PYTHONPATH=/opt/data/cache/scratch/psy_lib python3 -c "import psychrolib as p; p.SetUnitSystem(p.SI); ..."
```

Örnek çıktı (komutun kendisi bu turda çalıştırıldı):

```
deniz      P=101325.000 W=0.010516728 RH=0.396807555 h=57.069170865 Tdp=14.811527886
1000m      P= 89874.752 W=0.012424476 RH=0.414562887 h=61.946899902 Tdp=15.492016800
-5/-8      P=101325.000 W=0.000841184 RH=0.340641612 h=-2.934020837 Tdp=-17.030227961
saturation P=101325.000 W=0.014695052 RH=1.000000000 h=57.418980097 Tdp=20.000000000
```

Bu değerler yalnızca `test_psikrometri.py` içinde sabittir; üretim kodu hiçbir sayısal sonuç içermez.

## 4. Bilinmeyenler / kapsam dışı

- 21 Kas bulgusunun ("~1.75 g/kg, ~4.46 kJ/kg") hangi kuru/yaş termometre senaryosunda alındığı kayıtlı değil. Bu modülde T_db=35 °C, T_wb=19 °C senaryosu seçildi ve gerçek fark **1.779 g/kg / 4.566 kJ/kg** hesaplandı. Aynı büyüklük sırası doğrulandı; birebir eşleşme iddia edilmiyor.
- EGM2008/EGM96 farkı, `dem_kaynağı` ve `belirsizlik_bandi` Modül 4 kapsamındadır; burada üretilmedi.
- `standart_atmosfer_basinci_kPa` gerçek ölçüm basıncı değil, standart atmosfer modelidir. Sahada ölçülmüş basınç varsa doğrudan `P_kPa` olarak verilmelidir.
- PsychroLib test oracle'ı bu ortamda `/opt/data/cache/scratch/psy_lib` altındadır; kurulu olmadığında çapraz kontrol testi `skip` olur, sabit referanslı testler çalışmaya devam eder.

## Diğer erişilen bağlantılar (birincil formül kaynağı olarak kullanılmadı)

- https://github.com/psychrometrics/psychrolib
- https://www.built-envi.com/wp-content/uploads/cae331_513_lecture11_psychrometric-equations.pdf
- https://www.built-envi.com/wp-content/uploads/cae331_513_lecture12_psychrometric-equations.pdf
- https://doi.org/10.21105/joss.01137
- https://cran.r-project.org/web/packages/psychrolib/psychrolib.pdf
- https://tech.alpsalpine.com/cms.media/product_appnote_hsppad143c_bd23d96451.pdf

## Sources

[1] https://psychrometrics.github.io/psychrolib/_modules/psychrolib.html
    > "Most of the functions are an implementation of the formulae found in the 2017 ASHRAE Handbook - Fundamentals, in both International System (SI), and Imperial (IP) units."
[7] https://docs.vaisala.com/r/M212407EN-Y/en-US/GUID-CB90D90D-35BA-4CF2-ADAD-A4FAC9800BBC/GUID-FBAC10C6-3600-4046-8A37-8277A73E25C8/GUID-A01C5EDC-C764-4761-ABC4-8BBB5C351CB2
    > "QNH, the pressure reduced to mean sea level according to ICAO standard atmosphere, is calculated with the following formulas:"
