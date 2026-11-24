"""TesisatMEP için özel hata sınıfları.

Doğrulama ve hesaplama hataları aynı zamanda ValueError'dan türetilir;
böylece standart Python hata yakalama kalıplarıyla da uyumlu kalırlar.
"""
from __future__ import annotations

__all__: list[str] = [
    "TesisatError", "ValidationError", "CalculationError", "ExportError",
]


class TesisatError(Exception):
    """Tüm proje hatalarının ortak kök sınıfı."""


class ValidationError(TesisatError, ValueError):
    """Girdi doğrulaması sırasında oluşan hata."""


class CalculationError(TesisatError, ValueError):
    """Hesaplama veya birim dönüşümü sırasında oluşan hata."""


class ExportError(TesisatError, RuntimeError):
    """Dosya üretimi sırasında oluşan hata."""
