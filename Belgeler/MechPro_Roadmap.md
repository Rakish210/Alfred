# MechPro Roadmap (v1 — taslak)

## Kapsam
Mekanik tesisat: BOM, BOQ, tüm hesaplar, AutoCAD entegrasyonu (otomatik bloklar + görsel yönetimi). Civata/rulman/pul kapsam dışı.

## Faz 0 — Çekirdek (2-3 hafta)
- Electron shell (HTML/CSS/JS frontend) + Python backend (child process, IPC)
- BOM/BOQ veri modeli (SQLite)
- Excel import/export (BOM/BOQ)
- AutoCAD DXF: tek blok export (ezdxf)
- Çıktı: çalışan bir BOM + DXF blok + basit UI

## Faz 1 — Hesap & Çizim (4-6 hafta)
- Mekanik tesisat hesapları (boru, vana, pompa, ısıtma/soğutma)
- Çoklu AutoCAD blok yönetimi + görsel (thumbnail) yönetimi
- Blok kütüphanesi (DB + dosya)

## Faz 2 — Otomasyon & Raporlama (4-6 hafta)
- Birim fiyat hesaplama (CSB tarzı)
- PDF/DOCX otomatik rapor
- Standartlar veritabanı
- AutoCAD COM/ActiveX canlı çizim (Windows)

## Faz 3 — Müşteri Modu (6-8 hafta)
- Çoklu kullanıcı, proje paylaşımı
- Müşteri sunum modu
- Lisanslama

## Kritik Kurallar (KK)
- Her faz sonunda çalışan ürün
- Yeni modül eklemeden önce mevcut modülü test et
- AutoCAD entegrasyonunu en sona bırak
- Görsel/UI önce işlev

## Durum
Taslak — detaylandırma devam ediyor.