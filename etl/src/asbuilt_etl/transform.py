from __future__ import annotations

import re
from typing import Any

from .config import AttributeRule, LayerRule, PipelineConfig
from .models import CadEntity, Feature, Issue

_GEOM_TYPES = {
    "point": ("Point",),
    "line": ("LineString",),
    "polygon": ("Polygon",),
}


def _anchor(entity: CadEntity) -> tuple[float, float]:
    p = entity.geometry.representative_point()
    return (p.x, p.y)


def _raw_value(rule: AttributeRule, entity: CadEntity, match: re.Match[str]) -> Any:
    if rule.source == "static":
        return rule.value
    if rule.source == "layer_group":
        return match.groupdict().get(rule.name)
    return entity.block_attribs.get((rule.tag or "").upper()) or None


def _cast(value: Any, kind: str) -> Any:
    if kind == "int":
        return int(str(value).strip())
    if kind == "float":
        return float(str(value).strip())
    return str(value).strip()


def map_entity(
    entity: CadEntity, layer_rule: LayerRule, match: re.Match[str]
) -> tuple[Feature | None, list[Issue]]:
    issues: list[Issue] = []
    fc = layer_rule.feature_class

    def issue(rule: str, message: str) -> None:
        issues.append(Issue(rule, "error", message, entity.ref, fc, _anchor(entity)))

    if entity.geometry.geom_type not in _GEOM_TYPES[layer_rule.geometry]:
        issue(
            "geometry_type",
            f"{entity.dxftype} on {entity.layer} is {entity.geometry.geom_type}, "
            f"{fc} expects {layer_rule.geometry}",
        )
        return None, issues

    if not entity.geometry.is_valid:
        issue("invalid_geometry", f"{fc} geometry is not valid (self-intersection or similar)")

    attrs: dict[str, Any] = {}
    for rule in layer_rule.attributes:
        raw = _raw_value(rule, entity, match)
        if raw in (None, ""):
            raw = rule.default
        if raw in (None, ""):
            if rule.required:
                issue("missing_attribute", f"{fc}.{rule.name} is required but empty")
            attrs[rule.name] = None
            continue
        try:
            value = _cast(raw, rule.type)
        except ValueError:
            issue("type_mismatch", f"{fc}.{rule.name}={raw!r} is not a valid {rule.type}")
            attrs[rule.name] = None
            continue
        if rule.domain and str(value).upper() not in rule.domain:
            issue("domain", f"{fc}.{rule.name}={value!r} not in {list(rule.domain)}")
        if rule.range and not (rule.range[0] <= float(value) <= rule.range[1]):
            issue("range", f"{fc}.{rule.name}={value} outside {list(rule.range)}")
        attrs[rule.name] = value.upper() if rule.domain and isinstance(value, str) else value

    feature = Feature(fc, entity.geometry, attrs, entity.ref, quarantined=bool(issues))
    return feature, issues


def transform(entities: list[CadEntity], config: PipelineConfig) -> tuple[list[Feature], list[Issue]]:
    features: list[Feature] = []
    issues: list[Issue] = []
    unmapped: dict[str, CadEntity] = {}

    for entity in entities:
        if config.is_ignored(entity.layer):
            continue
        matched = config.match_layer(entity.layer)
        if matched is None:
            unmapped.setdefault(entity.layer, entity)
            continue
        feature, entity_issues = map_entity(entity, *matched)
        issues.extend(entity_issues)
        if feature is not None:
            features.append(feature)

    for layer, sample in sorted(unmapped.items()):
        issues.append(
            Issue(
                "unmapped_layer",
                "warning",
                f"CAD layer {layer!r} has no mapping rule; its entities were skipped",
                sample.ref,
                None,
                _anchor(sample),
            )
        )
    return features, issues
