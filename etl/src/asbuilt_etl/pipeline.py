from __future__ import annotations

import logging
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from .config import PipelineConfig
from .extract import read_dxf
from .models import CadEntity, Feature, Issue
from .transform import transform
from .validate import validate

log = logging.getLogger(__name__)


@dataclass
class RunResult:
    config: PipelineConfig
    sources: list[str]
    features: list[Feature]
    issues: list[Issue]

    @property
    def published(self) -> list[Feature]:
        return [f for f in self.features if not f.quarantined]

    @property
    def quarantined(self) -> list[Feature]:
        return [f for f in self.features if f.quarantined]

    @property
    def error_rate(self) -> float:
        return len(self.quarantined) / len(self.features) if self.features else 0.0

    @property
    def passed(self) -> bool:
        return bool(self.features) and self.error_rate <= self.config.max_error_rate

    def summary(self) -> dict:
        by_class = Counter(f.feature_class for f in self.published)
        by_rule = Counter(i.rule for i in self.issues)
        return {
            "sources": sorted(self.sources),
            "features_total": len(self.features),
            "features_published": len(self.published),
            "features_quarantined": len(self.quarantined),
            "error_rate": round(self.error_rate, 4),
            "max_error_rate": self.config.max_error_rate,
            "passed": self.passed,
            "published_by_class": dict(sorted(by_class.items())),
            "issues_by_rule": dict(sorted(by_rule.items())),
            "issues_by_severity": dict(sorted(Counter(i.severity for i in self.issues).items())),
        }


def _extract_all(paths: list[Path], workers: int) -> list[CadEntity]:
    if workers <= 1 or len(paths) == 1:
        return [e for p in paths for e in read_dxf(p)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return [e for batch in pool.map(read_dxf, paths) for e in batch]


def run(paths: list[Path], config: PipelineConfig, workers: int = 1) -> RunResult:
    if not paths:
        raise FileNotFoundError("no input drawings matched")
    log.info("extracting %d drawing(s) with %d worker(s)", len(paths), workers)
    entities = _extract_all(paths, workers)
    features, issues = transform(entities, config)
    issues += validate(features, config)
    issues.sort(key=lambda i: i.sort_key())
    result = RunResult(config, [p.name for p in paths], features, issues)
    log.info(
        "features=%d published=%d quarantined=%d issues=%d",
        len(features),
        len(result.published),
        len(result.quarantined),
        len(issues),
    )
    return result
