import sys
import types

import pytest

from asbuilt_etl.loaders.enterprise import EnterpriseLoader
from asbuilt_etl.settings import EnterpriseSettings, MissingSetting, Secret


class FakeLayer:
    instances: list["FakeLayer"] = []
    reject_after = None

    def __init__(self, url, gis=None):
        self.rows = {1: "district7_asbuilt.dxf#OLD"}
        self.next_id = 100
        FakeLayer.instances.append(self)

    def query(self, where, return_ids_only):
        return {"objectIds": list(self.rows)}

    def edit_features(self, adds=None, deletes=None, rollback_on_failure=False):
        results = []
        for a in adds or []:
            ok = FakeLayer.reject_after is None or self.next_id - 100 < FakeLayer.reject_after
            if ok:
                self.rows[self.next_id] = a["attributes"]["source_ref"]
                results.append({"objectId": self.next_id, "success": True})
                self.next_id += 1
            else:
                results.append({"success": False})
        for oid in deletes or []:
            self.rows.pop(oid, None)
        return {"addResults": results}


@pytest.fixture
def fake_arcgis(monkeypatch):
    FakeLayer.instances = []
    FakeLayer.reject_after = None
    features = types.ModuleType("arcgis.features")
    features.FeatureLayer = FakeLayer
    gis = types.ModuleType("arcgis.gis")
    gis.GIS = lambda *a, **k: object()
    monkeypatch.setitem(sys.modules, "arcgis", types.ModuleType("arcgis"))
    monkeypatch.setitem(sys.modules, "arcgis.features", features)
    monkeypatch.setitem(sys.modules, "arcgis.gis", gis)


def _loader():
    settings = EnterpriseSettings("https://gis.example.com/portal", "svc", Secret("x"))
    return EnterpriseLoader(
        settings, {"Valve": "https://gis.example.com/server/rest/services/x/FeatureServer/1"}
    )


def test_replaces_old_rows_only_after_adds_succeed(fake_arcgis, sample_result):
    _loader().load(sample_result)
    layer = FakeLayer.instances[0]
    assert 1 not in layer.rows
    assert len(layer.rows) == sum(1 for f in sample_result.published if f.feature_class == "Valve")


def test_failed_add_rolls_back_and_keeps_old_rows(fake_arcgis, sample_result):
    FakeLayer.reject_after = 3
    with pytest.raises(RuntimeError, match="rejected"):
        _loader().load(sample_result)
    assert FakeLayer.instances[0].rows == {1: "district7_asbuilt.dxf#OLD"}


def test_plain_http_target_is_refused():
    settings = EnterpriseSettings("https://gis.example.com/portal", "svc", Secret("x"))
    with pytest.raises(MissingSetting, match="https"):
        EnterpriseLoader(settings, {"Valve": "http://gis.example.com/FeatureServer/1"})
