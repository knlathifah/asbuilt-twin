"""Submit the DWG-to-DXF normalisation workspace to FME Flow and wait for it to finish.

Uses only the standard library so it runs on any CI runner. Credentials come from the
environment: FME_FLOW_URL (https) and FME_FLOW_TOKEN.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

TERMINAL = {"SUCCESS", "FME_FAILURE", "JOB_FAILURE", "ABORTED", "PULLED"}


def _env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        sys.exit(f"{name} is not set")
    return value


def _request(method: str, url: str, token: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"fmetoken token={token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 - scheme checked in main()
        return json.loads(resp.read() or b"{}")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--repository", default="AsBuiltTwin")
    p.add_argument("--workspace", default="dwg_to_dxf_normalise.fmw")
    p.add_argument("--source-dataset", required=True, help="DWG path or glob as seen by FME Flow")
    p.add_argument("--timeout", type=int, default=1800)
    args = p.parse_args()

    base = _env("FME_FLOW_URL").rstrip("/")
    if not base.startswith("https://"):
        sys.exit("FME_FLOW_URL must use https")
    token = _env("FME_FLOW_TOKEN")

    repo = urllib.parse.quote(args.repository, safe="")
    ws = urllib.parse.quote(args.workspace, safe="")
    submit = f"{base}/fmerest/v3/transformations/submit/{repo}/{ws}"
    body = {"publishedParameters": [{"name": "SourceDataset_ACAD", "value": [args.source_dataset]}]}

    try:
        job_id = _request("POST", submit, token, body)["id"]
        print(f"submitted job {job_id}")
        deadline = time.monotonic() + args.timeout
        while time.monotonic() < deadline:
            job = _request("GET", f"{base}/fmerest/v3/transformations/jobs/id/{job_id}", token)
            status = job.get("status", "UNKNOWN")
            if status in TERMINAL:
                print(f"job {job_id}: {status}")
                return 0 if status == "SUCCESS" else 1
            time.sleep(10)
    except urllib.error.HTTPError as exc:
        sys.exit(f"FME Flow returned HTTP {exc.code} for {exc.url}")
    print(f"job {job_id} still running after {args.timeout}s")
    return 1


if __name__ == "__main__":
    sys.exit(main())
