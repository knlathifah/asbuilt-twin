from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import ezdxf
from ezdxf.entities import DXFGraphic
from shapely.geometry import LineString, Point, Polygon

from .models import CadEntity

SUPPORTED = ("LINE", "LWPOLYLINE", "POLYLINE", "INSERT", "POINT")


def _geometry(entity: DXFGraphic):
    kind = entity.dxftype()
    if kind == "LINE":
        s, e = entity.dxf.start, entity.dxf.end
        return LineString([(s.x, s.y), (e.x, e.y)])
    if kind == "LWPOLYLINE":
        pts = [(x, y) for x, y, *_ in entity.get_points()]
        if entity.closed and len(pts) >= 3:
            return Polygon(pts)
        return LineString(pts) if len(pts) >= 2 else None
    if kind == "POLYLINE":
        pts = [(v.dxf.location.x, v.dxf.location.y) for v in entity.vertices]
        if entity.is_closed and len(pts) >= 3:
            return Polygon(pts)
        return LineString(pts) if len(pts) >= 2 else None
    if kind == "INSERT":
        p = entity.dxf.insert
        return Point(p.x, p.y)
    if kind == "POINT":
        p = entity.dxf.location
        return Point(p.x, p.y)
    return None


def read_dxf(path: str | Path) -> list[CadEntity]:
    """Read model-space entities. DWG must be converted to DXF first (FME or ODA File Converter)."""
    path = Path(path)
    doc = ezdxf.readfile(path)
    return list(_iter_entities(doc, path.name))


def _iter_entities(doc, source_name: str) -> Iterator[CadEntity]:
    for entity in doc.modelspace():
        if entity.dxftype() not in SUPPORTED:
            continue
        geom = _geometry(entity)
        if geom is None or geom.is_empty:
            continue
        attribs: dict[str, str] = {}
        if entity.dxftype() == "INSERT":
            attribs = {a.dxf.tag.upper(): a.dxf.text.strip() for a in entity.attribs}
        yield CadEntity(
            source_file=source_name,
            handle=entity.dxf.handle,
            layer=entity.dxf.layer,
            dxftype=entity.dxftype(),
            geometry=geom,
            block_attribs=attribs,
        )
