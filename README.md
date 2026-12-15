# AsBuilt Twin

CAD as-built drawings in, a validated GIS network out.

A config-driven pipeline that turns AutoCAD as-builts of a district cooling network into checked
GIS layers. Features that fail QA are quarantined with a reason; the rest are published to
ArcGIS. A Next.js site shows the result on an ArcGIS Maps SDK map, deployed to Vercel through
GitHub Actions.

The drawing, the network and every asset ID in this repository are **fictional**.

## Use case

A district cooling operator receives as-built drawings from contractors after every handover.
Pipe size and flow direction are encoded in CAD layer names (`DC-PIPE-SUPPLY-DN400`), valve
and energy-transfer-station details sit in block attributes, and someone re-digitises it all
by hand. Errors such as duplicate valve IDs or pipes that stop short are only found when a field
crew runs an isolation trace.

This pipeline automates that handover:

```
DWG ──FME Flow──▶ DXF ──extract──▶ CAD entities ──map (YAML)──▶ features ──validate──▶ publish / quarantine
                                                                                         │
                     File GDB (ArcPy) · ArcGIS Enterprise · Oracle audit · GeoJSON (web) ◀┘
```

| Stage | Tooling | Runs in CI |
|-------|---------|-----------|
| Ingest DWG | FME Flow workspace ([spec](fme/README.md)), `fme/submit_job.py` | No, needs FME |
| Extract | Python, `ezdxf`, one process per drawing | Yes |
| Map | Regex layer rules and attribute rules in [`etl/config/pipeline.yaml`](etl/config/pipeline.yaml) | Yes |
| Validate | Required fields, domains, ranges, unique IDs, site extent, connectivity (`shapely` STRtree) | Yes |
| Load | GeoJSON, File GDB (ArcPy), ArcGIS Enterprise hosted layers, Oracle audit via PL/SQL | GeoJSON only |

## Repository layout

```
etl/            Python package asbuilt_etl, config, tests
fme/            FME workspace spec and FME Flow job runner
db/oracle/      Audit schema, PL/SQL package, least-privilege grants
data/samples/   Fictional District 7 drawing (DXF) with seeded defects
web/            Next.js site with the ArcGIS map; reads web/public/data
docs/           Code review notes
.github/        CI, preview and production deploys, Dependabot
```

## Run it locally

```bash
# pipeline
python -m venv .venv && source .venv/bin/activate
pip install -e "etl[dev]"
asbuilt-etl --config etl/config/pipeline.yaml --input "data/samples/*.dxf" --out web/public/data
pytest -q etl

# site
cd web && npm ci && npm run dev
```

Extra loaders: `--loader filegdb` (ArcGIS Pro Python), `--loader enterprise` and
`--loader oracle-audit`. They read credentials from environment variables only; see
[`.env.example`](.env.example).

## Adding a CAD layer

Add a rule to `etl/config/pipeline.yaml`, re-run the pipeline, commit the config and the
regenerated `web/public/data`. No Python changes. CI fails if the committed data does not match
what the pipeline produces.

## CI/CD

One workflow, [`pipeline.yml`](.github/workflows/pipeline.yml), calls the reusable checks in
[`ci.yml`](.github/workflows/ci.yml) and deploys only when they pass:

| Event | Checks | Deploy |
|-------|--------|--------|
| Pull request | gitleaks, ruff, pytest (3.11, 3.13), data drift, ESLint, tsc, npm audit, `next build` | Vercel **preview**; URL posted on the PR |
| Push to `main` | Same | Vercel **production**, via the `production` GitHub environment |

Vercel's Git integration is off (`web/vercel.json`) so nothing deploys without passing CI.

### One-time setup

1. Create a Vercel project from this repo with **Root Directory** `web`.
2. Run `npx vercel link` inside `web/` and read `orgId` and `projectId` from `.vercel/project.json`.
3. In GitHub, **Settings → Secrets and variables → Actions**, add `VERCEL_TOKEN`,
   `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`.
4. In **Settings → Environments**, create `preview` and `production`; add yourself as a required
   reviewer on `production` if releases should wait for approval.
5. Optional: set `NEXT_PUBLIC_ARCGIS_API_KEY` in Vercel for the vector basemap. Restrict the key
   by HTTP referrer. Without it the site uses the public Esri dark gray tile basemap.

## Security notes

- No credentials in the repository. `.env`, `etl/config/targets.json` and `.vercel` are ignored,
  and gitleaks runs on every pull request.
- Secrets are wrapped so they never print in logs; HTTPS is enforced for Portal, FME Flow and
  feature-service URLs.
- The site sends a nonce-based Content Security Policy, HSTS and related headers.
- The Oracle account used at runtime can only execute the audit package and insert issues.

## Status and limits

- The FME workspace (`.fmw`) is specified but not committed; it has to be built in FME
  Workbench. The Python stage runs without it because the sample is already DXF.
- The File GDB, Enterprise and Oracle loaders are written against the documented APIs but only
  the Enterprise loader's replace and rollback logic is tested, with a fake service.
- See [docs/CODE_REVIEW.md](docs/CODE_REVIEW.md) for open follow-ups.

## License

MIT
