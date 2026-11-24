"""API paketi: HTTP yönlendiricilerini dışa sunar."""

from app.api.routes import api_router, page_router

__all__ = ["api_router", "page_router"]
