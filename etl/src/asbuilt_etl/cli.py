from __future__ import annotations

import argparse
import glob
import json
import logging
import os
import sys
from pathlib import Path

from .config import ConfigError, load_config
from .loaders import build_loader
from .pipeline import run
from .settings import MissingSetting


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="asbuilt-etl", description="CAD as-built drawings to GIS layers")
    p.add_argument("--config", required=True, type=Path)
    p.add_argument("--input", required=True, action="append", help="DXF path or glob; repeatable")
    p.add_argument("--out", type=Path, default=Path("out"))
    p.add_argument(
        "--loader",
        action="append",
        default=None,
        help="geojson (default), filegdb, enterprise, oracle-audit; repeatable",
    )
    p.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    p.add_argument("--no-fail", action="store_true", help="exit 0 even when the QA gate fails")
    p.add_argument("-v", "--verbose", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    log = logging.getLogger("asbuilt_etl")

    paths = sorted({Path(p) for pattern in args.input for p in glob.glob(pattern, recursive=True)})
    try:
        config = load_config(args.config)
        result = run(paths, config, workers=args.workers)
        for name in args.loader or ["geojson"]:
            log.info("loading with %s", name)
            build_loader(name, args.out).load(result)
    except (ConfigError, MissingSetting, FileNotFoundError, RuntimeError) as exc:
        log.error("%s", exc)
        return 2

    print(json.dumps(result.summary(), indent=2))
    if not result.passed:
        log.error(
            "QA gate failed: %.1f%% quarantined (limit %.1f%%)",
            result.error_rate * 100,
            config.max_error_rate * 100,
        )
        return 0 if args.no_fail else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
