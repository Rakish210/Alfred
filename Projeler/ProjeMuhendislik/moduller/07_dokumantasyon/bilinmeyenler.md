# Bilinmeyenler / Doğrulanamayanlar

Bu liste Modül 1–5'in `KAYNAKLAR.md` dosyalarından ve Modül 5'in
`BILINMEYENLER` sabitinden beslenir. Buradaki hiçbir alan için sayı
üretilmez; `null` veya açıkça **doğrulanamadı** olarak taşınır. Eksik veri
gizlenmez, tahminle doldurulmaz.

| Alan | Durum | Sebep | Kaynak |
|---|---|---|---|
| EGM96/EGM2008 noktasal geoid farkı | doğrulanamadı | NGA grid/katsayı dosyaları (104/128 MB) indirilmedi; `datum_duzeltmesi_m = null` | [M4 KAYNAKLAR.md](../04_irtifa_datum/KAYNAKLAR.md) |
| Jeopotansiyel ↔ ortometrik yükseklik farkı | doğrulanamadı | ISA denklemi jeopotansiyel yük ister; DEM'in ortometrik yüksekliğinin dönüşümü nicelenemedi | [M4 KAYNAKLAR.md](../04_irtifa_datum/KAYNAKLAR.md) |
| IAC / güneş geliş açısı etkisi | doğrulanamadı | Modül 3 `IAC=1` varsayar; kaynaklı açı tablosu seçilmedi | [M3 KAYNAKLAR.md](../03_yuk/KAYNAKLAR.md) |
| İnsan (kişi başı) / ekipman iç kazanç katsayıları | doğrulanamadı | Kaynaklı ASHRAE tablo sürümü seçilmedi; kişi başı duyarlı/gizli W değerleri zorunlu kullanıcı girdisidir | [M3 KAYNAKLAR.md](../03_yuk/KAYNAKLAR.md) |
| Modül 2/3 belirsizlik yayılımı | doğrulanamadı | Karışım ve yük bileşenlerinin girdi hatalarından band üretimi tanımlı değil; band `null` | [M5 KAYNAKLAR.md](../05_rapor/KAYNAKLAR.md) |
| 21 Kas senaryo kaydı | doğrulanamadı | Orijinal senaryo kaydı yok; `T_db=35 °C / T_wb=19 °C` test girdisidir | [M1 KAYNAKLAR.md](../01_psikrometri/KAYNAKLAR.md) |
| Çatı/duvar sol-air, CLTD/CTS dinamik etkileri | doğrulanamadı | Basit `U·A·ΔT` modeli; zaman gecikmesi kapsam dışı | [M3 KAYNAKLAR.md](../03_yuk/KAYNAKLAR.md) |
| Yoğuşmalı soğutma / nem alma | doğrulanamadı | Modül 2 çiy noktası altında `ValueError` verir; kapsam dışı | [M2 KAYNAKLAR.md](../02_karisim/KAYNAKLAR.md) |
| Sahada ölçülmüş gerçek basınç | doğrulanamadı | Ölçüm verisi yok; ISA bir modeldir, ölçüm yerine geçmez | [M1 KAYNAKLAR.md](../01_psikrometri/KAYNAKLAR.md) |
| Excel formül önbelleği | doğrulanamadı | openpyxl formülü hesaplamaz; `data_only=True` okumada `null`; `fullCalcOnLoad=True` | [M5 KAYNAKLAR.md](../05_rapor/KAYNAKLAR.md) |
| Arayüzde belirsizlik bandı gösterimi | doğrulanamadı | Modül 6 uçta band taşımaz; EGM verisi olmadığında band zaten `null`'dur | [M6 KAYNAKLAR.md](../06_arayuz/KAYNAKLAR.md) |
| Ölçüm süresi / API çağrı sayısı (Modül 6–7) | doğrulanamadı | Tur başlangıcı kaydedilmedi, sayaç tutulmadı; "ölçülmedi"/"bilinmiyor" yazılır | [olcum.md](../../Progress/olcum.md) |

## Kural

- Bir alan doğrulanamadıysa **sayı üretilmez**. Model doğrulukları yalnızca
  kaynaklı girdi olarak verildiğinde band, "geniş model doğruluğu" olarak
  açıkça etiketlenir; ölçüm gibi sunulmaz.
- Testlerdeki geoid sayıları **sentetik girdidir**; gerçek EGM ölçümü değildir.
- 21 Kas için ölçülen W/h farkları (1.7792906404571736 g/kg,
  4.565837712477155 kJ/kg) aynı büyüklük sırasını gösterir; birebir eşleşme
  iddia edilmez.

## Sources

- [NGA WGS84 / EGM](https://earth-info.nga.mil/index.php?action=wgs84&dir=wgs84)
- [NASA TP-1998-206861 (EGM96)](https://ntrs.nasa.gov/citations/19980218814)
- [NOAA/NGS — h = H + N](https://geodesy.noaa.gov/PUBS_LIB/gislis96.html)
