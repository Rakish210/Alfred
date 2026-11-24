"""Birim dönüşümleri testleri (tablo data/constants/units.json)."""
from __future__ import annotations

import pytest

from app.core.errors import CalculationError
from app.core.units import convert


def test_length_conversion() -> None:
    assert convert(1.0, "length", "m", "cm") == pytest.approx(100.0)
    assert convert(1000.0, "length", "mm", "m") == pytest.approx(1.0)


def test_pressure_and_flow_conversion() -> None:
    assert convert(1.0, "pressure", "bar", "Pa") == pytest.approx(100000.0)
    assert convert(1.0, "flow", "m3/s", "L/s") == pytest.approx(1000.0)


def test_temperature_offset_conversion() -> None:
    assert convert(0.0, "temperature", "C", "K") == pytest.approx(273.15)
    assert convert(100.0, "temperature", "C", "F") == pytest.approx(212.0)


def test_power_and_velocity_conversion() -> None:
    assert convert(1.0, "power", "kW", "W") == pytest.approx(1000.0)
    assert convert(3.6, "velocity", "m/s", "m/h") == pytest.approx(12960.0)
    assert convert(100.0, "velocity", "cm/s", "m/s") == pytest.approx(1.0)


def test_same_unit_returns_value() -> None:
    assert convert(7.5, "length", "m", "m") == pytest.approx(7.5)


def test_invalid_quantity_raises() -> None:
    with pytest.raises(CalculationError):
        convert(1.0, "unknown", "m", "cm")


def test_invalid_unit_pair_raises() -> None:
    with pytest.raises(CalculationError):
        convert(1.0, "length", "m", "furlong")
