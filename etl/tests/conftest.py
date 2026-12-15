from pathlib import Path

import pytest

from asbuilt_etl.config import load_config
from asbuilt_etl.pipeline import run

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "etl" / "config" / "pipeline.yaml"
SAMPLE = ROOT / "data" / "samples" / "district7_asbuilt.dxf"


@pytest.fixture(scope="session")
def config():
    return load_config(CONFIG)


@pytest.fixture(scope="session")
def sample_result(config):
    return run([SAMPLE], config)
