"""Doğrulama katmanı: girdi doğrulama ve sonuç çapraz kontrolü."""
from __future__ import annotations

from app.validation.crosscheck import crosscheck
from app.validation.validators import validate_input

__all__: list[str] = ["validate_input", "crosscheck"]
