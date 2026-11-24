# Görev Tanımı — ProjeMuhendislik

- Durum: İSKELET + MODÜL 1 (bu tur). Modül 2-7 tanımlıdır ama BAŞLATILMAYACAKTIR.
- Tarih: 2026-11-24 (UTC)
- Yürütücü: Byte (kod/altyapı ajanı)
- Çalışma dizini: `/opt/data/Alfredx/Projeler/ProjeMuhendislik/`
- Platform: Python 3.14.9, pytest kurulu. PsychroLib 2.5.0 yalnızca doğrulama oracle'ı olarak `/opt/data/cache/scratch/psy_lib` altında, üretim koduna BAĞIMLILIK YOK.

## Zorunlu çalışma kuralı: modül modül ilerle

1. Her modül kendi dizininde, kendi testiyle, kendi kaynak listesiyle biter.
2. Bir modül bitmeden sonraki modüle geçilmez. **Modül 2-7 için ŞEF ONAYI şarttır.**
3. Her kod değişikliği Byte Doğrulama Döngüsünden geçer: **TEST → KANIT → REVIEW → RAPOR**.
   - TEST: test önce yazılır ve çalıştırılıp FAILED/ERROR çıktısı görülür.
   - KANIT: gerçek terminal çıktısı okunur; tahmin edilmez.
   - REVIEW: diff, yan etki, secret sızıntısı ve regresyon kontrol edilir.
   - RAPOR: yalnızca görülen çıktı yazılır.
4. Her modül sonunda `Progress/olcum.md` satırı doldurulur; ölçülemeyen alan "ölçülmedi"/"bilinmiyor" yazılır, tahmin edilmez.
5. Gitİşlemleri (commit/push) Alfred'in işidir; Byte git çalıştırmaz.
6. Ücretli modele geçiş yasak; izin gerekir. Yalnız ücretsiz modeller kullanılır.
7. Bir adım başarısız olursa DUR, açık rapor ver; sessizce devam etme.

---

## Modül 1 — Çekirdek psikrometri (BU TURDA UYGULANDI)

**Amaç:** Kuru/yaş termometre ölçümünden nem oranı W, bağıl nem RH, entalpi h ve çiy noktası üretmek.

**Kabul kriterleri:**
- [ ] `psikrometri.py` saf standart kütüphane ile çalışır; dış bağımlılık yok.
- [ ] Tüm fonksiyonlar basınç argümanı alır; **`P_kPa` zorunludur** (varsayılan deniz seviyesi YOK).
- [ ] `z_m → P_kPa` için ICAO standart atmosfer yardımcı fonksiyonu var; kapsam dışı DEM/datum Modül 4'e bırakıldı.
- [ ] Doymuş buhar basıncı ASHRAE 2017 Ch.1 eş. 5-6, yaş termometre eş. 33/35, entalpi eş. 30, çiy noktası eş. 5-6 ters çevrimi (Newton-Raphson).
- [ ] Suyun donma altı (buz) dalı ayrı katsayılarla uygulandı; 0 °C değil 0.01 °C (üçlü nokta) eşiği.
- [ ] Testler gerçek worked örnekleri PsychroLib 2.5.0 referans değerleriyle karşılaştırır; kaynak `KAYNAKLAR.md`'de.
- [ ] irtifa etkisi testi: 1000 m'de deniz seviyesi basıncıyla hesap yapmanın W ve h'yi eksik verdiğini kanıtlar (21 Kas bulgusu).
- [ ] `python3 -m pytest ... -q` ile tüm testler geçer; çıktı `olcum.md`'ye yazılır.

**Kapsam dışı (Modül 4'e ait):** EGM2008/EGM96 farkı, DEM kaynağı (`dem_kaynağı`), belirsizlik bandı, satır bazlı irtifa metadata.

---

## Modül 2 — Hava karışımı ve prosesler (ONAY BEKLİYOR)

**Amaç:** İki akışın karışımı, ısıtma/soğutma/nemlendirme, SHR.

**Kabul kriterleri (taslak):**
- [ ] Karışım noktası W ve h'nin kütle ağırlıklı ortalamasından hesaplanır; RH ve çiy noktası karışım basıncında yeniden türetilir.
- [ ] Sensible/total oran (SHR) tanımı ve birimleri test edilir.
- [ ] Her proses için giriş/çıkış durumu ve enerji dengesi testi var.
- [ ] Modül 1 API'si değiştirilmeden kullanılır; regresyon testleri geçer.

## Modül 3 — Bina yük hesabı (ONAY BEKLİYOR)

**Amaç:** Tek oda modeli: iletim, güneş kazanımı, infiltrasyon, iç kazanç.

**Kabul kriterleri (taslak):**
- [ ] Her yük bileşeni ayrı fonksiyon ve ayrı test.
- [ ] İnfiltrasyon Modül 1 psikrometrisini kullanır; irtifa parametresi akışa iletilir.
- [ ] Toplam yük = bileşen toplamı; birimler (W, kW) açık.
- [ ] Kaynaksız U değeri / güneş katsayısı üretilmez; girdi olarak istenir.

## Modül 4 — İrtifa / datum düzeltmesi (ONAY BEKLİYOR)

**Amaç:** Barometrik basınç modeli, EGM2008/EGM96 farkı, satır bazlı metadata.

**Kabul kriterleri (taslak):**
- [ ] Her satırda `z_m`, `P_kPa`, `dem_kaynağı`, `belirsizlik_bandi` alanları zorunlu.
- [ ] EGM96/EGM2008 farkı için gerçek kaynak ve sürüm belirtilir; uydurma sapma yok.
- [ ] Belirsizlik bandı hesaplanır, sabit yazılmaz.

## Modül 5 — Raporlama (ONAY BEKLİYOR)

**Amaç:** JSON + Excel çıktı, atıf/kaynak alanları.

**Kabul kriterleri (taslak):**
- [ ] JSON şeması sürümlü; her sayısal alanın kaynağı/birimi var.
- [ ] Excel `xlsx` skill kurallarıyla üretilir; formüller hardcoded sonuç değil.
- [ ] Bilinmeyen alanlar `null` kalır, tahminle doldurulmaz.

## Modül 6 — Arayüz (TAMAMLANDI)

**Amaç:** Python stdlib `http.server` + bağımlılıksız HTML/JS istemci. Hesap TEK KAYNAK olarak Python modüllerinde yapılır; istemci `fetch` ile sonuç alır. İngilizce UI, Türkçe kod yorumları.

**Kabul kriterleri (uygulanan):**
- [x] Harici derleme adımı yok; Chart.js/CDN kullanılmadı, çevrimdışı çalışır.
- [x] JS'te formül/katsayı yok; test ile tarandı (çift kod = drift riski).
- [x] `P_kPa` zorunlu alan; `z_m` verilirse Modül 4'ten üretilir ve kaynağı gösterilir.
- [x] Gerçek HTTP GET/POST testi (`urllib`) geçti.

## Modül 7 — Doğrulama ve dokümantasyon (TAMAMLANDI)

**Amaç:** Test suite, README, formül-kaynak tablosu, bilinmeyenler listesi.

**Kabul kriterleri (taslak):**
- [ ] Tek komutla tüm testler çalışır; sonuç çıktısı saklanır.
- [ ] README kurulum/kullanım/sınırlar bölümleri içerir.
- [ ] Formül-kaynak tablosu her formülü ASHRAE maddesiyle eşler.
- [ ] Bilinmeyenler listesi açıkça tutulur; eksik veri gizlenmez.

---

## YASAKLAR (tüm modüller için geçerli)

- Sahte/uydurma veri veya referans değer YOK.
- Kaynaksız formül YOK.
- "İlçe DH/KT/YT" verisi ÜRETME — o görev iptal edildi. Bu proje bir **hesaplama aracıdır**, veri üretme aracı değil.
- Hardcoded sonuç YOK: formüller kodda, referans değerler **yalnızca testte** ve kaynaklı.
- `git commit` / `git push` / gateway restart / ücretli model YOK.
- Modül 2-7'ye Şef onayı olmadan başlama YOK.
