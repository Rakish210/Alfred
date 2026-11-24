# TesisatMEP — Mimari

Bu belge modül ilişkilerini, veri akışını ve katman sorumluluklarını tanımlar. Bağlayıcı arayüz için [CONTRACT.md](CONTRACT.md) esastır.

## Modül diyagramı

```mermaid
graph TD
    UI[Frontend<br/>Tailwind + Chart.js] --> API[app.api<br/>router'lar]
    API --> MAIN[app.main<br/>router bağlama + static mount]
    MAIN --> VAL[app.validation<br/>validators / crosscheck]
    API --> CORE[app.core<br/>context / config / units / errors]
    API --> SVC[app.services<br/>Calculation / Scenario / Report]

    SVC --> CALC[app.calc<br/>7 hesaplama modülü]
    VAL --> CALC
    CALC --> SCHEMA[app.schemas<br/>common / project / modules]
    CORE --> SCHEMA

    SVC --> IO[app.io<br/>pdf / excel / dxf / lisp / svg / csv_bridge]
    IO --> OUT[outputs/...]

    DATA[data/<br/>templates / materials / examples / constants / standards] --> CORE
    DATA --> VAL
    DATA --> SVC
    SCHEMA --> DATA

    SCRIPT[scripts/generate_examples.py] --> SVC
    SCRIPT --> OUT
```

## Veri akışı

1. Kullanıcı isteği `app.api` router'ına gelir; payload `app.schemas` modelleriyle doğrulanır.
2. `app.validation.validators.validate_input(modül, payload)` girdiyi denetler; `Severity.ERROR` hesaplamayı durdurur, `WARNING` devam eder.
3. `app.services.calculation.CalculationService.run(modül, payload, senaryo)` ilgili `app.calc` sınıfını çağırır.
4. Hesaplayıcı adım adım `steps`, `results` (Standart sütunlu), `issues`, `bom` üretir; sonunda `app.validation.crosscheck` çıktısını `checks`'e ekler.
5. Sonuç `CalculationResult` olarak döner; canlı önizleme için API yanıtı, rapor için `ReportService.export(...)` kullanılır.
6. `ReportService` yalnızca `app.io.*` modüllerini `export(project, results, path)` ile çağırır; biçim bilgisi serviste değil çıktı modülündedir.
7. `scripts/generate_examples.py`, `data/examples/` projelerini aynı zincirden geçirip gerçek çıktıları `outputs/` altına yazar.

## Sorumluluk tablosu

| Katman | Sorumluluk | Sahip |
|---|---|---|
| `app/api`, `app/main.py`, `frontend`, `requirements.txt`, `Dockerfile` | HTTP arayüzü, statik sunum, yapılandırma dosyaları | Byte-C |
| `app/calc`, `app/services`, `tests` | Hesaplama algoritmaları, servis orkestrasyonu, testler | Byte-B |
| `app/io`, `scripts/generate_examples.py` | PDF/Excel/DXF/LISP/SVG/CSV çıktıları ve örnek üretim | Davinci |
| `app/core`, `app/schemas`, `app/validation`, `data/constants`, `data/standards` | Ortak tipler, sabitler, birim dönüşümü, doğrulama | Byte-A |
| `data/templates`, `data/materials`, `data/examples`, README/ARCHITECTURE/CHANGELOG/.gitignore | Veri kütüphaneleri ve proje dokümanları | Atlas |

## Katman bağımlılık kuralları

- Bağımlılık tek yönludür: `api → services → calc/validation → schemas/core`. Alt katman üst katmanı import etmez.
- `app.io` yalnızca `schemas` ve `core` tiplerini bilir; `services` veya `api` import etmez.
- `app.calc` modülleri birbirini çağırmaz; ortak işlemler `app.services` üzerinden yürür.
- Girdi alan adları `app/schemas/modules.py` içindeki kesin adlardır; kısaltma/yeniden adlandırma yapılmaz.
- Sabitler ve standartlar yalnızca `data/constants/**` ve `data/standards/**` içinde tutulur; kodda veya diğer veri dosyalarında sihirli değer/madde numarası yazılmaz.
- Global durum yasaktır; durum `Context` veya fonksiyon parametresi olarak taşınır.
- Her fonksiyon ≤50 satır, iç içe blok ≤4 seviye, type hints zorunlu, docstring/yorum Türkçe.

## Veri şemaları

`Project` (bkz. CONTRACT §3):

```json
{
  "meta": {"name": "...", "revision": "A", "author": "Alfred", "created_at": "ISO-8601", "assumptions": {}},
  "scenarios": {"default": {"name": "...", "module": "...", "inputs": {}}},
  "active": "default"
}
```

Şablon (`data/templates/*.json`) `meta`, `module` ve `inputs` alanlarını taşır; `inputs` anahtarları CONTRACT §4'teki alan adlarıyla birebir örtüşür. Malzeme kütüphaneleri `meta.units` ile birim sözlüğü ve `items` dizisi içerir.
