from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from shapely.geometry.base import BaseGeometry

Severity = Literal["error", "warning"]


@dataclass(frozen=True)
class CadEntity:
    """One drawable entity as read from a CAD file, before any GIS mapping."""

    source_file: str
    handle: str
    layer: str
    dxftype: str
    geometry: BaseGeometry
    block_attribs: dict[str, str] = field(default_factory=dict)

    @property
    def ref(self) -> str:
        return f"{self.source_file}#{self.handle}"


@dataclass
class Feature:
    feature_class: str
    geometry: BaseGeometry
    attributes: dict[str, Any]
    source_ref: str
    quarantined: bool = False


@dataclass(frozen=True)
class Issue:
    rule: str
    severity: Severity
    message: str
    source_ref: str
    feature_class: str | None
    location: tuple[float, float] | None

    def sort_key(self) -> tuple[str, str, str]:
        return (self.source_ref, self.rule, self.message)
