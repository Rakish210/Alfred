# TesisatMEP — Geliştirme Tavsiyeleri (H projesi)

Tarih: 25.11.2026 · Kaynak: bağımsız `TesisatMEP_C_vs_H_karsilastirma_raporu.md` + C.zip kaynak incelemesi + H kaynak/sözleşme.
Not: Raporun bulguları Byte ve Atlas tarafından gerçek komutlarla doğrulandı; ajan öz-bildirimi kanıt sayılmadı.
Şef notu: çift tıklanabilir başlatıcı (`run.bat`/`run.py`) **eksiklik değil**, kullanım kolaylığı notudur (her iki ajan da aynı teslimi yaptı).

## Genel tablo

H genel olarak önde (≈7.0 vs ≈5.6): çalışabilirlik, PDF olgunluğu, kod düzeni, veri zenginliği, test disiplini.
C'nin öne çıktığı yerler: ısıtma mühendisliği, havalandırma detayı, otomatik düzeltme, SQLite kalıcılığı.
Strateji: **H tabanını koru, C'nin dört parçasını taşı, süreç hatalarını kurala çevir.**

---

## P0 — Hemen (ürün doğruluğu ve güvenilirliği)

**1. PDF font taşınabilirliği (H-3)** — *Kritik*
- Sorun: `app/io/pdf.py:33` font yolunu sabitliyor; `core/constants.py:34`'teki `TURKISH_FONT_PATH` kullanılmıyor. Font yoksa `TTFError` (simülasyonla kanıtlandı). Dockerfile'da `fonts-dejavu-core` yok (C'de var).
- Yapılacak: font yolunu `core.constants` + ortam değişkeninden oku; font dosyasını repoya ekle göreli fallback olarak; Dockerfile'a `fonts-dejavu-core libcairo2` ekle; konteyner içinde PDF smoke testi; Windows için ayrı fallback.
- Neden önce: Docker'da ve Windows'ta PDF üretimi kırılır; görünmeyen en büyük teslim riski.

**2. Isıtma ısı kaybı yöntemi (H-2)** — *Mühendislik açısından en önemli*
- Sorun: `app/calc/isitma.py:69` = `alan × kullanıcı W/m²`; "TS EN 12831 mantığı" etiketi yöntemi doğru tanımlamıyor.
- Yapılacak: C'nin `A·U·ΔT + 0,33·n·V·ΔT` modelini taşı (kaynak `C/app/calc/isitma.py:13-21`). Yeni girdiler: `u_value_w_m2k`, `outdoor_temp_c`, `room_volume_m3`, `system_water_volume_l`. Sabitler `data/constants/engineering.json`'a, defaults `defaults.json`'a. Eski `heat_loss_w_m2` "basit mod" olarak geriye uyumlu kalsın. Etiket: gerçek yöntem uygulanmadıysa standardın adını taşıma.
- Koru: H'nin fan gücü ve dış hava kontrolü C'de yok, kaybetme.

**3. Ana sayfa + tüm route smoke testi (R1)**
- C'de `/` 500 verdi ama 31 testin hiçbiri yakalamadı; öz-rapor arayüzü çalıştırmadan puanladı.
- Yapılacak: `tests/test_smoke.py` — `GET /` ve sözleşmedeki her endpoint için gerçek HTTP durumu; TestClient ile gerçek uygulama başlatılır. CONTRACT §11'e zorunlu madde olarak eklenir.

**4. Standart etiketi ≠ standart yöntemi (R2)**
- Doğrulama sorusu "standart adı var mı?" değil, "formül biçimi standarda uygun mu?" olmalı. 12831 için `A·U·ΔT + 0,33·n·V·ΔT` aranır; `Q=A·q_kullanıcı` bu etiketi taşıyamaz.
- `crosscheck.py` ve CONTRACT §6'ya yöntem-bazlı kontrol ekle.

**5. Mutlak iddia disiplini (R3)**
- "yok / hiç / tam / %100" yalnızca tam tarama kanıtıyla; örneklemeli taramada "rastlanmadı" yaz. README de öz-raporla aynı standarda tabi (H'nin "sihirli sayı yok" iddiası abartılıydı: 45 modül düzeyi sabit).

---

## P1 — Yakında

**6. Otomatik düzeltme (H-1)** — C'den taşı
- C uçtan uca çalışıyor: `POST /api/autocorrect/preview` → `changes{old,new}` → kullanıcı onayı → uygula (`C/app/validation/autocorrect.py`, `app.js:24-25`).
- H'de API/UI yok. Taşı: validation modülü + route + önizleme diyaloğu + `SUPPORTED_FORMATS` güncellemesi. Kapsamı bilerek genişletme: C yalnızca çap alanlarını düzeltiyor.

**7. Sabitlerin yeri ve README düzeltmesi (H-6)**
- `app/calc/base.py` içinde 36 fiziksel sabit + 9 `STD_*` adı = 45; prompt bunları `core/constants.py` istiyor. Taşı, importları güncelle (51 test güvenlik ağı var). README ifadesini "formüllerde sihirli sayı yok, sabitler merkezî" yap.

**8. ISO 5167 yanlış atfı (H-4)** — `app/calc/sihhi.py:85`
- Tasarım debisi `Q=n·q_f·s`, ISO 5167 ise debi ölçüm cihazları standardı. Atfı `STD_DARCY`'ye çevir veya gerçek ölçüm hesabı yoksa kaydı kaldır.

**9. 'Alfred' yazar adı (H-5)** — `schemas/project.py:16`, `js/app.js:107`, `data/examples/*.json`
- Varsayılan `author=""` veya ayar/değer; örneklerden ve JS'ten kaldır; PDF künyesinde boş/— göster.

**10. Teslim formatı (R5)** — Şef geri bildirimi
- Önce çalışan ürün + gerçek komut çıktısı, sonra rapor. `delegate_task` goal'larına bu şablon yazılsın.

**11. Puan-kanıt standardı (R4)** — X/10 yalnızca doğrudan kanıtla; HTTP 200 görsel UX kanıtı değil, yoksa "doğrulanamadı" yaz.

**12. Sistem mi / model mi ayrımı (R6)** — Karşılaştırma kaydında model kimliği ve kural seti açık yazılır.
- Sistemden gelen: çalışabilirlik 4→8, kod kalitesi 5→8, PDF 5→7, test/veri disiplini.
- Modelden gelen: mühendislik derinliği 7→5 (ısıtma, kanal/fan, otomatik düzeltme). Sistem derinliği aktarmadı; kritikse referans analizi ayrı adım yapılmalı.

---

## P2 — Sonra / kolaylık

13. **SQLite kalıcılığı (H-7):** C'nin `project_store.py` neredeyse birebir taşınabilir; H'nin `Workspace`'i bellek içi. Prompt opsiyonel bıraktı; en azından README'de "sunucu yeniden başlayınca veriler silinir" yaz.
14. **Havalandırma detayı:** C'den `max(ACH, kişi·10 L/s)`, egzoz debisi, `grille_count`, rezerv katsayılı fan basıncı, hız aralığı uyarısı; H'nin `P=Q·Δp/η` hesabını koru.
15. **`.scr` çıktısı:** C'nin `export_script()` ≈7 satır; iki format listesine + arayüze ekle.
16. **Excel formül gösterimi:** her iki projede 0 hücre formülü; prompt "formül gösterimi" istiyor — ya formül ekle ya da "formül metni gösterimi" olarak netleştir.
17. **CDN sürümü:** Tailwind/Chart.js sabitlenmeli (C'de sürümsüz; H'de de kontrol et).
18. **`run.bat` / `run.py`:** eksiklik değil, standartlaştırılabilecek kullanım kolaylığı. Mevcut `python -m uvicorn ...` yolu geçerli.

---

## Korunacak güçlü yönler

Çalışır ana sayfa + tüm API (200) · PDF içindekiler/künye/kabuller/imza · katmanlı mimari · kapsamlı `crosscheck.py` + önerili Issue'lar · 6 malzeme kütüphanesi + 3/2 senaryo · havalandırmada fan gücü ve dış hava kontrolü · 51 test · elle doğrulanmış üç sıhhi değeri içeren dürüst öz-rapor.

## Uygulama sırası (özet)

P0: 1 → 2 → 3/4/5 · P1: 6 → 7/8/9 → 10/11/12 · P2: 13 → 14 → 15/16/17/18.
Kod değişiklikleri onay sonrası ilgili ajana devredilir (Byte: 1,2,6,7,8,13,14,15; Davinci: 16,17; Atlas: 9, README/maddeler); süreç maddeleri (3,4,5,10,11,12) doğrudan sözleşme/skill'lere işlenir.
