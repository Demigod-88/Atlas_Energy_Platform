# M3 evidence: Gold and Power BI model

## Evidence files

- `../M3_POWERBI_READINESS.md`: semantic model details, live validation, planted signal checks and refresh qualification.
- `../M3_POWERBI_READINESS.pdf`: printable copy generated from the readiness report on 2026-12-28.
- `../M3_QUERY_OPTIMIZATION.md`: before/after query plans and benchmark results.
- `../m3-powerbi-model-view.png`: original Power BI Desktop model-view screenshot.
- `powerbi-model-view-zoom.png`: enlarged crop of the model canvas from the original screenshot.
- `screenshots/m3-model-left-detail.png`, `m3-model-center-detail.png`, and `m3-model-right-detail.png`: three enlarged crops from the same source image to make table groups easier to inspect. These are derived images, not new Power BI captures and do not add new model evidence.
- `../../powerbi/Atlas Energy.pbix`: saved Import-mode model.

## Verification

The readiness report records 31 tables, 40 measures, 57 relationships and validated live DAX query results, including the planted M3 signals. The query optimisation report records the benchmark and its limitations.

## Qualification

The PBIX cache was validated through the Power BI Authoring MCP on 2026-12-15. A full UI refresh stalled and was cancelled. Power BI Desktop was not running during the 2026-12-29 evidence pass, so no new Desktop capture or refresh is claimed. The original model screenshot and derived crops remain the available visual evidence. The readiness report records the interrupted refresh and `Unprocessed` database status.
