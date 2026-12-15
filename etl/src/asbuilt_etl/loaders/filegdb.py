"""File geodatabase loader. Needs ArcGIS Pro's Python (arcpy); not run in CI."""

from __future__ import annotations

from pathlib import Path

from ..pipeline import RunResult

_ARCPY_GEOM = {"point": "POINT", "line": "POLYLINE", "polygon": "POLYGON"}
_ARCPY_FIELD = {"str": ("TEXT", 255), "int": ("LONG", None), "float": ("DOUBLE", None)}


class FileGDBLoader:
    """Replaces each drawing's rows inside one edit session, so a failure rolls everything back."""

    def __init__(self, gdb_path: Path) -> None:
        try:
            import arcpy  # noqa: F401
        except ImportError as exc:
            raise RuntimeError(
                "the filegdb loader needs arcpy; run it from the ArcGIS Pro Python environment"
            ) from exc
        self.gdb_path = gdb_path

    def _ensure_schema(self, result: RunResult) -> None:
        import arcpy

        if not arcpy.Exists(str(self.gdb_path)):
            arcpy.management.CreateFileGDB(str(self.gdb_path.parent), self.gdb_path.name)
        sr = arcpy.SpatialReference(int(result.config.source_crs.split(":")[1]))
        for rule in result.config.layers:
            fc_path = str(self.gdb_path / rule.feature_class)
            if arcpy.Exists(fc_path):
                continue
            arcpy.management.CreateFeatureclass(
                str(self.gdb_path), rule.feature_class, _ARCPY_GEOM[rule.geometry], spatial_reference=sr
            )
            for attr in rule.attributes:
                ftype, length = _ARCPY_FIELD[attr.type]
                arcpy.management.AddField(fc_path, attr.name, ftype, field_length=length)
            arcpy.management.AddField(fc_path, "source_ref", "TEXT", field_length=255)
            arcpy.management.AddIndex(fc_path, ["source_ref"], "source_ref_ix")

    def load(self, result: RunResult) -> None:
        import arcpy

        self._ensure_schema(result)
        sources = [s.replace("'", "''") for s in result.sources]
        where = " OR ".join(f"source_ref LIKE '{s}#%'" for s in sources)  # noqa: S608 - quotes escaped above

        with arcpy.da.Editor(str(self.gdb_path)):
            for rule in result.config.layers:
                fc_path = str(self.gdb_path / rule.feature_class)
                with arcpy.da.UpdateCursor(fc_path, ["OID@"], where_clause=where) as cursor:
                    for _ in cursor:
                        cursor.deleteRow()

                names = [a.name for a in rule.attributes]
                rows = [f for f in result.published if f.feature_class == rule.feature_class]
                with arcpy.da.InsertCursor(fc_path, ["SHAPE@WKT", *names, "source_ref"]) as cursor:
                    for f in rows:
                        cursor.insertRow(
                            [f.geometry.wkt, *(f.attributes.get(n) for n in names), f.source_ref]
                        )
