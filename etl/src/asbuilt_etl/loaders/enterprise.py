"""Pushes published features to hosted feature layers on ArcGIS Enterprise. Not run in CI."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

import shapely
from pyproj import Transformer
from shapely.geometry import mapping

from ..pipeline import RunResult
from ..settings import EnterpriseSettings, MissingSetting

log = logging.getLogger(__name__)

BATCH_SIZE = 500
TARGETS_FILE = Path(__file__).resolve().parents[3] / "config" / "targets.json"


def _sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


class EnterpriseLoader:
    """Replaces features drawing by drawing.

    New features are added first and the previous version of each drawing is deleted only after
    every add succeeded. If anything fails, the features added in this run are removed again, so
    the service never ends up empty or half-loaded.
    """

    def __init__(self, settings: EnterpriseSettings, targets: dict[str, str]) -> None:
        for fc, url in targets.items():
            if not url.startswith("https://"):
                raise MissingSetting(f"target URL for {fc} must use https")
        self.settings = settings
        self.targets = targets

    @classmethod
    def from_env(cls) -> EnterpriseLoader:
        path = Path(os.environ.get("ARCGIS_TARGETS_FILE", TARGETS_FILE))
        if not path.exists():
            raise MissingSetting(f"{path} not found; copy config/targets.example.json and fill in layer URLs")
        return cls(EnterpriseSettings.from_env(), json.loads(path.read_text("utf-8")))

    def load(self, result: RunResult) -> None:
        from arcgis.features import FeatureLayer
        from arcgis.gis import GIS

        gis = GIS(
            self.settings.portal_url,
            self.settings.username,
            self.settings.password.reveal(),
            verify_cert=True,
        )
        to_wgs84 = Transformer.from_crs(result.config.source_crs, "EPSG:4326", always_xy=True)
        source_filter = " OR ".join(f"source_ref LIKE {_sql_literal(s + '#%')}" for s in result.sources)

        for fc, url in self.targets.items():
            layer = FeatureLayer(url, gis=gis)
            old_ids = layer.query(where=source_filter, return_ids_only=True).get("objectIds") or []
            rows = [f for f in result.published if f.feature_class == fc]
            added: list[int] = []
            try:
                for start in range(0, len(rows), BATCH_SIZE):
                    adds = [
                        {
                            "geometry": _esri_geometry(
                                mapping(shapely.transform(f.geometry, to_wgs84.transform, interleaved=False))
                            ),
                            "attributes": {**f.attributes, "source_ref": f.source_ref},
                        }
                        for f in rows[start : start + BATCH_SIZE]
                    ]
                    response = layer.edit_features(adds=adds, rollback_on_failure=True)
                    added += [r["objectId"] for r in response.get("addResults", []) if r.get("success")]
                    if len(added) != start + len(adds):
                        raise RuntimeError(f"{fc}: the service rejected part of batch {start // BATCH_SIZE}")
                for start in range(0, len(old_ids), BATCH_SIZE):
                    layer.edit_features(deletes=old_ids[start : start + BATCH_SIZE])
            except Exception:
                for start in range(0, len(added), BATCH_SIZE):
                    layer.edit_features(deletes=added[start : start + BATCH_SIZE])
                raise
            log.info("%s: added %d, replaced %d", fc, len(added), len(old_ids))


def _esri_geometry(geojson: dict) -> dict:
    sr = {"wkid": 4326}
    kind, coords = geojson["type"], geojson["coordinates"]
    if kind == "Point":
        return {"x": coords[0], "y": coords[1], "spatialReference": sr}
    if kind == "LineString":
        return {"paths": [coords], "spatialReference": sr}
    if kind == "Polygon":
        return {"rings": coords, "spatialReference": sr}
    raise ValueError(f"unsupported geometry {kind}")
