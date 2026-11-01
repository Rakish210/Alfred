# MechPro Roadmap (v1)

## Kapsam
Mekanik tesisat: BOM, BOQ, tüm hesaplar, AutoCAD entegrasyonu (otomatik bloklar + görsel yönetimi).
Yapıyı dikte etmiyoruz; stack/UI framework öneridir, nihai karar uzman model/ajana aittir. Statik kod YASAK, her şey dinamik (many-to-many).
Offline-first: internet gerekmez (min internet bağımlılığı); CSS bağımlılığı YASAK (internetten bağımsız).

## Faz 0 — Çekirdek (2-3 hafta)
- Electron shell (HTML/CSS/JS frontend) + Python backend (child process, IPC)
- BOM/BOQ veri modeli (SQLite): materials, blocks, bom_items tabloları
- Excel import/export (BOM/BOQ)
- AutoCAD DXF: tek blok export (ezdxf)
- Çıktı: çalışan bir BOM + DXF blok + basit UI + 1 çalışan hesap modülü (Sıhhi Tesisat)

### BOM Veri Modeli
- materials: id, code, name, category, subcategory, unit, unit_price
- blocks: id, block_code, block_name, image_path, dwg_path, description
- bom_items: id, project_id, poz_no, material_id (FK), block_id (FK), size, size_unit, quantity, qty_unit, notes
- BOQ: quantity × unit_price otomatik hesaplama

## Faz 0 UI Layout
- Sol sidebar: modül menüsü (dinamik — tüm modüller listede, Faz 0'da sadece Sıhhi Tesisat çalışır)
- Orta panel: form/girdi
- Sağ panel: sonuç/preview
- Üst bar: proje seçimi

## Faz 0 Definition of Done
1. Çalışan Electron uygulaması (açılıyor, kapanıyor)
2. BOM/BOQ girişi (tek sayfa, Excel import/export)
3. Tek DXF export (ezdxf, bir blok)
4. PDF rapor (BOM+BOQ tablosu)
5. Temel UI (sol sidebar + orta panel + sağ panel + üst bar)
6. Sıhhi Tesisat modülü çalışıyor
7. README + kullanıcı kılavuzu (TR)

## Faz 0 Netleştirilmiş Kararlar (2026-10-31)
- **Faz 0 kapsamı:** BOM/BOQ + tek DXF export + PDF rapor + temel UI + 1 çalışan hesap modülü (Sıhhi Tesisat). İlk sağlam yapı uzman model/ajan ile kurulur.
- **Proje konumu:** VPS `/opt/data/Alfred_Projeler/MechPro` — git üzerinde versiyon/revizyon kontrollü.
- **Stack:** roadmap'teki stack (Electron, Python, SQLite, ezdxf, python-docx) öneri olarak verilir; uzman model esnek karar verebilir.
- **UI framework:** roadmap'teki vanilla HTML/CSS/JS öneri; karar uzman modelde.
- **AI desteği (Faz 0):** Kullanıcı kontrolünde — manuel / AI önerisi / AI otomatik hesap / AI çizim otomasyonu; her adımda aç/kapa.
- **Modül menüsü (Faz 0):** Tüm hesap modülleri (ısıtma, havalandırma, yangın, vb.) listede görünür (dinamik); Faz 0'da sadece **Sıhhi Tesisat** çalışır, diğerleri devre dışı/placeholder. Statik kod YASAK.
- **Sorumluluk:** İlk sağlam yapı uzman model/ajan (kullanıcı verir, Alfred kaydeder). Küçük revizyonlar Byte. Büyük revizyonlar dış profesyonel model desteği ile.
- **Dinamik yapı prensibi:** Tüm ilişkiler many-to-many, dinamik; statik kod YASAK.

## Faz Sıralaması
- Faz 0 biter → Faz 1 (hesap modülleri + çoklu blok)
- Faz 1 biter → Faz 2 (otomasyon + raporlama)
- Faz 2 biter → Faz 3 (müşteri modu)

## Faz 1 — Hesap & Çizim (4-6 hafta)
- Mekanik tesisat hesapları (tüm modüller, öncelik sırası yok)
- Havalandırma modülü (kanal boyutlandırma, debi, basınç kaybı, fan seçimi)
- Yangın tesisatı modülü (sprinkler, hidrant, pompa seçimi)
- Hesap modülleri: Isıtma + İklimlendirme (tek kategori), Havalandırma (ayrı), Yangın (ayrı), Medikal Gaz + Temiz Oda (tek kategori), Doğalgaz (ayrı), Güneş Enerjisi (ayrı), Havuz (ayrı), Basınçlı Hava (ayrı), Sıhhi Tesisat (ayrı), Yalıtım (TS 825), MT Yardımcı Araçlar (Araçlar). (Asansör çıkarıldı)

### Çoklu Blok Yönetimi (Faz 1)
- Blok kütüphanesi DB: blocks tablosu (id, block_code, block_name, image_path, dwg_path, category, subcategory)
- UI: grid view thumbnail, arama/filtre, sürükle-bırak → BOM satırı
- Blok preview: sağ panelde büyük görsel
- Blok yönetimi: ekle, düzenle, sil (kullanımdaysa uyarı)

### Dinamik İlişkiler (Faz 1)
- Blok-disiplin, Görsel-disiplin, Standart-disiplin: many-to-many, dinamik
- Hesap modülü-disiplin, Rapor şablonu-disiplin: many-to-many, dinamik
- Ürün-disiplin: many-to-many (product_disciplines tablosu), her ürünün uygun disiplinler listesi (çoklu seçim)
- Yeni modül eklenebilir, çıkarılabilir, birleştirilebilir. Statik kod YASAK.
- Varsayılan yapı kurulur ama statik kod YASAK; kullanıcı ekleyebilir/çıkarabilir/değiştirebilir.

### Dinamik Yapı Prensibi
- Her şey dinamik olmalı; statik yapı mecbur olmadıkça kullanılmamalı.
- Tüm ilişkiler (modül, disiplin, ürün, blok, görsel, standart, rapor şablonu) many-to-many, dinamik.
- Görsel yapı da dinamik olmalı (ileride müdahale yapılabilir).
- Spaghetti kod: KESİNLİKLE YASAK. Kod tekrarı: KESİNLİKLE YASAK. Hardcoded yapı: YASAK. Modüler, temiz kod yapısı.

## Faz 2 — Otomasyon & Raporlama (4-6 hafta)
- CSB pozları ve birim fiyatları programda (aylık güncelleme)
- Birim fiyat hesaplama (CSB tarzı)
- PDF/DOCX otomatik rapor
- Standartlar veritabanı
- AutoCAD COM/ActiveX canlı çizim (Windows)

### Raporlama (Faz 2)
- PDF/DOCX otomatik rapor (BOM + BOQ + proje bilgileri + toplam)
- Şablonlar dinamik (statik kurma, geliştirilebilir)

### Standartlar Veritabanı (Faz 2)
- DIN, ISO, ASME, TSE standartları
- Boru çapları, vana standartları, malzeme standartları
- Kullanıcı güncelleyebilir
- Altyapı: ileride Rusya/Kazakistan standartları eklenebilir (sonraki iş)

### AutoCAD Entegrasyonu
- Faz 0: A (DXF export, ezdxf) — dosya tabanlı, platform bağımsız
- Faz 2: B (COM/ActiveX, Windows) — isteğe bağlı, canlı çizim
- Final: A + B (her ikisi)

### AutoCAD Blok Kütüphanesi (Faz 2)
- Kullanıcı müdahale: ekle, sil, düzenle, kategori oluştur
- Özel bloklar: NO/NC versiyonları, özel semboller
- AutoCAD açıkken çizime blok ekleme (yön + etiket)
- COM/ActiveX ile canlı entegrasyon (Windows)

### AutoCAD COM/ActiveX (Faz 2)
- Windows + AutoCAD açıkken canlı çizim
- Blok ekleme, yön, etiket
- İsteğe bağlı (opsiyonel)

## Faz 3 — Müşteri Modu (6-8 hafta)
- Çoklu kullanıcı, proje paylaşımı
- Müşteri sunum modu
- Lisanslama (lisans anahtarı/subscription)
- İlk müşteriler: mühendis arkadaşlar (sınırsız erişim + güncelleme)
- Feedback ile revize
- Git üzerinde versiyon/revizyon kontrolü

## Faz 4 — Lisans + Satış
- Şimdilik durduruldu, sonra karar verilecek

## Modül Yapısı
- Faz 0-1: Bağımsız Python paketleri (A) — her modül kendi klasöründe, Electron menüsü dinamik
- Faz 2: Modül registry (B) — merkezi yönetim, aç/kapa
- Final: En stabil ve kontrollü yapı (B)
- Yeni modül eklemeden önce mevcut modülü test et
- AutoCAD entegrasyonunu en sona bırak
- Görsel/UI önce işlev

## Proje Yönetimi
- Üst bar dropdown + ayrı proje listesi ekranı (her ikisi)
- Ayarlar menüsünden aktif mod seçilebilir (dropdown / liste / her ikisi)
- Proje: ad, tarih, müşteri, proje kodu, durum (aktif/tamamlandı)
- Varsayılan dil TR; i18n altyapısı (EN/RU) Faz 1'de.

## Görsel Yönetimi (Faz 0)
- Görseller `images/` klasöründe, kategori alt klasörleri (vana/, lavabo/, pompa/)
- Yükleme sırasında otomatik thumbnail (128×128) + orijinal saklanır
- UI'da sadece thumbnail gösterilir (küçük yer kaplar)
- Tıklayınca büyük görsel açılır (isteğe bağlı/opsiyonel)
- Kullanıcı görsel ekleyebilir, mevcut görseli değiştirebilir
- Format: PNG/JPG/SVG, boyut sınırı yok (otomatik küçültülür)

## AI Desteği
- Kullanıcı kontrolünde: manuel / AI önerisi / AI otomatik hesap / AI çizim otomasyonu
- Her adımda aç/kapa, kullanıcı istediği seviyeyi seçer

## Veri Yedekleme (Faz 0)
- Otomatik günlük yedek: SQLite → backups/ (tarihli, son 7 gün)
- Manuel export: Proje export (JSON + SQLite dump)
- Cloud sync: Faz 2'de (isteğe bağlı)

## Test Stratejisi
- Faz 0: pytest (unit test) + manuel test
- Faz 1: integration test (Electron ↔ Python IPC)
- Faz 2: E2E test (Playwright)

## Dağıtım
- Faz 0: portable (zip) + installer (NSIS)
- Faz 3: auto-update (electron-updater)

## Hata Yönetimi
- Faz 0: loglama (Python logging + Electron console) + kullanıcıya hata mesajı (toast/notification)
- Faz 2: crash report (Sentry)

## Performans
- Faz 0: SQLite optimizasyon (index, WAL mode) + UI responsive (async IPC, loading spinner)
- Faz 1: Lazy loading (büyük BOM için)
- En üst düzey performans hedefi

## Güvenlik
- Crypted veri gerekli değil (kişisel veri/finansal işlem yok)
- Veri güvenliği: çökmemeli, stabilite
- Kullanıcı yetkilendirme: basit giriş şifresi yeterli
- Lisans güvenliği: en son aşamalarda (Faz 3)

## Kodlama Standartları
- UI: 100% Türkçe
- Altyapı: İngilizce + Rusça desteği için hazırlanacak (i18n)
- Kod değişken adları: 100% İngilizce (örn. size, quantity — Türkçe yasak)
- Kod içi yorumlar: 100% Türkçe
- Kod tekrarı: KESİNLİKLE YASAK
- Spaghetti kod: KESİNLİKLE YASAK
- Modüler, temiz kod yapısı
- Hardcoded veri: YASAK

## Dokümantasyon
- Faz 0: README + kullanıcı kılavuzu (TR)
- Faz 2: API docs + developer guide

## CI/CD
- Faz 0: GitHub Actions (lint + test + build)
- Faz 2: auto-release (installer + portable) + auto-update (electron-updater)

## UI Tema
- Dark mode (varsayılan) + Light mode (ayarlar)
- Renk paleti: mavi/gri (profesyonel)

## Offline/Online
- Offline-first: internet gerekmez (min internet bağımlılığı)
- CSS bağımlılığı YASAK (internetten bağımsız)
- Internet sadece gerekli durumlarda: AI desteği, cloud sync
- Tüm temel işlevler offline çalışır

## Veri Migration
- Eski demo verilerin geri yüklenmesi gerekmez
- DB schema değişikliğinde eski veriler korunarak güncelleme (migration)

## Loglama
- Geliştirme aşamasında: maksimum (debug)
- Üretim aşamasında: kısılır (info/warning)

## Yapılandırma (Config)
- config.yaml: language, theme, ai_mode, project_view, log_level, database path/backup
- .env: API key'ler (git'e commit edilmez)
- Ayarlar menüsünden değiştirilebilir, config.yaml'a yazılır

## Klasör Yapısı (Faz 0)
- src/main/ (Electron main), src/renderer/ (HTML/JS)
- backend/ (Python), modules/ (modül klasörleri)
- data/ (SQLite + backups), images/ (görseller), blocks/ (AutoCAD blokları)
- config/ (config.yaml, .env), tests/, docs/, package.json

## Lisanslama
- Faz 0: MIT (ücretsiz/açık kaynak)
- Faz 3: Lisans anahtarı/subscription

## Excel Import/Export
- Tek sayfa BOM+BOQ
- Sütunlar: Poz No, Malzeme Kodu, Malzeme Adı, Blok Kodu, Ölçü, Ölçü Birim, Miktar, Miktar Birim, Birim Fiyat, Toplam
- Toplam = Miktar × Birim Fiyat (otomatik)
"