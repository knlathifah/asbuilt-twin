"""Records each run in the ETL audit tables (db/oracle). Not run in CI."""

from __future__ import annotations

import json

from ..pipeline import RunResult
from ..settings import OracleSettings


class OracleAuditLoader:
    def __init__(self, settings: OracleSettings) -> None:
        self.settings = settings

    @classmethod
    def from_env(cls) -> OracleAuditLoader:
        return cls(OracleSettings.from_env())

    def load(self, result: RunResult) -> None:
        import oracledb

        summary = result.summary()
        with (
            oracledb.connect(
                user=self.settings.user, password=self.settings.password.reveal(), dsn=self.settings.dsn
            ) as conn,
            conn.cursor() as cur,
        ):
            run_id = cur.var(int)
            cur.callproc(
                "etl_audit.start_run",
                [",".join(summary["sources"]), summary["features_total"], run_id],
            )
            cur.executemany(
                "insert into etl_issue (run_id, rule_code, severity, feature_class, source_ref, message) "
                "values (:1, :2, :3, :4, :5, :6)",
                [
                    (run_id.getvalue(), i.rule, i.severity, i.feature_class, i.source_ref, i.message[:1000])
                    for i in result.issues
                ],
                batcherrors=False,
            )
            cur.callproc(
                "etl_audit.finish_run",
                [
                    run_id.getvalue(),
                    summary["features_published"],
                    summary["features_quarantined"],
                    "PASSED" if result.passed else "FAILED",
                    json.dumps(summary),
                ],
            )
            conn.commit()
