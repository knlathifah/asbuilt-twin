# Code review: v0.1.0

Scope: the whole repository before the first push. Reviewed for correctness, scalability,
security and the CI/CD path. Each finding says whether it was fixed in this version.

## Fixed

| # | Severity | Area | Finding | Fix |
|---|----------|------|---------|-----|
| 1 | High | `loaders/enterprise.py` | The loader truncated each hosted layer and then added features. A network error halfway left the production service empty or partial. | Adds first, deletes the previous version of the same drawings only after every add succeeded, and removes its own adds on failure. Covered by `test_enterprise_loader.py`. |
| 2 | High | `loaders/enterprise.py`, `filegdb.py` | Truncating the whole layer meant re-running one drawing wiped every other drawing's features. Does not scale past a single file. | Replacement is scoped by `source_ref` per drawing; a `source_ref` index is created in the File GDB. |
| 3 | Medium | `loaders/filegdb.py` | Truncate and insert ran outside an edit session, so a failed insert left the table empty. | All deletes and inserts run inside one `arcpy.da.Editor`, which rolls back on error. |
| 4 | Medium | `validate.py` | Connectivity counted quarantined features as valid connections, so a pipe touching only a quarantined pipe would dangle silently once published. | Connectivity runs on publishable features only. Covered by `test_connectivity_ignores_quarantined_features`. |
| 5 | High | `web` dependencies | `npm audit` reported a high-severity PostCSS advisory through `next`. | `overrides` pins Next's PostCSS to the patched line; `npm audit --omit=dev --audit-level=high` now runs in CI. |
| 6 | Medium | `settings.py` | `f"{secret}"` printed the raw value because `str.__format__` bypasses `__repr__`. | `Secret.__format__` masks the value. Covered by `test_secret_never_prints`. |
| 7 | Medium | Workflows | CI ran twice per pull request (its own trigger plus the deploy workflow), and secrets were inlined into `run:` lines. | `ci.yml` is reusable only; `pipeline.yml` calls it and deploys after it. The Vercel token is passed as an environment variable. |
| 8 | Low | `web` twin table | On a 390 px screen the issue table pushed the page 12 px wider than the viewport. | The table wraps long messages and sits in a positioned scroll container. |

## Open follow-ups

| # | Severity | Area | Finding | Suggested next step |
|---|----------|------|---------|---------------------|
| A | Medium | Workflows | Third-party actions are pinned by tag, not commit SHA. | Pin to SHAs; Dependabot keeps them current. |
| B | Medium | `pipeline.py` | All entities of a run are held in memory. Fine for hundreds of drawings, not for tens of thousands. | Stream per drawing to the loaders and run cross-drawing checks (unique IDs, connectivity at sheet edges) on a slim index. |
| C | Low | `web/src/middleware.ts` | A per-request CSP nonce makes every page dynamic, so the home page is not served from the CDN cache. | Acceptable for a portfolio site. For heavy traffic, move to hash-based CSP with a static page. |
| D | Low | `loaders/oracle.py` | Not tested against a database. | Add an integration job with an Oracle Free container. |
| E | Low | Deploy | The preview job comments on every push to a PR. | Update one sticky comment instead. |

## Checked and fine

- Config is validated at load: regexes compile, geometry kinds are known, feature-class names are
  safe table names, ranges are ordered. Bad config fails before any drawing is read.
- No SQL is built from feature data. Oracle uses bind variables; the ArcGIS and File GDB `where`
  clauses use only drawing file names, with quotes escaped.
- The map's `definitionExpression` values are fixed literals, not user input.
- `GeoJSONLoader` output is deterministic (sorted, rounded, no timestamps), which is what makes the
  data-drift check reliable.
- Only `NEXT_PUBLIC_*` variables reach the browser, and the only one that could hold a key is the
  optional ArcGIS key, which is public by design and must be referrer-restricted.
