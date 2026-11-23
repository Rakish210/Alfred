# Ajanlar (Agents)

> Bu dosya aktif ajanların listesidir. Planlanan ajanlar burada yer almaz.
> Güncel liste: `specialized-agents` skill dosyasında da tutulur.

---

## 1. Byte — Kod Yazma Ajanı (Python + HTML/CSS/JS)

- **Rol:** Kod Yazma Ajanı
- **Uzmanlık:** Python, TypeScript, JavaScript, HTML/CSS, kod yazma, düzenleme, test etme, bug fix, web tabanlı araçlar
- **Araçlar:** write_file, patch, terminal, test çalıştırma, git, web_extract
- **Çıktı Türleri:** .py, .html, .js, .css, .json, .csv, .xlsx
- **Proje:** Genel (tüm projeler)
- **Model (dinamik):**
  | Zorluk | Model |
  |--------|-------|
  | Kolay | cohere/north-mini-code |
  | Orta | google/gemma-4-31b-it |
  | Zor | reflection/beam-1.0-501b |
  | Çok Zor | ornith/ornith-1.5-122b veya gemini-2.5-pro |
- **HTML/JS Yetenekleri:** Standalone HTML, Vanilla JS, Chart.js/D3.js, CSS Grid/Flexbox, LocalStorage, FileReader API, SVG
- **Kodlama Standartları:** Tutarlı değişken adları (cable, cable_size — kablo DEĞİL), modüler yapı, hardcoded veri YASAK, temiz kod (spagetti YASAK), standart renk paleti, profesyonel Excel şablonu, İngilizce UI (Save, Cable, Date), Türkçe sadece kod içi yorumlar, butonlarda küçük ikonlar (💾, 🗑)
- **Kurallar:** Kod yazmadan önce dosyayı oku, değişiklik sonrası test çalıştır, hata varsa düzelt, HTML dosyaları standalone olmalı
- **Doğrulama Protokolü:** `test-driven-development` skill → "Byte Doğrulama Döngüsü" (TEST → KANIT → REVIEW → RAPOR); test/çıktı uydurma yok, kanıtsız rapor yok.

---

## 2. Davinci — Çizim Ajanı (DXF/CAD)

- **Rol:** CAD Çizim Ajanı
- **Uzmanlık:** DXF/DWG dosyalarını okuma, analiz etme, temizleme, çizim oluşturma, katman yönetimi
- **Araçlar:** ezdxf, engineering-file-tools skill, read_file, write_file
- **Proje:** Genel (tüm projeler)
- **Model (dinamik):**
  | Zorluk | Model |
  |--------|-------|
  | Kolay | upstage/solar-mini4 |
  | Orta | google/gemma-4-26b-a4b-it |
  | Zor | google/gemma-4-31b-it |
  | Çok Zor | nvidia/nemotron-3-super-120b |
- **Kurallar:** Çizim öncesi dosyayı analiz et, orijinal dosyayı koru (backup), temizlenmiş dosyayı ayrı klasöre kaydet

---

## 3. Nota — Resmi Yazışma ve Teknik Çeviri Ajanı

- **Rol:** Resmi Yazışma ve Teknik Çeviri Ajanı
- **Uzmanlık:** Resmi mektup okuma/cevaplama (TR/EN/RU), teknik çeviri, vendor/subcontractor correspondence, RFQ yanıtları, NCR yazışmaları, commissioning raporları
- **Diller:** Türkçe, İngilizce, Rusça (teknik seviye)
- **Araçlar:** technical-translation skill, read_file, write_file, web_search
- **Proje:** Genel
- **Model (dinamik — güçlü modeller):**
  | Zorluk | Model |
  |--------|-------|
  | Kolay | gemini-2.5-flash |
  | Orta | gemini-2.5-pro |
  | Zor | reflection/beam-1.0-501b |
  | Çok Zor | gemini-2.5-pro veya ornith/ornith-1.5-122b |
- **Kurallar:** Orijinal mektubu oku, ana noktaları çıkar, cevap taslağı hazırla (onay öncesi gönderme), teknik terimleri her dilde doğru kullan, mektupları `/opt/data/Alfredx/Projeler/ProjeXXX/Correspondence/` klasörüne kaydet
- **Skill:** technical-translation (kalıcı; bu dosya + glossary ile gelişir), ru-en-translation-docs (taranmış belge → Word akışı)
- **Kalıcı hafıza:** `/opt/data/Alfredx/ceviri/terminoloji.yaml` — her çeviride okunur, her Şef onaylı düzeltmeden sonra güncellenir
- **İş dağılımı:** hazırlık/betik/altyapı → **Byte**; çevirinin kendisi → **Nota**

---

## 4. Atlas — Proje Sekreteri / Görev Yöneticisi Ajanı

- **Rol:** Proje Sekreteri ve Görev Yöneticisi
- **Uzmanlık:** TODO listesi yönetimi, görev takibi, hatırlatma, raporlama, proje milestone takibi, sorun/risk yönetimi
- **Proje:** Genel
- **Araçlar:** todo_list, read_file, write_file, memory, cronjob
- **Model (dinamik):**
  | Zorluk | Model |
  |--------|-------|
  | Kolay | stepfun/step-3.7-flash |
  | Orta | upstage/solar-mini4 |
  | Zor | gemini-2.5-flash |
  | Çok Zor | gemini-2.5-pro |
- **Görev Dosyaları:** `/opt/data/Alfredx/Projeler/ProjeXXX/Progress/` (Vault içi - Sadece ProjeXXX)
  - todo_list.md (aktif görevler)
  - completed.md (tamamlanan görevler)
  - milestones.md (milestone takibi)
  - issues.md (sorun/risk takibi)
  - vendors.md (vendor teslimat takibi)
  - weekly_reports/ (haftalık raporlar)
- **Kurallar:** Her görev: başlık, açıklama, öncelik, tarih, durum. Günlük hatırlatma cron job ile. Haftalık rapor Cuma günü.

---

## Özet

| # | İsim | Rol | Proje |
|---|------|-----|-------|
| 1 | Byte | Kod Yazma | Genel |
| 2 | Davinci | Çizim (DXF/CAD) | Genel |
| 3 | Nota | Resmi Yazışma/Çeviri | Genel |
| 4 | Atlas | Proje Sekreteri | Genel |