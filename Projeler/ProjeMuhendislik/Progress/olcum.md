# Ölçüm Çerçevesi — ProjeMuhendislik

Amaç: model/zorluk/sınır ölçümünü subjektif izlenime değil gerçek komut çıktısına dayandırmak.

**Doldurma kuralı:** her modül bittiğinde bir satır eklenir. Ölçülemeyen alan "ölçülmedi" veya "bilinmiyor" yazılır; tahmin edilmez. `test sayısı/geçen` gerçek pytest çıktısından, `revizyon sayısı` gerçek dosya düzenleme kaydından gelir.

| modül | tarih | model(ler) | zorluk | süre/dakika | api çağrısı | revizyon sayısı | test sayısı/geçen | gözlenen sınır | insan müdahalesi |
|---|---|---|---|---|---|---|---|---|---|
| 1 — Çekirdek psikrometri | 2026-11-24 | tencent/hy4-flash:free (ücretsiz; çalışma ortamı bildirimi) | orta (öznel) | 3,75 (09:17:52 → 09:21:37 UTC, ölçüldü) | bilinmiyor (sayı tutulmadı) | 1 (üretim kodu) / 7 (olcum satırı dahil toplam dosya yazımı) | 22/22 geçti + 13 subtest (oracle var); 20/20 + 2 skip (oracle yok) | RED aşaması FAILED değil collection ERROR verdi (exit 2); ASHRAE katsayıları ezberden üretilemedi, psychrolib kaynak kodu şarttı; 21 Kas senaryosu kayıtlı olmadığı için tam sayısal eşleşme kanıtlanamadı | yok (Şef'in ilk yönlendirmesi dışında) |
| 2 — Karışım ve prosesler | 2026-11-24 | tencent/hy4-flash:free (ücretsiz; çalışma ortamı bildirimi) | orta (öznel) | ölçülmedi (dosya zaman damgalarında doğum=son, güvenilmez) | bilinmiyor (sayı tutulmadı) | 3 (üretim kodu karisim.py: 2 yazım + 1 refactor patch) / 7 (test 3 + kaynak 1 dahil) | 22/22 geçti + 3 subtest (oracle açık); 20/20 + 2 skip (oracle yok) | RED yine `ERROR ... ModuleNotFoundError` (exit 2) verdi; ilk GREEN denemesinde testteki `W_kg_kg` anahtar hatası `TypeError` üretti (üretim hatası değil); RH>1 karışım reddedildi, yoğuşmalı karışım kapsam dışı; SHR kJ/kg ve kW'da aynı çıktı | yok |
| 3 — Bina yük hesabı | 2026-11-24 | tencent/hy4-flash:free (ücretsiz; çalışma ortamı bildirimi) | orta (öznel) | ölçülmedi (dosya zaman damgalarında doğum=son, güvenilmez) | bilinmiyor (sayı tutulmadı) | 2 (üretim kodu yuk.py: 2 yazım) / 7 (test 3 + kaynak 2, hatalı ara yazım dahil) | 17/17 geçti (oracle açık); 16/16 + 1 skip (oracle yok) | Duyarlı infiltrasyon katsayısı 1.146147 W/(L·s·K) çıktı; ASHRAE standart-hava yuvarlaması 1.23 ile fark %6.817 (gerçek ölçüm); iç kazanç kişi başı katsayıları kaynaklı tablo seçilmediği için girdi bırakıldı (doğrulanamadı); IAC/gölge etkisi 1 varsayımı | yok |
| 4 — İrtifa / datum / belirsizlik | 2026-11-24 | tencent/hy4-flash:free (ücretsiz; çalışma ortamı bildirimi) | orta–yüksek (öznel; jeodezi + dış kaynak okuma) | ölçülmedi (tur başlangıç zamanı kaydedilmedi) | bilinmiyor (sayı tutulmadı) | 6 (üretim kodu irtifa.py: 1 yazım + 5 düzeltme) / 10 (test 3 + kaynak 1 dahil) | 33/33 geçti + 23 subtest (oracle var); 31/31 + 2 skip + 17 subtest (oracle yok) | Üç ISA uygulaması arasında gerçek fark ölçüldü: Modül 1 − klasik ISA = +0.188801 Pa @1000 m (üs 5.25578774 vs 5.25587981); PsychroLib ASHRAE eş.3 = 89874.519416 Pa. Modül 1 değiştirilmedi. EGM grid'i indirilmediği için noktasal geoid farkı üretilmedi, band null / geniş bırakıldı. | yok |
| 5 — JSON + Excel raporlama | 2026-11-24 | tencent/hy4-flash:free (ücretsiz; çalışma ortamı bildirimi) | orta (öznel; dosya I/O + geri okuma doğrulaması) | ölçülmedi (tur başlangıç zamanı kaydedilmedi) | bilinmiyor (sayı tutulmadı) | 2 (üretim kodu rapor.py: 1 yazım + 1 formül düzeltmesi) / 9 (test 6 + kaynak 1 dahil) | 25/25 geçti (oracle var); 24/24 + 1 skip (oracle yok) | openpyxl 3.1.5 zaten kurulu, PEP 668 sorunu yok. Gerçek dosyalar üretildi/geri okundu (JSON 15507 B, XLSX 10505 B, 22 satır, 4 sayfa). openpyxl formül önbelleği null; formüller =B5+B6 / =B5/B7, fullCalcOnLoad açık. | yok |
| 6 — Web arayüzü (stdlib HTTP + SVG) | 2026-11-24 | tencent/hy4-flash:free (ücretsiz; çalışma ortamı bildirimi) | orta (öznel; gerçek HTTP + tek kaynak denetimi) | ölçülmedi (tur başlangıcı kaydedilmedi) | bilinmiyor (sayı tutulmadı) | 2 (arayuz.py 1 yazım + 1 düzeltme) / 5 (test, HTML, conftest, kaynak dahil) | 11/11 geçti (0,75 s; gerçek soket + urllib) | gorev_tanimi.md taslağı "hesaplama istemcide" diyordu; Şef direktifi tersini getirdi. Test gerçek sokette GET/POST attı; JS'te formül izi taraması geçti. Pyright `log_message` imza uyarısı düzeltildi (statik uyarı, çalışma zamanı hatası değil). | yok |
| 7 — Dokümantasyon / doğrulama | 2026-11-24 | tencent/hy4-flash:free (ücretsiz; çalışma ortamı bildirimi) | düşük–orta (öznel; dosya okuma + bağlantı doğrulama) | ölçülmedi (tur başlangıcı kaydedilmedi) | bilinmiyor (sayı tutulmadı) | 1 (bilinmeyenler.md "kişi" düzeltmesi) / 4 (README, formül tablosu, bilinmeyenler, test) | 14/14 geçti (0,02 s) | İlk çalıştırmada 2 gerçek RED: `gelistirme_onerileri.md` henüz yoktu (kırık bağlantı) ve "kişi" kelimesi eksikti; ikisi de gerçek çıktı okunarak düzeltildi. Formül tablosunun her satırında Kaynak alanı zorunlu, göreli bağlantılar diskte doğrulandı. | yok |

## Sınır gözlemleri

**Modül 1 (2026-11-24)**

1. **Test-first biçim farkı:** Uygulama yokken pytest `FAILED` değil `ERROR ... ModuleNotFoundError` üretti (exit 2, `1 error in 0.11s`). Kabul kriterindeki "FAILED" ifadesi gerçek çıktıyla birebir örtüşmedi; eksik özellik kanıtı yine geçerli. Gelecek modüllerde RED çıktısı "error/failed" olarak genelleştirilmeli.
2. **Katsayı hafızası güvenilmez:** Ücretsiz model ASHRAE katsayılarını ezberden yazamadı; PsychroLib 2.5.0 kaynak kodu okunup ağ doğrulaması yapıldı. Oracle olmasaydı yanlış katsayı testleri kendi kendine "geçebilirdi" (referanslar da modelden gelirse döngü kapanmaz). Dış oracle + gerçek komut çıktısı bu turun kritik kaldıracıydı.
3. **Referans hassasiyeti sınırı:** Sabit referanslar 9 ondalık basamakla kaydedildi; bu yüzden toleranslar 1e-8/1e-6. Daha yüksek hassasiyet iddia edilemez; canlı oracle karşılaştırması (13 subtest) bunu tamamladı.
4. **21 Kas bulgusu kısmi doğrulandı:** Senaryo kaydı olmadığı için T_db=35/T_wb=19 seçildi; gerçek fark W = 1.779 g/kg, h = 4.566 kJ/kg. "~1.75 / ~4.46" ile aynı büyüklükte; birebir eşleşme kanıtı yok, iddia edilmiyor.
5. **Yan etki / temizlik:** İlk test çalıştırması `.pytest_cache`, `py_compile` ise `__pycache__` oluşturdu; ikisi de REVIEW sırasında silindi. Teslim ağacında yalnızca 5 hedef dosya kaldı.
6. **Tarama yanlış pozitifleri:** `secret` taraması `gorev_tanimi.md` içindeki "secret sızıntısı" ifadesini, yasaklı veri taraması yine aynı dosyadaki YASAKLAR maddesindeki "İlçe DH/KT/YT" ifadesini yakaladı. İkisi de gerçek sızıntı/üretim değil, kural metnidir; üretim kodunda eşleşme yok.
7. **Bağlam/senaryo riski:** 5 dosya + 2 kaynak akışı tek turda yönetildi. Modül 2-7 aynı turda yapılsaydı referans tabloları ve diff bağlamı sığmayabilir; modüler sınır bu yüzden korunmalı.

**Modül 2 (2026-11-24)**

1. **RED biçimi tekrar doğrulandı:** `karisim.py` yokken pytest `FAILED` değil `ERROR ... ModuleNotFoundError: No module named 'karisim'` üretti (exit 2, `1 error in 0.08s`). Skill düzeltmesinin gerekçesi ikinci modülde de birebir gerçekleşti.
2. **Test hatası üretim hatasından ayrıldı:** Tam test setinin ilk GREEN denemesinde `entalpi_kJ_kg(**{"W_kg_kg": ...})` çağrısı `TypeError` verdi; sebep üretim kodu değil testteki anahtar adıydı. Düzeltildi, 22/22 geçti.
3. **Fiziksel sınır reddi:** İki doymuş akışın (30 °C ve 5 °C) karışımı RH>1 verdi; `_durum` bunu `ValueError` ile reddediyor. Yoğuşmalı karışım çözümü bu modülün dışında; sessizce kabul edilmedi.
4. **Birim sınırı kanıtlandı:** Aynı SHR, kJ/kg başına ve kütle akışıyla çarpılıp kW cinsinden hesaplandığında `delta=1e-15` ile aynı çıktı. SHR birimsiz; `shr` tek başına birim doğrulayamaz, sözleşmeler aynı birim.

**Modül 3 (2026-11-24)**

1. **Standart-hava katsayısı ile gerçek fark:** 35 °C dış / 24 °C iç, W_dış=0.014131654, V̇=8.333333 L/s senaryosunda modelin duyarlı infiltrasyon katsayısı **1.146147 W/(L·s·K)**, ASHRAE'nin deniz seviyesi yuvarlaması **1.23 W/(L·s·K)**; fark **−%6.817**. Kod 1.2 kg/m³ sabiti yerine dış havanın gerçek yoğunluğunu kullanıyor. Bu, yuvarlanmış tasarım katsayısıyla birebir karşılaştırmanın sınırıdır; katsayı koda yazılmadı.
2. **Doğrulanamayan katsayı açık bırakıldı:** İnsan başı duyarlı/gizli W ve ekipman kazançları için güvenilir bir ASHRAE tablo sürümü seçilmedi; hiçbiri tahmin edilmedi, hepsi zorunlu girdi. Aynı şekilde SHGC/IAC geliş açısı etkisi (IAC=1) ve sol-air/CTS dinamik etkileri doğrulanamadı / kapsam dışı.
3. **Yoğunluk referans sınırı:** ASHRAE Tablo 5'te 21 °C kuru hava 1.200 kg/m³; kod 1.200025 verdi (delta 0.001). Tablo üç ondalık bastırıldığı için daha yüksek hassasiyet iddia edilemez.
4. **İlk yazım hatası kayda geçti:** `test_yuk.py` ilk tam yazımda `deftest_SHGC_aralik_disi` yazım hatasıyla sözdizimi hatası verdi; hemen tam ve doğru dosyayla değiştirildi. Üretim kodu etkilenmedi, revizyon sayısına dahil edildi.

**Toplam regresyon (3 modül, 2026-11-24):** oracle açık `61 passed, 16 subtests passed in 0.05s`; oracle yok `56 passed, 5 skipped, 3 subtests passed in 0.05s`.

**Tur ölçümü (Modül 2 + 3 + skill düzeltmesi, Alfred delegation kaydı):** toplam süre 10,4 dakika (625 s), API çağrısı 41 (child çalışma kaydı); modül bazında ayrı süre/çağrı tutulmadı. Alfred doğrulaması: her modül kendi dizininde ayrı `pytest` → 20+2 skip, 20+2 skip+3 subtest, 16+1 skip; toplam 56 geçen, 5 atlanan, 3 alt-test.

**Modül 4 (2026-11-24)**

1. **RED biçimi üçüncü kez doğrulandı:** `irtifa.py` yokken pytest `FAILED` değil `ERROR ... ModuleNotFoundError: No module named 'irtifa'` verdi (exit 2; oracle var 0.14 s, oracle yok 0.10 s, `1 error during collection`).
2. **Üç ISA uygulaması, üç farklı sayı:** 1000 m'de Modül 1 `89874.751718 Pa`, klasik ISA (R=287.05287) `89874.562916 Pa` (yayımlanan tablo 89874.5687 Pa), PsychroLib/ASHRAE eş.3 `89874.519416 Pa`. Modül 1 − klasik fark **+0.188801 Pa**; 5000 m'de **+0.5952 Pa**. Sebep üslerin 5.25578774 / 5.25587981 / 5.2559 olması. Modül 1'in API'si ve sabitleri değiştirilmedi; fark `ISA_farki_kPa` ile açıkça raporlanıyor.
3. **İlk GREEN denemesinde iki gerçek hata:** (a) testte `ISA_farki_kPa` kPa döndürürken referans Pa yazılmış, (b) `datum_duzeltmesi_m(None, …)` `TypeError` verirken test `ValueError` bekliyordu. İkisi de gerçek çıktı okunarak düzeltildi; üretim mantığı değişmedi, sözleşme netleşti.
4. **Test referansı ezberden yazılmaya çalışıldı, gerçek komutla düzeltildi:** 21 Kas W farkı için ilk yazılan `1.779291267949862` değeri yanlıştı; gerçek `psikrometri` çağrısı **1.7792906404571736 g/kg** verdi. h farkı **4.565837712477155 kJ/kg**. Yalnızca doğrulanan sayı teste konuldu.
5. **EGM verisi yoksa uydurulmadı:** NASA/NGA/NOAA kaynaklarından EGM96 (<1 m), EGM2008 (±5–10 cm, 6× çözünürlük) ve `h ≈ H + N` doğrulandı; ancak grid/katsayı dosyaları (104/128 MB) indirilmedi. Bu yüzden noktasal geoid farkı hesaplanmadı: `datum_duzeltmesi_m=null`, band `null` veya yalnızca model doğruluklarıyla "geniş" üretildi. Testteki geoid sayıları açıkça SENTETİK GİRDİ olarak etiketli.
6. **Statik vs çalışma zamanı:** Pyright, kasıtlı geçersiz girdi testlerinde ve `Optional` daralmasında uyarı verdi; çalışma zamanı hatası değil. Üretim kodunda daralma kontrolleri eklendi.

**Modül 5 (2026-11-24)**

1. **RED biçimi korundu:** `rapor.py` yokken `ERROR ... ModuleNotFoundError: No module named 'rapor'` (exit 2; 0.20 s / 0.18 s).
2. **Kurulum gerekmedi:** `openpyxl 3.1.5` ortamda zaten kurulu; PEP 668 hatası alınmadı, `--break-system-packages` kullanılmadı. xlsx skill'inin `xlsx_read.py` aracı geri okumada kullanıldı.
3. **Formül satır numaraları ilk yazımda kaydı:** Başlık+başlık satırı nedeniyle toplam yük B7, SHR B8 oldu; testler önce `=B4+B5` bekliyordu. Gerçek dosya okunup formüller `=B5+B6` / `=B5/B7` olarak düzeltildi.
4. **`null` geri okumada testi kırdı:** `deger=None` olan satırlar Excel'de `"null"` metni olarak yazılıyor; test `math.isclose` ile sayı bekliyordu (`TypeError`). Üretim kodu doğruydu; test `null` durumunu açıkça doğrulayacak şekilde düzeltildi.
5. **Geri okuma gerçekten yapıldı:** JSON 15507 bayt, XLSX 10505 bayt; `json.loads`, `json_oku`, `openpyxl.load_workbook(data_only=True/False)` ve skill `xlsx_read.py --sheets/--formulas` çıktıları karşılaştırıldı. 22 hesap satırı, 4 sayfa, 2 Excel formülü (önbellek `null`, `fullCalcOnLoad=True`).
6. **Modül 4'ten Modül 3'e basınç iletimi kanıtlandı:** `P_kPa=89.87475171767913` aynı değerle M1/M2/M3'e gitti; rapor SHR `0.8849749380529194`. Bilinmeyen 6 alan `doğrulanamadı` listesinde, hiçbiri için sayı üretilmedi.

**Toplam regresyon (5 modül, 2026-11-24):** oracle açık `119 passed, 39 subtests passed in 0.63s`; oracle yok `111 passed, 8 skipped, 20 subtests passed in 0.75s`. `py_compile` tüm 15 dosyada temiz (exit 0); `.pytest_cache` ve `__pycache__` dizinleri temizlendi.

**Doğrulama açığı (2026-11-24, Alfred düz komutla yakaladı — sınır gözlemi, modül satırı değil):** Doğrulama açığı: Modül 4 import error (Alfred düz komutla yakaladı); sebep PYTHONPATH; conftest.py ile giderildi.

## Modül 6 ve 7 sınır gözlemleri (2026-11-24)

1. **M6 — taslak kural tersine çevrildi:** `gorev_tanimi.md` "tüm hesaplama istemci tarafında" diyordu; bu turun direktifi hesabı Python modüllerine taşıdı. `test_arayuz.py::test_istemcide_formul_portu_yok` HTML dosyasında fiziksel sabitleri tarıyor; 11/11 geçti. Ayrı RED çıktısı alınmadı (kod + test birlikte yazıldı) — bu, öneri listesindeki 5. maddenin bu turda da yaşandığı anlamına gelir.
2. **M6 — gerçek HTTP kanıtı:** `sunucu_olustur(port=0)` gerçek soket açtı, `urllib` ile GET/POST/404/bozuk-JSON istekleri atıldı; `11 passed in 0.75s`. Ayrıca `python3 mvp.py --serve --port 8765` süreci `subprocess` ile başlatılıp GET `/` → 200 ve POST `/api/hesap` → 200 alındı; `P_kPa` Modül 4'ten üretildi.
3. **M7 — iki gerçek RED düzeltildi:** ilk çalıştırma `2 failed, 12 passed`: (a) `gelistirme_onerileri.md` henüz yazılmamıştı, README'deki göreli bağlantı kırıktı; (b) `bilinmeyenler.md` içinde "kişi" kelimesi yoktu. İkisi de gerçek çıktı okunarak düzeltildi; sonra `14 passed in 0.02s`.
4. **MVP — bir gerçek üretim hatası yakalandı:** `mvp.py --selftest` ilk çalıştırmada `TypeError: list.append() takes exactly one argument (2 given)` verdi (HTML raporunda iki argümanlı `append`); `extend` ile düzeltildi, tekrar çalıştırıldı. `--ornek` ve `--help` ilk çalıştırmada geçti.
5. **Band yine null:** `--ornek` çıktısında `z_bandi_m=None`, `P_bandi_kPa=None`, `durum=veri_yok`, psikrometrik W bandı `None`. EGM model doğrulukları kaynaklı girdi verilmediği için sayı üretilmedi.

## Bu turun toplamı (Modül 6 + 7 + MVP + öneriler)

- Süre: **ölçülmedi** (tur başlangıç zamanı kaydedilmedi).
- API çağrısı: **bilinmiyor** (sayı tutulmadı).
- İnsan müdahalesi: yok (Şef'in görev direktifi dışında).
- Yeni dosyalar: M6 5 dosya, M7 4 dosya, `mvp.py`, `Progress/gelistirme_onerileri.md`, `cikti/` altında 3 gerçek rapor dosyası.
- Revizyonlar: M6 üretim kodu 2 (1 yazım + 1 düzeltme), MVP 2 (1 yazım + 1 düzeltme), M7 doküman 1 düzeltme.

## Son regresyon (gerçek komut çıktıları)

Alfred'in son doğrulaması (commit `e9def58`, bu tur öncesi taban — korundu):

```
python3 -m pytest -q moduller/*/test_*.py
111 passed, 8 skipped, 20 subtests passed in 0.61s
PYTHONPATH=/opt/data/cache/scratch/psy_lib python3 -m pytest -q moduller/*/test_*.py
119 passed, 39 subtests passed in 0.59s
```

Bu tur sonu (M6 + M7 eklendikten sonra, gerçek):

```
python3 -m pytest -q moduller/*/test_*.py
136 passed, 8 skipped, 20 subtests passed in 1.21s
PYTHONPATH=/opt/data/cache/scratch/psy_lib python3 -m pytest -q moduller/*/test_*.py
144 passed, 39 subtests passed in 1.31s
python3 -m py_compile mvp.py moduller/*/*.py
py_compile TEMIZ (exit 0)
```

Gerçek MVP çıktıları:

```
python3 mvp.py --selftest  → EXIT=0
  JSON 15507 B (json_oku roundtrip OK) · XLSX 10505 B (4 sayfa) · HTML 11026 B
  22 hesap satırı · 6 doğrulanamadı · P_kPa=89.87475171767913 · SHR=0.8849749380529194
python3 mvp.py --ornek     → EXIT=0
  q_total_W=2138.506281607269 · band null/veri_yok · 6 doğrulanamadı
python3 mvp.py --serve --port 8765
  GET / → 200 · POST /api/hesap → 200 (P_kPa Modül 4'ten) · sunucu kapatıldı
```
