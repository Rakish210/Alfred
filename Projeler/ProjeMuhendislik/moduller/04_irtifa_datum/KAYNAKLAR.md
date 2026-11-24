# Modül 4 — Kaynaklar, formül eşlemesi ve ölçülen sınırlar

## 1. Formül → kaynak tablosu

| `irtifa.py` fonksiyonu | Formül / yöntem | Kaynak |
|---|---|---|
| `P_ISA_modul1_kPa` | `P = P0·(1 − L·z/T0)^(g·M/(R·L))` | Modül 1'in `standart_atmosfer_basinci_kPa` fonksiyonu doğrudan çağrılır; katsayılar burada tekrar yazılmaz. ICAO Doc 7488/3 / ISA.[5][7] |
| `P_ISA_klasik_kPa` | `P = 101325·(1 − 0.0065·z/288.15)^(9.80665/(287.05287·0.0065))` | g₀=9.80665, p₀=101325, T₀=288.15, gradyan −6.5·10⁻³, R=287.05287: arXiv:2101.10744 (ICAO Doc 7488/3 atfı).[5] |
| `P_ASHRAE_es3_kPa` | `P = 101.325·(1 − 2.25577e−5·z)^5.2559` [kPa] | ASHRAE 2017 Ch.1 eş.3; yuvarlatılmış katsayılar PsychroLib 2.5.0 kaynak kodundan okundu. Yalnızca dış doğrulama içindir.[9] |
| `basinctan_irtifa_m` | Seçilen forward fonksiyonunun ikiye bölme ile sayısal tersi | Yeni katsayı YOK; Modül 1 ile sapma riskini ortadan kaldırmak için forward fonksiyonun kendisi kullanılır. |
| `datum_duzeltmesi_m` | `H2008 − H1996 = N1996 − N2008` | NOAA/NGS: `h ≈ H + N`.[8] |
| `irtifa_satiri` belirsizlik bandı | Noktasal: `k·√(u_DEM²+u_96²+u_08²)`; veri yoksa model doğruluklarıyla `k·(u_DEM+u_96+u_08)`; hiçbiri yoksa `null` | RSS ve en kötü durum toplamı standart hata birleştirme yöntemleridir; katsayı üretilmez, tüm `u` değerleri çağıranın kaynaklı girdisidir. |
| `dP/dz` | Merkezi fark, adım 1e−3 m | Yöntem sabiti; Modül 1 forward fonksiyonundan türetilir. |

## 2. Dış doğrulama — gerçek sayılar

### 2.1 Üç bağımsız ISA uygulamasının karşılaştırması (her sayı gerçek komutla üretildi)

| yükseklik | Modül 1 (molar sabitler) | Klasik ISA (R=287.05287)[5] | ISA tablosu[11] | ASHRAE eş.3 / PsychroLib[9] |
|---|---|---|---|---|
| 0 m | 101325.0000 Pa | 101325.0000 Pa | 101325.0 Pa | 101325.0000 Pa |
| 1000 m | 89874.751718 Pa | 89874.562916 Pa | 89874.5687 Pa | 89874.519416 Pa |
| 5000 m | 54020.483407 Pa | 54019.888188 Pa | 54019.9064 Pa | 54019.750715 Pa |
| 11000 m | 22632.634393 Pa | 22632.040095 Pa | — | — |

Kaynak tablo `https://conyso.com/isa-standard-atmosphere.csv` adresinden `curl` ile indirildi (4593 bayt), gerçek satırlar: `0,288.15,15.0,101325.0,...`, `1000,281.65,8.5,89874.5687,...`, `5000,255.65,-17.45,54019.9064,...`. Springer "The Standard Atmosphere" Appendix A önizlemesi de aynı değerleri verir (89874.57 / 54019.91).[7]

**Ölçülen fark:** Modül 1 − klasik ISA = **+0.188801 Pa** (1000 m), **+0.5952 Pa** (5000 m). Sebep: Modül 1 molar sabitlerden `R_özkütle = 287.057899 J/(kg·K)` ve üs `5.25578774` üretir; klasik ISA `R = 287.05287` ve üs `5.25587981` kullanır. **Modül 1 değiştirilmedi** (API/sabit koruma kuralı); fark `ISA_farki_kPa` ile açıkça raporlanır.

Oracle açıkken test: `33 passed, 23 subtests passed in 0.03s`; oracle yokken: `31 passed, 2 skipped, 17 subtests passed in 0.03s`. Canlı oracle PsychroLib `GetStandardAtmPressure` = ASHRAE 2017 Ch.1 eş.3.[9]

### 2.2 EGM96 / EGM2008

- EGM96, NASA GSFC + NIMA ortak modeli, derece 360; jeoid undülasyonları "better than one meter" (yoğun ve güvenilir yer çekimi verisi olmayan alanlar hariç).[2]
- EGM2008, derece/order 2159 + 2190'a kadar ek katsayılar; yüksek kaliteli yer çekimi verisi olan alanlarda bağımsız GPS/nivelman değerleriyle fark **±5..10 cm**; EGM96'ya göre çözünürlükte 6 kat, doğrulukta 3–6 kat iyileşme.[3]
- NGA her iki modelin katsayı dosyalarını ve enterpolasyon gridlerini yayımlar; **noktasal geoid değeri bu depoda yok**.[10]
- Datum dönüşümü `h ≈ H + N` bağıntısıyla yapılır.[8]

**Uygulanan "veri yok" yaklaşımı:**
1. Noktasal `egm96_geoid_m` ve `egm2008_geoid_m` gelmezse `datum_duzeltmesi_m = null`, `datum.durum = "veri_yok"` döner; geoid farkı uydurulmaz.
2. Yalnızca kaynaklı model doğrulukları gelirse band, korelasyon varsayımı yapmadan **en kötü durum toplamı** ile genişletilir (`genis_model_dogrulugu`). Bu bir ölçüm değil, model sınırıdır; `not` alanında açıkça yazılır.
3. Hiçbiri gelmezse `z_bandi_m` ve `P_bandi_kPa` **`null`** kalır; "veri yok, band nicelenemedi" mesajı taşınır. Sessiz dar band üretilmez.
4. Testlerdeki geoid sayıları **sentetik girdidir** ve gerçek EGM ölçümü olarak sunulmaz.

## 3. Satır sözleşmesi

Her satırda zorunlu alanlar: `z_m`, `P_kPa`, `dem_kaynagi`, `belirsizlik_bandi`.
Eksik `dem_kaynağı`/`dem_dogruluk_m`/`referans_datum`/`kapsama_katsayisi` → hata; eksik EGM/sıcaklık verisi → açık `null`.

## 4. Bilinmeyenler / sınırlar

- **EGM katsayıları ve noktasal geoid değerleri doğrulanamadı:** Model katsayı dosyaları (104 MB / 128 MB gridler) indirilmedi; bu yüzden hiçbir gerçek EGM96/EGM2008 farkı hesaplanmadı. Kullanıcı kaynaklı grid değeri girdiğinde modül farkı hesaplar.
- **Jeopotansiyel ↔ ortometrik yükseklik farkı nicelenemedi:** ISA denklemi jeopotansiyel yükseklik kullanır; DEM'den gelen ortometrik yüksekliğin jeopotansiyel karşılığı bu modülde üretilmedi. Satır `not` alanında açıkça belirtilir.
- **21 Kas senaryosu:** Kayıtlı senaryo olmadığı için Modül 1'deki T_db=35/T_wb=19 seçildi. 1000 m'de düzeltilmemiş basınçla W ve h farkı gerçekten **1.7792906404571736 g/kg** ve **4.565837712477155 kJ/kg** ölçüldü; "~1.75 / ~4.46" ile aynı büyüklüktedir, birebir eşleşme iddia edilmez.
- **Gerçek ölçüm basıncı:** Sahada barometre okuması varsa `P_kPa` doğrudan Modül 1'e verilmelidir; ISA modeli hava durumu etkisini içermez.

## Sources

[1] https://earth-info.nga.mil/index.php?action=wgs84&dir=wgs84
[2] https://ntrs.nasa.gov/citations/19980218814
    > "The model was used to compute geoid undulations accurate to better than one meter (with the exception of areas void of dense and accurate surface gravity data) and realize WGS84 as a true three-dimensional reference system."
[3] https://ecco-group.org/publications-more.htm?id=1425
    > "Over EGM96, EGM2008 represents improvement by a factor of six in resolution, and by factors of three to six in accuracy, depending on gravitational quantity and geographic area."
[4] https://geodesy.noaa.gov/library/pdfs/NOAA_TM_NOS_NGS_0059.pdf
[5] https://arxiv.org/html/2101.10744
    > "standard acceleration of free fall | 9.80665"
[6] https://vdatum.noaa.gov/docs/datums.html
[7] http://www.link.springer.com/content/pdf/bbm:978-981-16-9085-3/1
[8] https://geodesy.noaa.gov/PUBS_LIB/gislis96.html
    > "_h_ = _H_ \\+ _N_ ."
[9] https://psychrometrics.github.io/psychrolib/_modules/psychrolib.html
[10] https://earth-info.nga.mil/?action=wgs84&dir=wgs
[11] https://conyso.com/isa-standard-atmosphere.csv (curl ile indirildi, 4593 bayt)
