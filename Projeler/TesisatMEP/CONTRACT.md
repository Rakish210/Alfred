# TesisatMEP — Ortak Geliştirme Sözleşmesi (CONTRACT v1)

Bu dosya tüm ajanlar için bağlayıcı arayüz sözleşmesidir. Okunmadan kod yazılmaz.
Kök dizin: `/opt/data/Alfredx/Projeler/TesisatMEP/` (müşterinin `tesisatmep/` kökü bu dizindir).

## 0. Ortam

- Python 3.14.9. Kurulu: `pydantic v2`, `pytest`, `openpyxl`, `jinja2`, `yaml`, `httpx`, `PIL`,
  `fastapi`, `uvicorn`, `reportlab`, `ezdxf`, `cairosvg`, `python-multipart`.
- Test komutu (kökden, PYTHONPATH olmadan): `python3 -m pytest tests/ -q`
- PDF için Türkçe font: `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf` ve `DejaVuSans-Bold.ttf` (reportlab TTFont).
- `@file:` ekiyle gelen müşteri şartnamesi tüm ajanlarda geçerlidir: SRP, ≤50 satır/fonksiyon,
  iç içe ≤4 seviye, global durum yasak, hardcoded veri yasak, DRY, modüller servis katmanı üzerinden konuşur,
  type hints zorunlu, Türkçe docstring ve yorum, standart madde numarası UYDURMA YASAK.

## 1. Dosya sahipliği (çakışma yok — yalnızca kendi alanına yaz)

| Ajan | Sahip oldukları (yalnızca bunlar) |
|---|---|
| Byte-A (Çekirdek) | `app/__init__.py`, `app/core/**`, `app/schemas/**`, `app/validation/**`, `data/constants/**`, `data/standards/**` |
| Byte-B (Hesaplama) | `app/calc/**`, `app/services/**`, `tests/**` |
| Davinci (Çıktı/CAD) | `app/io/**`, `scripts/generate_examples.py` |
| Byte-C (Arayüz) | `app/main.py`, `app/api/**`, `frontend/**`, `requirements.txt`, `Dockerfile`, `docker-compose.yml`, `.dockerignore` |
| Atlas (Veri/Doküman) | `data/templates/**`, `data/materials/**`, `data/examples/**`, `README.md`, `ARCHITECTURE.md`, `CHANGELOG.md`, `.gitignore` |

`CONTRACT.md` kimse değiştirmez (Şef/alfred yönetir).

## 2. Ortak tipler — `app/schemas/common.py` (Byte-A yazar, diğerleri İMPORT EDER)

```python
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field

class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"

class Issue(BaseModel):
    code: str
    severity: Severity
    message: str
    suggestion: str = ""

class ResultRow(BaseModel):
    parameter: str
    value: float | str
    unit: str
    standard: str
    note: str = ""

class StepResult(BaseModel):
    name: str
    formula: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    outputs: dict[str, Any] = Field(default_factory=dict)
    note: str = ""

class BOMItem(BaseModel):
    name: str
    material: str
    unit: str
    quantity: float
    standard: str = ""
    note: str = ""

class CalculationResult(BaseModel):
    module: str
    scenario: str = "default"
    steps: list[StepResult] = Field(default_factory=list)
    results: list[ResultRow] = Field(default_factory=list)
    issues: list[Issue] = Field(default_factory=list)
    bom: list[BOMItem] = Field(default_factory=list)
    checks: list[Issue] = Field(default_factory=list)

    def add_step(self, name: str, formula: str, inputs: dict[str, Any], outputs: dict[str, Any], note: str = "") -> None: ...
    def add_result(self, parameter: str, value: float | str, unit: str, standard: str, note: str = "") -> None: ...
    def add_issue(self, code: str, severity: Severity, message: str, suggestion: str = "") -> None: ...
    def add_bom(self, name: str, material: str, unit: str, quantity: float, standard: str = "", note: str = "") -> None: ...
```

`Severity.ERROR` hesaplamayı durdurur (calculator `return` eder); `WARNING` devam eder.
Her `Issue` mutlaka `suggestion` içerir ("NE YAPMALI").

## 3. Proje tipleri — `app/schemas/project.py` (Byte-A)

```python
class ProjectMeta(BaseModel):
    name: str
    revision: str = "A"
    author: str = "Alfred"
    created_at: str                      # ISO-8601
    assumptions: dict[str, Any] = Field(default_factory=dict)

class Scenario(BaseModel):
    name: str
    module: str
    inputs: dict[str, Any] = Field(default_factory=dict)

class Project(BaseModel):
    meta: ProjectMeta
    scenarios: dict[str, Scenario] = Field(default_factory=dict)
    active: str = "default"
```

## 4. Girdi şemaları — `app/schemas/modules.py` (Byte-A)

Alan adları kesin bunlardır (Byte-B ve diğerleri bu adlarla çağırır). Varsayılanlar
`data/constants/defaults.json` dosyasından `Field(default_factory=...)` ile okunur; kodda sihirli sayı yok.
Her alan uygun `Field(ge=..., le=...)` sınırı taşır.

- `SihhiInput`: fixture_count:int, fixture_unit:str, flow_per_fixture_lps:float, pipe_length_m:float,
  pipe_diameter_mm:float, material:str, supply_temp_c:float, demand_temp_c:float,
  simultaneity:float, static_height_m:float, pump_efficiency:float, elevation_m:float
- `IsitmaInput`: area_m2:float, heat_loss_w_m2:float, supply_temp_c:float, return_temp_c:float,
  room_temp_c:float, pipe_length_m:float, pipe_diameter_mm:float, material:str,
  pump_efficiency:float, floors:int
- `HavalandirmaInput`: room_volume_m3:float, air_changes_per_hour:float, duct_length_m:float,
  duct_width_mm:float, duct_height_mm:float, fitting_count:int, fan_efficiency:float,
  outdoor_air_ratio:float, occupants:int
- `YanginInput`: sprinkler_count:int, design_density_mm_min:float, design_area_m2:float,
  pipe_length_m:float, pipe_diameter_mm:float, material:str, pump_efficiency:float, hazard_class:str
- `DogalgazInput`: connected_load_kw:float, gas_type:str, pipe_length_m:float, pipe_diameter_mm:float,
  inlet_pressure_mbar:float, pressure_drop_limit_mbar:float, appliance_count:int, altitude_m:float
- `SogutmaInput`: area_m2:float, cooling_load_w_m2:float, indoor_temp_c:float, outdoor_temp_c:float,
  cop:float, refrigerant:str, pipe_length_m:float, pipe_diameter_mm:float
- `DigerInput`: kind:str, quantity:float, length_m:float, diameter_mm:float, note:str

Önerilen defaults (JSON'a konur): fixture_count 24, flow_per_fixture_lps 0.2, simultaneity 0.5,
pipe_diameter_mm 50, heat_loss_w_m2 70, air_changes_per_hour 2, duct 400x200, design_density_mm_min 8,
design_area_m2 80, inlet_pressure_mbar 20, cop 3.0, cooling_load_w_m2 100.

## 5. Çekirdek yardımcılar (Byte-A)

- `app/core/context.py`: `@dataclass Context(data_dir: Path, outputs_dir: Path, units: str = "SI", language: str = "tr")`
- `app/core/config.py`: `get_settings()`, `load_defaults(module: str) -> dict[str, Any]`, `DATA_DIR`, `OUTPUTS_DIR` (sabitler `constants.py`'de)
- `app/core/units.py`: `convert(value: float, qty: str, src: str, dst: str) -> float`
  (`qty` ∈ length/pressure/flow/temperature/power/velocity; tablo `data/constants/units.json`)
- `app/core/constants.py`: APP_NAME, MODULES, SUPPORTED_FORMATS, TURKISH_FONT_PATH vb. tüm sabitler burada
- `app/core/errors.py`: `ValidationError`, `CalculationError`, `ExportError`
- `app/validation/validators.py`: `validate_input(module: str, payload: dict) -> list[Issue]`
- `app/validation/crosscheck.py`: `crosscheck(module: str, result: CalculationResult) -> list[Issue]`

## 6. Hesaplama modülleri (Byte-B)

`app/calc/<module>.py` → `SihhiCalculator`, `IsitmaCalculator`, `HavalandirmaCalculator`,
`YanginCalculator`, `DogalgazCalculator`, `SogutmaCalculator`, `DigerCalculator`.
Her sınıfın tek ortak imzası:

```python
def calculate(self, inp: <Module>Input, scenario: str = "default") -> CalculationResult: ...
```

Zorunlu davranış: adım adım `steps` (formül metni + giriş/çıkış), `results` (Standart sütunu dolu),
`issues` (hata/uyarı + öneri), `bom`, ve sonunda `crosscheck(module, result)` çıktısını `result.checks`'e ekle.
Standart atıfları YALNIZCAstandart adıdır: "TS EN 12831", "TS EN 12845", "NFPA 13", "TS 7363",
"ASHRAE 62.1", "Darcy-Weisbach", "Colebrook", "TS EN 805", "ISO 5167". Madde numarası yazılmaz.

## 7. Servisler (Byte-B)

```python
# app/services/calculation.py
class CalculationService:
    def list_modules(self) -> list[str]: ...
    def run(self, module: str, payload: dict, scenario: str = "default") -> CalculationResult: ...

# app/services/scenario.py
class ScenarioService:
    def add(self, project: Project, name: str, module: str, inputs: dict) -> Project: ...
    def compare(self, project: Project) -> list[dict]: ...   # senaryo karşılaştırma satırları

# app/services/report.py
class ReportService:
    def export(self, project: Project, results: dict[str, CalculationResult], fmt: str, out_dir: Path) -> Path: ...
```

`fmt` ∈ `pdf`, `excel`, `dxf`, `lisp`, `svg`, `csv`. ReportService yalnızca `app.io.*` modüllerine
`export(project, results, path)` çağrısı yapar; çıktı biçimlerini kendisi bilmez.

## 8. Çıktı modülleri (Davinci)

`app/io/pdf.py`, `excel.py`, `dxf.py`, `lisp.py`, `svg.py`, `csv_bridge.py` — her biri:

```python
def export(project: Project, results: dict[str, CalculationResult], path: Path) -> Path: ...
```

PDF: kapak, içindekiler, künye, kabuller, modül hesap adımları + sonuç tablosu (Standart sütunlu),
BOM, uyarılar, kontrol listesi, imza bloğu, header/footer/sayfa no. Türkçe font kullanılacak.
Excel: özet + modül sekmeleri + BOM + uyarılar; biçimlendirilmiş, dondurulmuş başlık, auto-filter.
DXF: ezdxf ile katmanlı kolon şeması/boru güzergâhı/semboller. LISP: AutoCAD'de çizim üreten .lsp.
CSV: koordinat/etiket veri köprüsü. SVG: teknik şema (PNG gerekirse cairosvg ile).
`scripts/generate_examples.py`: `data/examples/` içindeki 2 projeyi çalıştırıp gerçek çıktıları
`outputs/examples/<proje>/<senaryo>/<tarih>/` altına yazar ve çalıştırılabilir olmalı.

## 9. API ve arayüz (Byte-C)

Endpoint'ler: `GET /` (index.html), `GET /static/...`, `GET /api/health`, `GET /api/modules`,
`POST /api/calculate` (`{module, inputs, scenario}` → CalculationResult), `POST /api/report`
(`{format, ...}` → üretilen dosya), `GET /api/templates`, `GET /api/materials`, `GET /api/scenarios`,
`POST /api/scenario`. `app/main.py` yalnızca `app.api` router'larını bağlar ve static/templates mount eder.
Arayüz: Tailwind CDN + Chart.js CDN; sol proje ağacı, orta sekmeli form, sağ canlı önizleme kartları
ve grafikler; üst bar (proje/senaryo, Hesapla, Rapor Üret, CAD Aktar, birim seçici).
Tüm kullanıcı metinleri `frontend/static/lang/tr.json` dosyasından yüklenir (HTML/JS'de gömülü metin yok).

## 10. Veri (Atlas — constants/standards hariç)

- `data/templates/` → en az 2 şablon JSON (3 katlı konut sıhhi, 500 m² ofis havalandırma)
- `data/materials/` → boru, fitting, vana, pompa, fan, radyatör kütüphaneleri JSON
- `data/examples/` → en az 2 örnek proje JSON; `Project` şemasına UYAR (meta + scenarios)
- `README.md`, `ARCHITECTURE.md` (mermaid diyagram + veri akışı), `CHANGELOG.md`

## 11. Testler (Byte-B)

`tests/conftest.py` proje kökünü `sys.path`'e ekler. Her calc modülü için en az 3 test: tipik,
sınır, hatalı girdi. Ayrıca `tests/test_units.py` ve `tests/test_services.py`.
Gerçek çıktı okunmadan "geçti" yazılmaz; test/uydurma veri üretilmez.

## 12. Teslim raporu

Her ajan kendi alanında yaptıklarını, çalıştırdığı gerçek komut çıktısını ve eksiklerini döndürür.
Alfred (Şef'e) verilenleri kendi komutlarıyla DOĞRULAR; ajan öz-bildirimi kanıt sayılmaz.
