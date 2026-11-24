# Formül → Kaynak Tablosu

Her satır, modüllerin kendi `KAYNAKLAR.md` dosyalarındaki eşlemeden beslenir.
"Kaynak" alanı zorunludur; boş bırakılmaz. Referans sayılar üretim kodunda
değil, yalnızca testlerde bulunur. Modül 6 arayüzünde formül/katsayı yoktur.

## Formül → kaynak tablosu

| Modül | Fonksiyon / alan | Formül / yöntem | Kaynak |
|---|---|---|---|
| 01 | `doygun_buhar_basinci_Pa` | `ln(Pws)=C1/T+C2+C3·T+C4·T²+C5·T³+C6·T⁴+C7·ln(T)`; buz/sıvı dalı, eşik 0.01 °C | ASHRAE 2017 Ch.1 eş.5/6; katsayılar [M1 KAYNAKLAR.md](../01_psikrometri/KAYNAKLAR.md) |
| 01 | `nem_orani_ilave_buhar_basinci` | `W = 0.621945·Pv/(P−Pv)` | ASHRAE 2017 Ch.1 eş.20; [M1 KAYNAKLAR.md](../01_psikrometri/KAYNAKLAR.md) |
| 01 | `nem_orani_yas_kuru` | yaş termometre denklemi, sıvı eş.33 / buz eş.35 | ASHRAE 2017 Ch.1 eş.33/35; [M1 KAYNAKLAR.md](../01_psikrometri/KAYNAKLAR.md) |
| 01 | `entalpi_kJ_kg` | `h = 1.006·T + W·(2501 + 1.86·T)` | ASHRAE 2017 Ch.1 eş.30; [M1 KAYNAKLAR.md](../01_psikrometri/KAYNAKLAR.md) |
| 01 | `bagil_nem` | `RH = Pv/Pws(T_db)` | ASHRAE eş.20 + eş.5/6; [M1 KAYNAKLAR.md](../01_psikrometri/KAYNAKLAR.md) |
| 01 | `ciy_noktasi` | `Pws(T)=Pv` ters çözümü, Newton-Raphson + analitik türev | ASHRAE eş.5/6 ters çözümü; [M1 KAYNAKLAR.md](../01_psikrometri/KAYNAKLAR.md) |
| 01 | `standart_atmosfer_basinci_kPa` | `P=P0·(1−L·z/T0)^(g·M/(R·L))` | ICAO Doc 9837 / ISA; [M1 KAYNAKLAR.md](../01_psikrometri/KAYNAKLAR.md) |
| 02 | `karisim` | `W₃=(ṁ₁W₁+ṁ₂W₂)/(ṁ₁+ṁ₂)`, `h₃=(ṁ₁h₁+ṁ₂h₂)/(ṁ₁+ṁ₂)` | ASHRAE 2021 Ch.1 eş.44; [M2 KAYNAKLAR.md](../02_karisim/KAYNAKLAR.md) |
| 02 | `karisim` (kuru termometre) | `t₃=(h₃−2501·W₃)/(1.006+1.86·W₃)` — eş.30 tersi, katsayılar Modül 1'den | ASHRAE Ch.1 eş.30; [M2 KAYNAKLAR.md](../02_karisim/KAYNAKLAR.md) |
| 02 | `isitma`, `sogutma`, `nemlendirme` | `q = h₂ − h₁` [kJ/kg kuru hava] | Enerji dengesi + ASHRAE eş.30; [M2 KAYNAKLAR.md](../02_karisim/KAYNAKLAR.md) |
| 02 | `shr`, `shr_proses` | `SHR=q_s/q_t`; `q_s=(1.006+1.86·W)·ΔT`, `q_t=Δh` | ASHRAE Ch.18 / Engineering Toolbox SHR; [M2 KAYNAKLAR.md](../02_karisim/KAYNAKLAR.md) |
| 03 | `kuru_hava_yogunlugu_kg_m3` | `ρ_da=(P−Pv)/(R_d·T)`, `R_d=287.05 J/(kg·K)` | İdeal gaz; Engineering Toolbox / Nature; [M3 KAYNAKLAR.md](../03_yuk/KAYNAKLAR.md) |
| 03 | `iletim_yuku_W` | `q=U·A·(T_dis−T_icin)` — U,A girdi | ASHRAE Ch.18; [M3 KAYNAKLAR.md](../03_yuk/KAYNAKLAR.md) |
| 03 | `pencere_gunes_yuku_W` | `q=A·SHGC·I` — IAC=1 varsayımı | ASHRAE Ch.17; [M3 KAYNAKLAR.md](../03_yuk/KAYNAKLAR.md) |
| 03 | `infiltrasyon_yuku` | `V̇=ACH·V/3600`; `ṁ_da=ρ_da·V̇`; `q_t`, `q_s`, `q_l` ayrımı | ASHRAE Ch.18/Ch.16; [M3 KAYNAKLAR.md](../03_yuk/KAYNAKLAR.md) |
| 03 | `ic_kazanclar_W`, `toplam_yuk` | iç kazanç bileşenleri; `SHR=q_s/(q_s+q_l)` Modül 2'den | ASHRAE Ch.18/Ch.4; [M3 KAYNAKLAR.md](../03_yuk/KAYNAKLAR.md) |
| 04 | `P_ISA_modul1_kPa` | Modül 1'in ISA fonksiyonu doğrudan çağrılır (katsayı tekrarı yok) | ICAO Doc 7488/3; [M4 KAYNAKLAR.md](../04_irtifa_datum/KAYNAKLAR.md) |
| 04 | `P_ISA_klasik_kPa` | `P=101325·(1−0.0065·z/288.15)^(9.80665/(287.05287·0.0065))` | arXiv:2101.10744 (ICAO Doc 7488/3); [M4 KAYNAKLAR.md](../04_irtifa_datum/KAYNAKLAR.md) |
| 04 | `P_ASHRAE_es3_kPa` | `P=101.325·(1−2.25577e−5·z)^5.2559` — yalnızca dış doğrulama | ASHRAE 2017 Ch.1 eş.3 / PsychroLib; [M4 KAYNAKLAR.md](../04_irtifa_datum/KAYNAKLAR.md) |
| 04 | `basinctan_irtifa_m` | forward fonksiyonunun ikiye bölme ile sayısal tersi | Yeni katsayı yok; [M4 KAYNAKLAR.md](../04_irtifa_datum/KAYNAKLAR.md) |
| 04 | `datum_duzeltmesi_m` | `H2008−H1996 = N1996−N2008` | NOAA/NGS `h≈H+N`; [M4 KAYNAKLAR.md](../04_irtifa_datum/KAYNAKLAR.md) |
| 04 | `irtifa_satiri` belirsizlik bandı | RSS `k·√(u_DEM²+u_96²+u_08²)` / en kötü durum `k·(u_DEM+u_96+u_08)` / veri yoksa `null` | Standart hata birleştirme; [M4 KAYNAKLAR.md](../04_irtifa_datum/KAYNAKLAR.md) |
| 05 | `birlesik_rapor` / `hesap_satirlari` | Modül 1–4 zinciri; her satırda `kaynak` ve `belirsizlik_bandi` zorunlu; şema `1.0.0` | JSON şeması + ASHRAE/ICAO kaynakları; [M5 KAYNAKLAR.md](../05_rapor/KAYNAKLAR.md) |
| 05 | `excel_yaz` | `Ozet!B7==B5+B6`, `Ozet!B8==B5/B7`, `fullCalcOnLoad=True` — hardcoded sonuç değil | xlsx skill / openpyxl; [M5 KAYNAKLAR.md](../05_rapor/KAYNAKLAR.md) |
| 06 | `hesapla` (arayüz) | **Formül portu yok**; `psi.psikrometrik_durum` ve `ir.P_ISA_modul1_kPa` çağrılır | [M6 KAYNAKLAR.md](../06_arayuz/KAYNAKLAR.md) |

## Kaynak dosyalar

[Modül 1](../01_psikrometri/KAYNAKLAR.md) ·
[Modül 2](../02_karisim/KAYNAKLAR.md) ·
[Modül 3](../03_yuk/KAYNAKLAR.md) ·
[Modül 4](../04_irtifa_datum/KAYNAKLAR.md) ·
[Modül 5](../05_rapor/KAYNAKLAR.md) ·
[Modül 6](../06_arayuz/KAYNAKLAR.md)

Dış birincil kaynaklar:
[ASHRAE Handbook Fundamentals](https://handbook.ashrae.org/),
[PsychroLib 2.5.0 kaynak kodu](https://psychrometrics.github.io/psychrolib/_modules/psychrolib.html),
[ICAO/ISA (arXiv:2101.10744)](https://arxiv.org/html/2101.10744),
[NOAA/NGS h = H + N](https://geodesy.noaa.gov/PUBS_LIB/gislis96.html).
