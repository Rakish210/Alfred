# TesisatMEP

İnşaat tesisatı (MEP) için modüler hesaplama, senaryo karşılaştırma ve çok biçimli rapor üretim servisi.
Python 3.14 / FastAPI tabanlıdır; tüm hesaplar `data/constants` ve `data/standards` dışındaki veri dosyalarından beslenir (kodda sihirli sayı yok).

## Kurulum

```bash
python3 -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Servis varsayılan olarak `http://127.0.0.1:8000` adresinde açılır. Sağlık kontrolü: `GET /api/health`.

### Docker

```bash
docker compose up --build
```

`get_settings()` ortam değişkenleriyle yapılandırılır; `DATA_DIR` ve `OUTPUTS_DIR` varsayılanları `app/core/constants.py` içindedir.

## Mimari (özet)

İstek → API router → servis katmanı → hesaplama modülü → doğrulama/çapraz kontrol → sonuç (`CalculationResult`) → rapor/çıktı modülü.

Katmanlar arası bağımlılık ve modül diyagramı için bkz. [ARCHITECTURE.md](ARCHITECTURE.md). Arayüz sözleşmesi: [CONTRACT.md](CONTRACT.md).

## Modül listesi

| Anahtar | Sınıf | Açıklama | Girdi şeması |
|---|---|---|---|
| `sihhi` | `SihhiCalculator` | Sıhhi tesisat debi, basınç ve pompa hesabı | `SihhiInput` |
| `isitma` | `IsitmaCalculator` | Isı kaybı (TS EN 12831), radyatör ve pompa | `IsitmaInput` |
| `havalandirma` | `HavalandirmaCalculator` | Hava debisi, kanal boyutu ve fan (ASHRAE 62.1) | `HavalandirmaInput` |
| `yangin` | `YanginCalculator` | Sprinkler yoğunluğu ve pompa (TS EN 12845 / NFPA 13) | `YanginInput` |
| `dogalgaz` | `DogalgazCalculator` | Doğalgaz debisi ve basınç kaybı (TS 7363) | `DogalgazInput` |
| `sogutma` | `SogutmaCalculator` | Soğutma yükü, COP ve soğutucu akışkan | `SogutmaInput` |
| `diger` | `DigerCalculator` | Genel/özelleştirilmiş kalemler | `DigerInput` |

Standart atıfları yalnızca standart adıdır; madde numarası üretilmez.

## Veri dizini

- `data/templates/` — hazır proje şablonları (`konut_sihhi.json`, `ofis_havalandirma.json`).
- `data/materials/` — boru, fitting, vana, pompa, fan ve radyatör katalogları (birimler `meta.units` içinde).
- `data/examples/` — `Project` şemasına uygun iki örnek proje; çoklu senaryo (DN50/DN65, 2/3 ACH) içerir.
- `data/constants/`, `data/standards/` — Byte-A sahipliğinde; bu dizinlere dokunmayın.

## Tek komutla örnek üret

Kök dizinden:

```bash
python3 scripts/generate_examples.py
```

`data/examples/` içindeki projeleri çalıştırır ve gerçek çıktıları `outputs/examples/<proje>/<senaryo>/<tarih>/` altına yazar.

## Endpoint örnekleri

```bash
# Sağlık
curl -s http://127.0.0.1:8000/api/health

# Modül listesi
curl -s http://127.0.0.1:8000/api/modules

# Hesaplama
curl -s -X POST http://127.0.0.1:8000/api/calculate \
  -H 'Content-Type: application/json' \
  -d '{"module":"sihhi","scenario":"default","inputs":{"fixture_count":24,"pipe_diameter_mm":50}}'

# Şablonlar / malzemeler / senaryolar
curl -s http://127.0.0.1:8000/api/templates
curl -s http://127.0.0.1:8000/api/materials
curl -s http://127.0.0.1:8000/api/scenarios

# Yeni senaryo ekle
curl -s -X POST http://127.0.0.1:8000/api/scenario \
  -H 'Content-Type: application/json' \
  -d '{"name":"dn65","module":"sihhi","inputs":{"pipe_diameter_mm":65}}'

# Rapor üret (pdf | excel | dxf | lisp | svg | csv)
curl -s -X POST http://127.0.0.1:8000/api/report \
  -H 'Content-Type: application/json' \
  -d '{"format":"pdf","module":"sihhi"}' -o rapor.pdf

# Arayüz
curl -s http://127.0.0.1:8000/ | head
```

## Test

```bash
python3 -m pytest tests/ -q
```

## Sürüm

İlk sürüm kaydı için bkz. [CHANGELOG.md](CHANGELOG.md).
