# FME stage: DWG ingestion

Python cannot read DWG directly, so FME does the format work and hands clean DXF to the Python
QA stage. Keeping the business rules in `etl/config/pipeline.yaml` (not inside the workspace)
means they are versioned, reviewed in pull requests and covered by tests.

> The `.fmw` file is not in this repository yet. It has to be authored in FME Workbench; this page
> is its specification. Until then, the sample drawing in `data/samples` is already DXF and the
> Python stage runs without FME.

## Workspace: `dwg_to_dxf_normalise.fmw`

| Step | Transformer | Purpose |
|------|-------------|---------|
| Read | AutoCAD DWG/DXF reader, *Group Entities By: Layer*, *Explode blocks: No*, *Read block attributes: Yes* | Keep layer names and block attributes intact |
| Filter | `AttributeFilter` on `autocad_layer` | Drop paper-space and xref layers |
| Clean | `GeometryValidator` (repair: on), `Snapper` (0.05 m) | Fix micro-gaps before QA, without hiding real dangles (QA tolerance is 0.5 m) |
| CRS | `CoordinateSystemSetter` → `UTM84-40N` | Tag drawings that carry no CRS; reject anything already in another CRS |
| Write | AutoCAD DXF writer, R2018 | One DXF per input drawing, same base name |

**Published parameters:** `SourceDataset_ACAD` (DWG path or glob), `DestDataset_DXF` (output folder).

## Running on FME Flow

`submit_job.py` submits the workspace through the FME Flow REST API (v3) and waits for it:

```bash
export FME_FLOW_URL=https://fme.example.com   # never commit real values
export FME_FLOW_TOKEN=...                      # read from your secret store
python fme/submit_job.py --source-dataset "\\\\fileserver\\asbuilt\\incoming\\*.dwg"
```

Create the token for a dedicated service user that can only run jobs in the `AsBuiltTwin`
repository. In GitHub Actions, the two values live in the `fme` environment as secrets.
