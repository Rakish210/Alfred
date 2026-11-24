"""HTTP arayüz katmanı.

İstekleri yalnızca doğrular ve ``app.services`` katmanına devreder.
Hesaplama, doğrulama ve dosya üretimi bu modülde yapılmaz.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

if TYPE_CHECKING:  # yalnızca tip denetimi için; çalışma anında import yok
    from app.schemas.common import CalculationResult
    from app.schemas.project import Project

# app/api/routes.py -> app/api -> app -> proje kökü
ROOT: Path = Path(__file__).resolve().parents[2]
DATA_DIR: Path = ROOT / "data"
OUTPUTS_DIR: Path = ROOT / "outputs"
TEMPLATES_DIR: Path = ROOT / "frontend" / "templates"

FORMATLAR: frozenset[str] = frozenset({"pdf", "excel", "dxf", "lisp", "svg", "csv"})

api_router = APIRouter(prefix="/api", tags=["TesisatMEP API"])
page_router = APIRouter(tags=["Arayüz"])
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


# ---------------------------------------------------------------------------
# İstek gövdeleri
# ---------------------------------------------------------------------------
class CalculateRequest(BaseModel):
    """Hesaplama isteği gövdesi."""

    module: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    scenario: str = "default"
    units: str = "SI"


class ReportRequest(BaseModel):
    """Rapor üretme isteği gövdesi."""

    format: str
    project: dict[str, Any] = Field(default_factory=dict)
    results: dict[str, dict[str, Any]] = Field(default_factory=dict)


class ScenarioRequest(BaseModel):
    """Senaryo ekleme isteği gövdesi."""

    name: str
    module: str
    inputs: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Uygulamaya bağlı çalışma alanı (modül düzeyinde değişken durum yok)
# ---------------------------------------------------------------------------
@dataclass
class Workspace:
    """İstekler arası proje ve sonuçları tutan, uygulamaya bağlı alan."""

    project: "Project"
    results: dict[str, "CalculationResult"] = field(default_factory=dict)


def _yeni_workspace() -> Workspace:
    """Boş bir projeyle çalışma alanı oluşturur."""
    from app.schemas.project import Project, ProjectMeta

    meta = ProjectMeta(
        name="TesisatMEP",
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    return Workspace(project=Project(meta=meta))


def get_workspace(request: Request) -> Workspace:
    """İstek bağlamından çalışma alanını alır; yoksa oluşturur."""
    state = request.app.state
    if not hasattr(state, "workspace"):
        state.workspace = _yeni_workspace()
    return state.workspace


def _proje_olustur(veri: dict[str, Any]) -> "Project":
    """İstemciden gelen sözlükten doğrulanmış Project üretir."""
    from app.schemas.project import Project

    if not veri:
        return _yeni_workspace().project
    return Project.model_validate(veri)


def _json_dizin(dizin: Path) -> list[dict[str, Any]]:
    """Bir dizindeki JSON dosyalarını okur, bozuk olanları atlar."""
    if not dizin.is_dir():
        return []
    bulunanlar: list[dict[str, Any]] = []
    for dosya in sorted(dizin.glob("*.json")):
        try:
            veri = json.loads(dosya.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(veri, dict):
            bulunanlar.append(veri)
        elif isinstance(veri, list):
            bulunanlar.extend(v for v in veri if isinstance(v, dict))
    return bulunanlar


# ---------------------------------------------------------------------------
# Sayfa
# ---------------------------------------------------------------------------
@page_router.get("/", include_in_schema=False, response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    """Tek sayfalık kullanıcı arayüzünü sunar."""
    return templates.TemplateResponse(request=request, name="index.html")


# ---------------------------------------------------------------------------
# Sistem ve veri uçları
# ---------------------------------------------------------------------------
@api_router.get("/health")
def saglik() -> dict[str, str]:
    """Servis durumunu bildirir."""
    return {"status": "ok", "service": "tesisatmep", "version": "1.0.0"}


@api_router.get("/modules")
def modullar() -> list[str]:
    """Kullanılabilir hesaplama modüllerini döndürür."""
    from app.services.calculation import CalculationService

    return list(CalculationService().list_modules())


@api_router.get("/templates")
def sablonlar() -> list[dict[str, Any]]:
    """Hazır proje şablonlarını listeler."""
    return _json_dizin(DATA_DIR / "templates")


@api_router.get("/materials")
def malzemeler() -> list[dict[str, Any]]:
    """Malzeme kütüphanelerini listeler."""
    return _json_dizin(DATA_DIR / "materials")


# ---------------------------------------------------------------------------
# Hesaplama ve senaryo uçları
# ---------------------------------------------------------------------------
@api_router.post("/calculate")
def hesapla(
    istek: CalculateRequest,
    calisma: Workspace = Depends(get_workspace),
) -> Any:
    """Bir modülü çalıştırır ve hesap sonucunu döndürür."""
    from app.services.calculation import CalculationService

    sonuc = CalculationService().run(istek.module, istek.inputs, istek.scenario)
    calisma.project.meta.assumptions["units"] = istek.units
    calisma.results[istek.scenario] = sonuc
    return sonuc


@api_router.get("/scenarios")
def senaryolar(calisma: Workspace = Depends(get_workspace)) -> list[dict[str, Any]]:
    """Çalışma alanındaki senaryoları listeler."""
    return [senaryo.model_dump() for senaryo in calisma.project.scenarios.values()]


@api_router.post("/scenario")
def senaryo_ekle(
    istek: ScenarioRequest,
    calisma: Workspace = Depends(get_workspace),
) -> Any:
    """Projeye senaryo ekler ve güncel projeyi döndürür."""
    from app.services.scenario import ScenarioService

    calisma.project = ScenarioService().add(
        calisma.project, istek.name, istek.module, istek.inputs
    )
    return calisma.project


# ---------------------------------------------------------------------------
# Rapor ucu
# ---------------------------------------------------------------------------
@api_router.post("/report")
def rapor(istek: ReportRequest) -> FileResponse:
    """Seçilen biçimde rapor dosyası üretir ve indirme olarak döndürür."""
    from app.schemas.common import CalculationResult
    from app.services.report import ReportService

    fmt = istek.format.strip().lower()
    if fmt not in FORMATLAR:
        raise HTTPException(status_code=400, detail="unsupported_format")

    proje = _proje_olustur(istek.project)
    sonuclar = {
        ad: CalculationResult.model_validate(veri)
        for ad, veri in istek.results.items()
    }
    try:
        cikti = ReportService().export(proje, sonuclar, fmt, OUTPUTS_DIR)
    except Exception as exc:  # dışa aktarma katmanı hataları HTTP'ye çevrilir
        raise HTTPException(status_code=500, detail=f"report_error: {exc}") from exc
    return FileResponse(path=cikti, filename=cikti.name)
