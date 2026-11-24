# Modül 5 — Kaynaklar, şema ve doğrulama kanıtı

## 1. Bağımlılık durumu (gerçek komut çıktısı)

```
Python 3.14.9
pytest 9.1.1
python3 -c "import openpyxl; print(openpyxl.__version__)"  ->  3.1.5
```

**openpyxl zaten kuruluydu; kurulum yapılmadı, PEP 668 ile karşılaşılmadı,
`--break-system-packages` veya venv gereği doğmadı.** Excel üretimi doğrudan
openpyxl ile yapılır; `xlsx` skill'inin `scripts/xlsx_read.py` aracı geri
okuma doğrulamasında kullanıldı (skill'in openpyxl tabanlı akışı izlendi).[13]

## 2. Şema ve dosya biçimi

- JSON şema sürümü `1.0.0` (`JSON_SCHEMA_VERSION`); her raporda `sema_surumu`,
  `olusturma_zamani_utc`, `birim_sistemi`, `girdi_ozeti`, `irtifa_satiri`,
  `psikrometrik_durum`, `karisim_sonucu`, `yuk_sonucu`, `hesap_satirlari`,
  `bilinmeyenler`, `kaynaklar` alanları vardır.[12]
- JSON `ensure_ascii=False, indent=2, encoding="utf-8"` ile yazılır; Türkçe
  karakterler korunur. `json_oku` sürümü doğrular, beklenmedik sürüm `ValueError`.
- Her hesap satırında zorunlu anahtarlar: `modul`, `ad`, `alan`, `deger`,
  `birim`, `kaynak`, `belirsizlik_bandi`, `durum`, `not`. Kaynak boşsa hata.
- Bilinmeyen sayısal alanlar `null`, bilinmeyen durumlar `"doğrulanamadı"`
  olarak taşınır; tahminle doldurulmaz.

## 3. Excel (xlsx skill kuralları)

Sayfalar: `Ozet`, `HesapSatirlari`, `Bilinmeyenler`, `Kaynaklar`.
Başlık satırı dolgulu/kalın, tüm hücrelerde orta dikey hizalama ve kenarlık,
veri satırları 28 px, sütun genişlikleri içeriğe göre, `freeze_panes="A2"`,
`auto_filter` başlık aralığında.

**Formüller hardcoded sonuç değildir:** `Ozet!B7 = =B5+B6` (toplam yük),
`Ozet!B8 = =B5/B7` (SHR), `fullCalcOnLoad=True`. openpyxl formülü
hesaplamadığından bu hücrelerin önbellek değeri `null` kalır; skill kuralı
gereği `data_only=True` ile okunduğunda `None` beklenir.[13]

### Gerçek üretim/okuma çıktısı

```
JSON: /opt/data/cache/scratch/rapor_ornek.json 15507 bayt
XLSX: /opt/data/cache/scratch/rapor_ornek.xlsx 10505 bayt
satır sayısı: 22
SHR: 0.8849749380529194
P_kPa: 89.87475171767913
```

`xlsx_read.py --sheets` çıktısı: `Ozet A1:B11`, `HesapSatirlari A1:I23`
(freeze `A2`, filter `A1:I23`), `Bilinmeyenler A1:C7`, `Kaynaklar A1:D6`.
`xlsx_read.py --formulas` çıktısı: B7 `=B5+B6` (cached null), B8 `=B5/B7`
(cached null).

## 4. Modüller arası veri akışı (21 Kas bulgusunun kapanışı)

`ornek_girdi()` Modül 1-3 testlerindeki gerçek senaryo değerlerini kullanır
(sayılar TEST GİRDİSİDİR, ölçüm sonucu değildir). `birlesik_rapor`:

1. Modül 4 `irtifa_satiri` → `P_kPa = 89.87475171767913` kPa (1000 m).
2. Bu `P_kPa` Modül 1 psikrometriye, Modül 2 karışıma ve Modül 3
   `yuk_konfig["P_kPa"]` alanına **aynı değerle** iletilir (testler eşitliği kanıtlar).
3. Modül 3 toplam yük ve SHR'i Modül 2'nin `shr` fonksiyonuyla üretir;
   rapor SHR değeri `0.8849749380529194`.
4. Deniz seviyesi basıncı kullanılsaydı W ve h eksik çıkardı (Modül 4'te
   ölçülen fark 1.7792906404571736 g/kg ve 4.565837712477155 kJ/kg).

## 5. Dış doğrulama

- Oracle açık (PsychroLib 2.5.0 `GetHumRatioFromTWetBulb`): **25 passed in 0.52s**.
- Oracle yok: **24 passed, 1 skipped in 0.50s**.
- Gerçek dosya üretimi ve geri okuma: JSON `json.loads` + `json_oku`,
  xlsx `openpyxl.load_workbook(data_only=True/False)` ve skill `xlsx_read.py`.
  "Dosya yazıldı, exit code 0" tek başına kanıt sayılmadı.

## 6. Bilinmeyenler / sınırlar

- EGM96/EGM2008 noktasal geoid farkı, jeopotansiyel↔ortometrik dönüşüm,
  IAC/güneş açısı, kişi/ekipman katsayıları ve Modül 2/3 belirsizlik
  yayılımı `bilinmeyenler` listesinde açıkça `"doğrulanamadı"` ile kayıtlı.
- Bu listedeki hiçbir alan için sayı üretilmedi.
- Excel formüllerinin önbellek değeri yok; LibreOffice ile recalc yapılmadı
  (`soffice` bu ortamda doğrulanmadı). Hesap sonuçları JSON'da sayısal olarak
  mevcuttur ve testlerle doğrulanır.

## Sources

[1] https://earth-info.nga.mil/index.php?action=wgs84&dir=wgs84
[2] https://ntrs.nasa.gov/citations/19980218814
[3] https://ecco-group.org/publications-more.htm?id=1425
[4] https://geodesy.noaa.gov/library/pdfs/NOAA_TM_NOS_NGS_0059.pdf
[5] https://arxiv.org/html/2101.10744
[6] https://vdatum.noaa.gov/docs/datums.html
[7] http://www.link.springer.com/content/pdf/bbm:978-981-16-9085-3/1
[8] https://geodesy.noaa.gov/PUBS_LIB/gislis96.html
[9] https://psychrometrics.github.io/psychrolib/_modules/psychrolib.html
[10] https://earth-info.nga.mil/?action=wgs84&dir=wgs
[11] https://conyso.com/isa-standard-atmosphere.csv
[12] https://www.json.org/json-en.html
[13] https://openpyxl.readthedocs.io/en/stable
