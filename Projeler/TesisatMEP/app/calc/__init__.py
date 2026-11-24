"""Hesaplama modülleri paketi: hesaplayıcı sınıflarının tek giriş noktası."""
from __future__ import annotations

from app.calc.diger import DigerCalculator
from app.calc.dogalgaz import DogalgazCalculator
from app.calc.havalandirma import HavalandirmaCalculator
from app.calc.isitma import IsitmaCalculator
from app.calc.sihhi import SihhiCalculator
from app.calc.sogutma import SogutmaCalculator
from app.calc.yangin import YanginCalculator

__all__: list[str] = [
    "SihhiCalculator",
    "IsitmaCalculator",
    "HavalandirmaCalculator",
    "YanginCalculator",
    "DogalgazCalculator",
    "SogutmaCalculator",
    "DigerCalculator",
]
