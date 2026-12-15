import json

from shapely.geometry import LineString, Point

from asbuilt_etl.cli import main
from asbuilt_etl.models import CadEntity
from asbuilt_etl.transform import transform
from asbuilt_etl.validate import check_connectivity


def _entity(layer, geom, **attribs):
    return CadEntity(
        "t.dxf", "1A", layer, "INSERT" if geom.geom_type == "Point" else "LWPOLYLINE", geom, attribs
    )


def test_sample_catches_every_seeded_defect(sample_result):
    rules = {i.rule for i in sample_result.issues}
    assert {
        "missing_attribute",
        "domain",
        "duplicate_id",
        "range",
        "outside_extent",
        "dangle",
        "unmapped_layer",
    } <= rules


def test_sample_passes_gate_with_quarantine(sample_result):
    assert sample_result.passed
    assert len(sample_result.quarantined) == 6
    assert all(not f.quarantined for f in sample_result.published)


def test_layer_group_becomes_typed_attribute(config):
    features, issues = transform([_entity("DC-PIPE-SUPPLY-DN600", LineString([(0, 0), (1, 0)]))], config)
    assert not issues
    assert features[0].attributes == {"flow": "SUPPLY", "diameter_mm": 600}


def test_wrong_geometry_is_rejected(config):
    features, issues = transform([_entity("DC-PIPE-SUPPLY-DN600", Point(0, 0))], config)
    assert features == []
    assert issues[0].rule == "geometry_type"


def test_block_attribute_type_error(config):
    ets = _entity("DC-ETS", Point(0, 0), ASSET_ID="E1", BUILDING="B", CAPACITY_RT="lots")
    features, issues = transform([ets], config)
    assert features[0].quarantined
    assert issues[0].rule == "type_mismatch"


def test_connectivity_uses_tolerance(config):
    features, _ = transform(
        [
            _entity("DC-PIPE-SUPPLY-DN600", LineString([(0, 0), (10, 0)])),
            _entity("DC-PIPE-SUPPLY-DN600", LineString([(10.3, 0), (20, 0)])),
        ],
        config,
    )
    issues = check_connectivity(features, tolerance=0.5)
    assert {i.location for i in issues} == {(0.0, 0.0), (20.0, 0.0)}


def test_cli_writes_deterministic_output(tmp_path, capsys):
    from conftest import CONFIG, SAMPLE

    args = ["--config", str(CONFIG), "--input", str(SAMPLE), "--workers", "1"]
    assert main([*args, "--out", str(tmp_path / "a")]) == 0
    assert main([*args, "--out", str(tmp_path / "b")]) == 0
    for f in (tmp_path / "a").iterdir():
        assert f.read_bytes() == (tmp_path / "b" / f.name).read_bytes()
    report = json.loads((tmp_path / "a" / "run_report.json").read_text())
    assert report["passed"] is True
    assert "generated_at" not in report


def test_cli_rejects_missing_input(tmp_path):
    from conftest import CONFIG

    assert main(["--config", str(CONFIG), "--input", str(tmp_path / "none*.dxf")]) == 2


def test_connectivity_ignores_quarantined_features(config):
    from asbuilt_etl.validate import validate

    features, _ = transform(
        [
            _entity("DC-PIPE-SUPPLY-DN600", LineString([(315000, 2755000), (315010, 2755000)])),
            _entity("DC-PIPE-SUPPLY-DN2000", LineString([(315010, 2755000), (315020, 2755000)])),
        ],
        config,
    )
    dangles = [i for i in validate(features, config) if i.rule == "dangle"]
    assert (315010.0, 2755000.0) in {i.location for i in dangles}
