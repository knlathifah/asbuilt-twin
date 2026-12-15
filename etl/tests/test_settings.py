import pytest

from asbuilt_etl.settings import EnterpriseSettings, MissingSetting, Secret


def test_secret_never_prints():
    s = Secret("hunter2")
    assert "hunter2" not in repr(s)
    assert "hunter2" not in f"{s}"
    assert s.reveal() == "hunter2"


def test_enterprise_requires_https(monkeypatch):
    monkeypatch.setenv("ARCGIS_PORTAL_URL", "http://gis.example.com/portal")
    monkeypatch.setenv("ARCGIS_USERNAME", "svc")
    monkeypatch.setenv("ARCGIS_PASSWORD", "x")
    with pytest.raises(MissingSetting, match="https"):
        EnterpriseSettings.from_env()


def test_missing_env_names_the_variable(monkeypatch):
    monkeypatch.delenv("ORACLE_DSN", raising=False)
    from asbuilt_etl.settings import OracleSettings

    with pytest.raises(MissingSetting, match="ORACLE_DSN"):
        OracleSettings.from_env()
