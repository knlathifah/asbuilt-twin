"""Generate the fictional District 7 as-built drawing used for the demo and tests.

The drawing is deliberately imperfect: it carries the defects a QA gate should catch
(missing IDs, duplicates, a wrong domain value, a dangle, a misplaced block, an unmapped layer).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import ezdxf

X0, Y0 = 315000.0, 2755000.0
TRUNK_SUPPLY_Y = Y0 + 30
TRUNK_RETURN_Y = Y0 + 24
BRANCH_XS = [X0 + 300 + 360 * i for i in range(5)]
ETS_YS = [Y0 + 300 + 300 * i for i in range(4)]
RETURN_OFFSET = 6.0


def _blocks(doc) -> None:
    valve = doc.blocks.new("VALVE")
    valve.add_circle((0, 0), 1.2)
    valve.add_line((-1.2, -1.2), (1.2, 1.2))
    for i, tag in enumerate(("ASSET_ID", "TYPE", "STATUS")):
        valve.add_attdef(tag, (2, -1.5 * i), dxfattribs={"height": 1.0})

    ets = doc.blocks.new("ETS")
    ets.add_lwpolyline([(-3, -3), (3, -3), (3, 3), (-3, 3)], close=True)
    for i, tag in enumerate(("ASSET_ID", "BUILDING", "CAPACITY_RT")):
        ets.add_attdef(tag, (4, -1.5 * i), dxfattribs={"height": 1.0})


def _layers(doc) -> None:
    colors = {
        "DC-PIPE-SUPPLY-DN800": 1,
        "DC-PIPE-RETURN-DN800": 5,
        "DC-PIPE-SUPPLY-DN400": 1,
        "DC-PIPE-RETURN-DN400": 5,
        "DC-PIPE-SUPPLY-DN150": 1,
        "DC-PIPE-RETURN-DN150": 5,
        "DC-PIPE-SUPPLY-DN2000": 1,
        "DC-VALVE": 3,
        "DC-ETS": 2,
        "DC-PLANT": 4,
        "TEXT-ANNO": 7,
        "DIM-GRID": 8,
        "SURVEY-TEMP": 6,
    }
    for name, color in colors.items():
        doc.layers.add(name, color=color)


def build(out: Path) -> None:
    doc = ezdxf.new("R2018", setup=True)
    doc.header["$INSUNITS"] = 6
    _layers(doc)
    _blocks(doc)
    msp = doc.modelspace()

    def pipe(layer, pts):
        msp.add_lwpolyline(pts, dxfattribs={"layer": layer})

    def valve(x, y, asset_id, vtype="ISOLATION", status="OPEN"):
        msp.add_blockref("VALVE", (x, y), dxfattribs={"layer": "DC-VALVE"}).add_auto_attribs(
            {"ASSET_ID": asset_id, "TYPE": vtype, "STATUS": status}
        )

    def ets(x, y, asset_id, building, capacity):
        msp.add_blockref("ETS", (x, y), dxfattribs={"layer": "DC-ETS"}).add_auto_attribs(
            {"ASSET_ID": asset_id, "BUILDING": building, "CAPACITY_RT": str(capacity)}
        )

    msp.add_lwpolyline(
        [(X0, Y0), (X0 + 80, Y0), (X0 + 80, Y0 + 60), (X0, Y0 + 60)],
        close=True,
        dxfattribs={"layer": "DC-PLANT"},
    )
    msp.add_text("DISTRICT 7 COOLING PLANT", dxfattribs={"layer": "TEXT-ANNO", "height": 4}).set_placement(
        (X0, Y0 + 66)
    )

    trunk_end = BRANCH_XS[-1] + 40
    pipe("DC-PIPE-SUPPLY-DN800", [(X0 + 80, TRUNK_SUPPLY_Y), (trunk_end, TRUNK_SUPPLY_Y)])
    pipe("DC-PIPE-RETURN-DN800", [(X0 + 80, TRUNK_RETURN_Y), (trunk_end, TRUNK_RETURN_Y)])
    valve(X0 + 120, TRUNK_SUPPLY_Y, "V-0001", "CONTROL")
    valve(X0 + 120, TRUNK_RETURN_Y, "V-0002", "CONTROL")
    valve(trunk_end, TRUNK_SUPPLY_Y, "V-0003", "AIR_RELEASE")
    valve(trunk_end, TRUNK_RETURN_Y, "V-0004", "AIR_RELEASE")

    ets_no = 0
    for b, x in enumerate(BRANCH_XS):
        xr = x + RETURN_OFFSET
        top = ETS_YS[-1]
        pipe("DC-PIPE-SUPPLY-DN400", [(x, TRUNK_SUPPLY_Y), (x, top)])
        pipe("DC-PIPE-RETURN-DN400", [(xr, TRUNK_RETURN_Y), (xr, top + 3)])
        valve(x, Y0 + 70, f"V-01{b}1")
        valve(xr, Y0 + 70, f"V-01{b}2")

        for k, y in enumerate(ETS_YS):
            ets_no += 1
            ex = x + 48
            pipe("DC-PIPE-SUPPLY-DN150", [(x, y), (ex, y)])
            return_end = (ex - 4, y + 3) if (b, k) == (2, 1) else (ex, y)
            pipe("DC-PIPE-RETURN-DN150", [(xr, y + 3), (ex - 2, y + 3), return_end])

            asset_id = f"ETS-{ets_no:03d}"
            if (b, k) == (1, 2):
                asset_id = ""
            ets(ex, y, asset_id, f"Block {chr(65 + b)}{k + 1}", 250 + 125 * k)

    valve(BRANCH_XS[3], Y0 + 120, "V-0150", "GATE")
    valve(BRANCH_XS[4] + 20, TRUNK_SUPPLY_Y, "V-0141")
    pipe("DC-PIPE-SUPPLY-DN2000", [(trunk_end, TRUNK_SUPPLY_Y), (trunk_end + 60, TRUNK_SUPPLY_Y)])
    ets(X0 + 9000, Y0 + 400, "ETS-099", "Block Z1", 400)

    for i in range(3):
        msp.add_line(
            (X0 + 200 + 50 * i, Y0 + 150), (X0 + 230 + 50 * i, Y0 + 180), dxfattribs={"layer": "SURVEY-TEMP"}
        )
    msp.add_line((X0, Y0 - 20), (trunk_end, Y0 - 20), dxfattribs={"layer": "DIM-GRID"})

    out.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
