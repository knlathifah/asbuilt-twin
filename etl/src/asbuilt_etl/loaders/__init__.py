from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from ..pipeline import RunResult


class Loader(Protocol):
    def load(self, result: RunResult) -> None: ...


def build_loader(name: str, out_dir: Path) -> Loader:
    """Optional loaders import their vendor SDK lazily so CI only needs open-source packages."""
    factories: dict[str, Callable[[], Loader]] = {
        "geojson": lambda: _geojson(out_dir),
        "filegdb": lambda: _filegdb(out_dir),
        "enterprise": _enterprise,
        "oracle-audit": _oracle,
    }
    if name not in factories:
        raise ValueError(f"unknown loader {name!r}; choose from {sorted(factories)}")
    return factories[name]()


def _geojson(out_dir: Path) -> Loader:
    from .geojson import GeoJSONLoader

    return GeoJSONLoader(out_dir)


def _filegdb(out_dir: Path) -> Loader:
    from .filegdb import FileGDBLoader

    return FileGDBLoader(out_dir / "asbuilt.gdb")


def _enterprise() -> Loader:
    from .enterprise import EnterpriseLoader

    return EnterpriseLoader.from_env()


def _oracle() -> Loader:
    from .oracle import OracleAuditLoader

    return OracleAuditLoader.from_env()
