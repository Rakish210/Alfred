"""FastAPI uygulama giriş noktası.

Bu modül yalnızca yönlendiricileri bağlar ve statik/şablon dizinlerini mount eder.
Hesaplama, doğrulama ve çıktı mantığı app.services katmanındadır; burada iş mantığı yoktur.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api import api_router, page_router

# app/main.py -> app -> proje kökü
ROOT: Path = Path(__file__).resolve().parents[1]
STATIC_DIR: Path = ROOT / "frontend" / "static"

app = FastAPI(title="TesisatMEP", version="1.0.0")
app.include_router(page_router)
app.include_router(api_router)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _router_yollarini_ac() -> None:
    """Gecikmeli bağlanan router'ları düz yollarla değiştirir.

    FastAPI 0.165 sürümünde ``include_router`` çağrısı ``_IncludedRouter``
    sarmalayıcısı ekler; bu nesnenin ``path`` özniteliği yoktur. Sözleşmedeki
    rota listesi sorgusu ve OpenAPI düz yolları görmesi için sarmalayıcılar
    kendi rotalarıyla değiştirilir. İş mantığı içermez, yalnızca bağlama işlemidir.
    """
    duz: list = []
    for rota in app.router.routes:
        kaynak = getattr(rota, "original_router", None)
        if kaynak is not None and getattr(rota, "path", None) is None:
            duz.extend(kaynak.routes)
        else:
            duz.append(rota)
    app.router.routes = duz
    yenile = getattr(app.router, "_mark_routes_changed", None)
    if callable(yenile):
        yenile()


_router_yollarini_ac()
