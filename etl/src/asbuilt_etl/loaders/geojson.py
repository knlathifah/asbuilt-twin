from __future__ import annotations

import json
from pathlib import Path

import shapely
from pyproj import Transformer
from shapely.geometry import mapping

from ..pipeline import RunResult

PRECISION = 7


def _round(obj):
    if isinstance(obj, float):
        return round(obj, PRECISION)
    if isinstance(obj, (list, tuple)):
        return [_round(v) for v in obj]
    if isinstance(obj, dict):
        return {k: _round(v) for k, v in obj.items()}
    return obj


def _write(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", "utf-8")


class GeoJSONLoader:
    """Writes deterministic output (no timestamps) so CI can diff it against the committed copy."""

    def __init__(self, out_dir: Path) -> None:
        self.out_dir = out_dir

    def load(self, result: RunResult) -> None:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        to_web = Transformer.from_crs(result.config.source_crs, result.config.web_crs, always_xy=True)

        def geom(g):
            return _round(mapping(shapely.transform(g, to_web.transform, interleaved=False)))

        classes = sorted({f.feature_class for f in result.features})
        for fc in classes:
            rows = sorted((f for f in result.published if f.feature_class == fc), key=lambda f: f.source_ref)
            _write(
                self.out_dir / f"{fc}.geojson",
                {
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "geometry": geom(f.geometry),
                            "properties": {**f.attributes, "source_ref": f.source_ref},
                        }
                        for f in rows
                    ],
                },
            )

        issue_features = []
        for i in result.issues:
            if i.location is None:
                continue
            x, y = to_web.transform(*i.location)
            issue_features.append(
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": _round([x, y])},
                    "properties": {
                        "rule": i.rule,
                        "severity": i.severity,
                        "message": i.message,
                        "feature_class": i.feature_class,
                        "source_ref": i.source_ref,
                    },
                }
            )
        _write(self.out_dir / "qa_issues.geojson", {"type": "FeatureCollection", "features": issue_features})
        _write(self.out_dir / "run_report.json", {**result.summary(), "layers": classes})
