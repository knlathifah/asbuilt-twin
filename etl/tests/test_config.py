import pytest

from asbuilt_etl.config import ConfigError, load_config


def test_layer_patterns_extract_groups(config):
    rule, match = config.match_layer("DC-PIPE-RETURN-DN400")
    assert rule.feature_class == "ChilledWaterMain"
    assert match.group("diameter_mm") == "400"


def test_ignored_layers(config):
    assert config.is_ignored("DEFPOINTS")
    assert config.is_ignored("TEXT-ANNO")
    assert not config.is_ignored("DC-VALVE")


@pytest.mark.parametrize(
    "body, message",
    [
        ("layers: [{pattern: 'x', feature_class: A, geometry: blob}]", "geometry"),
        ("layers: [{pattern: '(', feature_class: A, geometry: point}]", "invalid regex"),
        ("layers: [{pattern: 'x', feature_class: 'A; drop', geometry: point}]", "valid table name"),
        (
            "layers: [{pattern: 'x', feature_class: A, geometry: point,"
            " attributes: {id: {source: block_attrib}}}]",
            "needs a tag",
        ),
    ],
)
def test_bad_config_fails_fast(tmp_path, body, message):
    path = tmp_path / "bad.yaml"
    path.write_text(f"source_crs: EPSG:32640\nsite_extent: [0, 0, 1, 1]\n{body}\n")
    with pytest.raises(ConfigError, match=message):
        load_config(path)
