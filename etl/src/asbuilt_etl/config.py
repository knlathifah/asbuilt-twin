from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import yaml

GeometryKind = Literal["point", "line", "polygon"]
AttrSource = Literal["layer_group", "block_attrib", "static"]


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class AttributeRule:
    name: str
    source: AttrSource
    tag: str | None = None
    value: Any = None
    type: Literal["str", "int", "float"] = "str"
    required: bool = False
    unique: bool = False
    default: Any = None
    domain: tuple[str, ...] | None = None
    range: tuple[float, float] | None = None


@dataclass(frozen=True)
class LayerRule:
    pattern: re.Pattern[str]
    feature_class: str
    geometry: GeometryKind
    attributes: tuple[AttributeRule, ...]


@dataclass(frozen=True)
class PipelineConfig:
    source_crs: str
    web_crs: str
    snap_tolerance_m: float
    max_error_rate: float
    site_extent: tuple[float, float, float, float]
    ignore_layers: tuple[re.Pattern[str], ...]
    layers: tuple[LayerRule, ...] = field(default_factory=tuple)

    def match_layer(self, layer: str) -> tuple[LayerRule, re.Match[str]] | None:
        for rule in self.layers:
            m = rule.pattern.match(layer)
            if m:
                return rule, m
        return None

    def is_ignored(self, layer: str) -> bool:
        return any(p.match(layer) for p in self.ignore_layers)


def _compile(pattern: str, where: str) -> re.Pattern[str]:
    try:
        return re.compile(pattern)
    except re.error as exc:
        raise ConfigError(f"{where}: invalid regex {pattern!r}: {exc}") from exc


def _attribute(name: str, raw: dict[str, Any], where: str) -> AttributeRule:
    source = raw.get("source")
    if source not in ("layer_group", "block_attrib", "static"):
        raise ConfigError(f"{where}.{name}: unknown source {source!r}")
    if source == "block_attrib" and not raw.get("tag"):
        raise ConfigError(f"{where}.{name}: block_attrib needs a tag")
    rng = raw.get("range")
    if rng is not None and (len(rng) != 2 or rng[0] > rng[1]):
        raise ConfigError(f"{where}.{name}: range must be [min, max]")
    return AttributeRule(
        name=name,
        source=source,
        tag=raw.get("tag"),
        value=raw.get("value"),
        type=raw.get("type", "str"),
        required=bool(raw.get("required", False)),
        unique=bool(raw.get("unique", False)),
        default=raw.get("default"),
        domain=tuple(raw["domain"]) if raw.get("domain") else None,
        range=tuple(rng) if rng else None,
    )


def load_config(path: str | Path) -> PipelineConfig:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: expected a mapping at the top level")

    layers: list[LayerRule] = []
    seen_classes: set[str] = set()
    for i, raw in enumerate(data.get("layers", [])):
        where = f"layers[{i}]"
        geometry = raw.get("geometry")
        if geometry not in ("point", "line", "polygon"):
            raise ConfigError(f"{where}: geometry must be point, line or polygon")
        fc = raw["feature_class"]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", fc):
            raise ConfigError(f"{where}: feature_class {fc!r} is not a valid table name")
        if fc in seen_classes:
            raise ConfigError(f"{where}: feature_class {fc!r} is mapped twice")
        seen_classes.add(fc)
        attrs = tuple(_attribute(name, spec, where) for name, spec in (raw.get("attributes") or {}).items())
        layers.append(LayerRule(_compile(raw["pattern"], where), fc, geometry, attrs))

    extent = data.get("site_extent")
    if not extent or len(extent) != 4:
        raise ConfigError("site_extent must be [minx, miny, maxx, maxy]")

    return PipelineConfig(
        source_crs=data["source_crs"],
        web_crs=data.get("web_crs", "EPSG:4326"),
        snap_tolerance_m=float(data.get("snap_tolerance_m", 0.5)),
        max_error_rate=float(data.get("max_error_rate", 0.0)),
        site_extent=tuple(float(v) for v in extent),  # type: ignore[arg-type]
        ignore_layers=tuple(_compile(p, "ignore_layers") for p in data.get("ignore_layers", [])),
        layers=tuple(layers),
    )
