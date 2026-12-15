from __future__ import annotations

from collections import defaultdict

from shapely.geometry import Point, box
from shapely.strtree import STRtree

from .config import PipelineConfig
from .models import Feature, Issue

NETWORK_LINE_CLASSES = ("ChilledWaterMain",)
NETWORK_NODE_CLASSES = ("Valve", "EnergyTransferStation", "CoolingPlant")


def _point(f: Feature) -> tuple[float, float]:
    p = f.geometry.representative_point()
    return (p.x, p.y)


def check_extent(features: list[Feature], config: PipelineConfig) -> list[Issue]:
    site = box(*config.site_extent)
    issues = []
    for f in features:
        if not site.contains(f.geometry):
            f.quarantined = True
            issues.append(
                Issue(
                    "outside_extent",
                    "error",
                    f"{f.feature_class} lies outside the site extent; check the drawing's base point",
                    f.source_ref,
                    f.feature_class,
                    _point(f),
                )
            )
    return issues


def check_unique(features: list[Feature], config: PipelineConfig) -> list[Issue]:
    issues = []
    for layer_rule in config.layers:
        for attr in (a for a in layer_rule.attributes if a.unique):
            groups: dict[object, list[Feature]] = defaultdict(list)
            for f in features:
                if f.feature_class == layer_rule.feature_class and f.attributes.get(attr.name):
                    groups[f.attributes[attr.name]].append(f)
            for value, dupes in groups.items():
                if len(dupes) < 2:
                    continue
                for f in dupes:
                    f.quarantined = True
                    issues.append(
                        Issue(
                            "duplicate_id",
                            "error",
                            f"{f.feature_class}.{attr.name}={value!r} appears {len(dupes)} times",
                            f.source_ref,
                            f.feature_class,
                            _point(f),
                        )
                    )
    return issues


def check_connectivity(features: list[Feature], tolerance: float) -> list[Issue]:
    """Flag pipe ends that touch nothing within tolerance. STRtree keeps this O(n log n)."""
    lines = [f for f in features if f.feature_class in NETWORK_LINE_CLASSES]
    nodes = [f for f in features if f.feature_class in NETWORK_NODE_CLASSES]
    targets = [f.geometry for f in lines] + [f.geometry for f in nodes]
    if not lines:
        return []
    tree = STRtree(targets)
    issues = []
    for i, f in enumerate(lines):
        coords = list(f.geometry.coords)
        for end in (coords[0], coords[-1]):
            probe = Point(end).buffer(tolerance)
            hits = [j for j in tree.query(probe, predicate="intersects") if j != i]
            if not hits:
                issues.append(
                    Issue(
                        "dangle",
                        "warning",
                        f"{f.feature_class} end at ({end[0]:.1f}, {end[1]:.1f}) connects to nothing "
                        f"within {tolerance} m",
                        f.source_ref,
                        f.feature_class,
                        (end[0], end[1]),
                    )
                )
    return issues


def validate(features: list[Feature], config: PipelineConfig) -> list[Issue]:
    issues = check_extent(features, config) + check_unique(features, config)
    # Connectivity is judged on what will actually be published, so a pipe that only touches a
    # quarantined feature is reported as the dangle it will become in GIS.
    publishable = [f for f in features if not f.quarantined]
    return issues + check_connectivity(publishable, config.snap_tolerance_m)
