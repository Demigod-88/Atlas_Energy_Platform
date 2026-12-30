# M3 Power BI readiness evidence

**Validated:** 2026-12-15  
**Model:** `powerbi/Atlas Energy.pbix`  
**Connection:** local Power BI Desktop instance through the Power BI Authoring MCP

## Semantic model

The live model is an Import-mode star schema with:

- 31 tables: 15 dimensions, 15 facts, and `_Measures`
- 40 DAX measures
- 57 relationships: 51 active and 6 inactive role-playing date relationships
- `dim_date` marked as the date table
- Auto date/time disabled
- dimensions filtering facts in one direction

The model view is captured in [m3-powerbi-model-view.png](m3-powerbi-model-view.png).
A printable copy is available in [M3_POWERBI_READINESS.pdf](M3_POWERBI_READINESS.pdf).

## Live MCP validation

The model was queried through `powerbi-authoring-local-dax_query_operations`:

| Check | Result |
| --- | --- |
| Wells delivered | 150 |
| Phase rows | 3,504 |
| Sensor event rows | 1,892,923 |
| Daily production rows | 242,360 |
| Brent rows | 9,942 |
| Cost variance reconciliation | 0 |
| WCE cost | $10,979,059,560.58 |
| Actual cost | $10,979,059,560.58 |
| AFE cost | $11,915,503,583.97 |
| NPT hours | 25,748.76 |

The model also reproduces the planted M3 signals:

| Signal | Result |
| --- | --- |
| Weakest normalized rig | DS-03, 1.2280 actual/planned hours ratio |
| Highest NPT field | Orion West, 10,765.13 hours |
| Highest average phase hours | Manta Deep, 54.1424 hours |
| Learning curve | 1.2120 at sequence 1 to 0.8700 at sequence 12 |

## CI and build verification

- Ruff: passed
- SQLFluff: passed
- Generator tests: 83 passed
- DAG import check (2026-12-15 snapshot): no project-local DAG files existed at that time; documented skip. Atlas Airflow DAGs were added later under `dags/` for M5 and are covered by the M5 import/run evidence.
- dbt fixture build: 2 passed
- Full Gold dbt build: 138 passed, 0 warnings, 0 errors

## Refresh note

The saved `.pbix` contains the validated Import cache. A full UI refresh was attempted but the Desktop refresh dialog stalled after loading the first tables and was cancelled; the model was saved afterward. The live cached model was then revalidated through MCP DAX. The database reports `Unprocessed` because that interrupted refresh did not complete, but the semantic model's tables and measures are queryable and the key results match the Gold build.
