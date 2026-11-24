# CHANGELOG

Bu proje için tüm önemli değişiklikler bu dosyada kaydedilir. Biçim: [Keep a Changelog](https://keepachangelog.com/tr/1.1.0/).

## [0.1.0] — 2026-11-24

### Eklendi

- Ortak geliştirme sözleşmesi `CONTRACT.md` (arayüz, dosya sahipliği, şemalar ve doğrulama kuralları).
- Veri kütüphaneleri:
  - `data/templates/konut_sihhi.json` — 3 katlı konut sıhhi tesisat şablonu.
  - `data/templates/ofis_havalandirma.json` — 500 m² ofis havalandırma şablonu.
  - `data/materials/` — boru, fitting, vana, pompa, fan ve radyatör katalogları; birim sözlükleri (`meta.units`) ile.
  - `data/examples/konut_sihhi.json` — üç senaryolu (DN50 / DN65 / düşük eşzamanlılık) örnek proje.
  - `data/examples/ofis_havalandirma.json` — iki senaryolu (2 ACH / 3 ACH) örnek proje.
- Proje dokümanları: `README.md` (kurulum, Docker, modül listesi, endpoint örnekleri), `ARCHITECTURE.md` (mermaid diyagram, veri akışı, sorumluluk tablosu, katman kuralları), `.gitignore`.

### Notlar

- Girdi alan adları CONTRACT §4'teki kesin adlarla uyumludur; sihirli değerler kodda değil veri dosyalarındadır.
- Standart atıfları yalnızca standart adıdır; madde numarası üretilmez.
