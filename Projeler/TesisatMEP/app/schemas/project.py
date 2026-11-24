"""Proje, senaryo ve proje üstverisi şemaları (CONTRACT v1 bölüm 3)."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

__all__: list[str] = ["ProjectMeta", "Scenario", "Project"]


class ProjectMeta(BaseModel):
    """Proje künyesi ve varsayımları."""

    name: str
    revision: str = "A"
    author: str = "Alfred"
    created_at: str
    assumptions: dict[str, Any] = Field(default_factory=dict)


class Scenario(BaseModel):
    """Tek bir hesaplama senaryosu."""

    name: str
    module: str
    inputs: dict[str, Any] = Field(default_factory=dict)


class Project(BaseModel):
    """Senaryoları ve aktif senaryo adını içeren proje kökü."""

    meta: ProjectMeta
    scenarios: dict[str, Scenario] = Field(default_factory=dict)
    active: str = "default"
