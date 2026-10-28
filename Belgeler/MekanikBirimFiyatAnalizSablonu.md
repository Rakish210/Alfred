# Mekanik Birim Fiyat Analiz — Görev Şablonu

> **ŞABLON** — Görev başlatılmadı. Şef onayı gerekir.

**Kaynak veri:** `/opt/data/Mekanik Birim Fiyat/mekanik_birim_fiyat_2026_10.json` (Ekim 2026)
**Depolama:** `/opt/data/Alfredx/Belgeler/`
**İç linkler:** `[[mekanik_birim_fiyat_2026_10]]`, `[[analiz_raporu]]`

---

## Amaç

Ekim 2026 Mekanik Birim Fiyat verisinden (JSON cache) **kullanılabilir bir analiz raporu** üretmek: markdown rapor + grafikler (PNG/SVG) + özet + (opsiyonel) Excel tablo.

## Veri Kuralı

- Yalnızca en güncel dosya kullanılır. Eski dosyalar arşiv/yedek olarak kabul edilir.
- Gelecek görevlerde her zaman `/opt/data/Mekanik Birim Fiyat/` içindeki **en yeni dosya** seçilir (tarih/versiyon sıralaması).

## Ajan Atamaları

- **Byte** — kod / analiz (veri yükleme, istatistik, grafik üretimi)
- **Research (Genel Ajan)** — web araştırması, bağlam (CSB mekanik birim fiyat metodolojisi, sezon karşılaştırması)
- **Atlas** — rapor koordinasyonu, teslimat birleştirme
- **Davinci (opsiyonel)** — grafik rafinesi / görsel iyileştirme

## Model Seçimi

- Yalnızca **ücretsiz (free) modeller** kullanılır. Yedek zinciri (fallback chain) tanımlanmalıdır. Ücretli model kullanılmaz.

## Teslimatlar

- `analysis_report.md` (gömülü grafikler)
- Grafik dosyaları: PNG/SVG
- `summary.md`
- (Opsiyonel) Excel tablo (`.xlsx`)

## Fazlar (3–4 faz, ~2–4 saat toplam)

1. **Faz 1 — Veri & Keşif (Byte + Research)** ~45–60 dk
   - JSON yükleme, şema doğrulama, temel istatistikler, eksik/bozuk kayıt kontrolü.
   - Research: metodoloji & bağlam notları.
   - *Checkpoint 1:* veri doğrulama raporu onaylandı.
2. **Faz 2 — Analiz & Grafik (Byte, Davinci ops.)** ~60–90 dk
   - Kategori/bölüm bazlı fiyat dağılımları, trend ve karşılaştırmalar; grafik üretimi.
   - *Checkpoint 2:* grafik seti ve analiz bulguları onaylandı.
3. **Faz 3 — Rapor & Özet (Atlas)** ~30–45 dk
   - `analysis_report.md` + `summary.md` derleme, grafikleri gömme.
   - *Checkpoint 3:* rapor taslağı onaylandı.
4. **Faz 4 — Opsiyonel Excel & Son Kontrol** ~30 dk
   - Excel tablo üretimi, son kalite kontrolü.
   - *Checkpoint 4:* final teslim onayı.

## Başarı Kriterleri

- Rapor okunabilir, grafikler doğru ve gömülü.
- Yalnızca en güncel (Ekim 2026) veri kullanılmış.
- Tüm teslimatlar `/opt/data/Alfredx/Belgeler/` altında.

## Geri Alma / İptal

- Her faz öncesi yedek alınır; hata durumunda ilgili faz geri alınır, önceki checkpoint'ten devam edilir.
- Görev iptal edilirse yalnızca şablon ve üretilen ara çıktılar korunur; kaynak veriye dokunulmaz.

---

**Durum:** ŞABLON — görev başlatılmadı. Şef onayı bekleniyor.
**Not:** Bu dosya yalnızca şablondur; herhangi bir veri dosyası veya çıktı oluşturulmamıştır.
