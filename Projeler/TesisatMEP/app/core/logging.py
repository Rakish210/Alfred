"""Merkezi logging kurulumu.

İçe aktarma sırasında kök logger değiştirilmez; yapılandırma açıkça çağrılır.
"""
from __future__ import annotations

import logging

from app.core.constants import APP_NAME

__all__: list[str] = ["configure_logging", "get_logger"]


def configure_logging(level: str = "INFO", fmt: str = "%(asctime)s %(levelname)s %(name)s: %(message)s") -> None:
    """Kök logger'ı verilen seviye ve biçimle yapılandırır."""
    handler: logging.StreamHandler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(fmt))
    root: logging.Logger = logging.getLogger()
    root.setLevel(level.upper())
    root.handlers.clear()
    root.addHandler(handler)


def get_logger(name: str = APP_NAME) -> logging.Logger:
    """İsimli modül logger'ını döndürür."""
    return logging.getLogger(name)
