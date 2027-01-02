# Atlas Energy Platform — Build Log

> Upload the latest version of this file to the Claude Project knowledge after every session. Context is not shared between chats unless it is in the knowledge base, so this file is the project's memory.

## How to write an entry

Ask Claude at the end of each session: "Write a build log entry for this session." Paste it at the top (newest first) using this shape:

```
### Session N — YYYY-MM-DD — Milestone Mx
**Built:** what now exists and works
**Verified:** how you know it works (command, output, test)
**Decisions:** what was chosen and why
**Broke / fixed:** problems hit and how they were solved
**Next:** the single next step
**Open questions:** anything unresolved
```

---

## Current state

- **Milestones:** M0, M1A, M1B, M2, M3, M4 and M5 are complete; M6 remains open.
- **Platform:** shared platform and Atlas Postgres database are in use; `wellops`, `cmms`, `stg`, `gold`, and `obs` schemas exist. The active lake is the shared filesystem path `data/lake/atlas`.
- **Data layers:** 30 generated synthetic tables; 17 WellOps/CMMS OLTP tables loaded (211,502 rows); Bronze contains 1,152 Parquet files and 33,395,880 rows; Silver publishes 37 tables and 2,508,781 rows to Postgres `stg`.
- **M2 evidence:** 37 dbt Silver models, 20 dbt data tests, a successful repeat-build comparison on row counts and row-value hashes, six persisted Silver DQ checks, and a successful `atlas_publish_stg` run.
- **Known qualifications:** the 3W-to-Atlas and Volve source-series mappings are deterministic synthetic crosswalk policies; D15 uses a generic BOM because private equipment schematics/list are not present in this checkout. The local filesystem lake is the documented implementation in place of the originally planned MinIO target.
- **M3 evidence:** 14 dimensions, 15 facts, full dbt build and tests, I-14 analysis, CI checks, query optimization benchmark, saved Power BI semantic model, live MCP validation, and screenshots are recorded in Sessions 7–10.
- **M4 evidence:** Eight Kafka topics are reproducible, Debezium CDC is healthy for four OLTP tables, C01 replay produced 8 P90 and 113 NPT alerts, the labeled 3W hydrate event produced a 0.35-minute detection lead-time update, engine replay produced a 16-cycle RUL warning, malformed input reached `atlas.dlq`, and replay cleanup restored OLTP state.
- **M5 evidence:** `atlas_observability` is active on a five-minute schedule. Four freshness records (three fields plus Debezium connector health) are persisted. Five reconciliation checks pass. All seven alert runbooks are present. INCIDENT_001 was detected and resolved; evidence is under `docs/evidence/m5/`.

## Entries

### Session 16 - 2027-01-01 - M6 model and business-question validation

**Built:** Corrected the `Actual Cost` measure definition in the PBIP semantic-model TMDL to sum `fact_phase_cost_line[actual_usd]`, so the page 5 cost-category visual can respond to the existing cost-category relationship. Updated the README semantic-model inventory to 35 tables, 40 measures and 57 relationships. Added observed BQ-04, BQ-05, BQ-10 and BQ-13 findings and financial sanity checks to the existing BRD.

**Verified:** PostgreSQL Gold connectivity succeeded. The local Gold snapshot has 150 delivery wells, 126,144 WCE snapshots, 73 HSE incidents, 2,661 NPT events and 71,744 engine-health records. WCE mean absolute error falls from 17.6% at 0-25% completion to 4.5% at 75-100%. First-30-nonzero-day rate comparisons were calculated separately by well type. The local Gold financial totals are $30.732bn estimated revenue and $101.001m cost of delay, not the previously observed report-card values of approximately $559bn and $11bn.

**Decisions:** No RLS roles, video deliverable, commit or push. The shared Docker platform remains in the sibling `../platform` directory. Airflow is currently running; Kafka, Kafka Connect/Debezium and Spark are not running in the current container set. Their Compose profiles and named Kafka data volume remain present. Debezium is left stopped for the user's own test.

**Broke / fixed:** The page 5 visual used `[Actual Cost]` sourced from `fact_phase_performance`, which cannot be sliced by `dim_cost_category`. The TMDL measure definition was corrected to use the category-grain cost fact. The Power BI MCP refresh/live-model confirmation is still pending; the source definition change is not claimed as a completed live Desktop refresh.

**Next:** Reconnect to the open Power BI model, apply/verify the measure update through the modelling MCP, refresh the relevant model partitions, and reconcile the report cards against Gold. Complete the equipment-health/NPT coverage issue and confirm the first-rate date definition before marking M6 complete.

**Open questions:** The equipment-failure NPT subset has only 124 events with a prior 30-day health record, and all matched records are normal; current data does not establish predictive association. Confirm the live PBIX refresh and visual totals before publishing.

### Session 15 — 2026-12-29 — M1–M5 evidence strengthening

**Built:** Added three enlarged, explicitly derived detail crops from the original M3 Power BI model screenshot. Captured a fresh Kafka Connect connector/task status view and a fresh Airflow component-health view from their local REST endpoints. Updated the M3, M4 and M5 evidence notes and the top-level evidence index. Updated the M4 live status record.

**Verified:** Kafka Connect returned `atlas-wellops-cmms` connector state `RUNNING` and task 0 state `RUNNING` on worker `172.23.0.5:8083`, version `3.5.2.Final`, at 2026-12-29 12:51:44 local PC time. Airflow `/api/v2/monitor/health` reported MetaDatabase, Scheduler and DAG Processor healthy; Triggerer status and heartbeat were null at 12:51:48 local PC time. Both endpoint screenshots were opened and visually checked. M3 detail crops were generated from the existing model screenshot only.

**Decisions:** Kept the M3 source screenshot as the original source of truth; the new crops add readability, not new model evidence. Used direct REST endpoint data for M4/M5 rather than claiming a new full application workflow. The Triggerer is documented as unconfigured in the current Compose deployment, not as a failed service. No replay, database mutation, application logic change, commit, push, or Notion update was made.

**Broke / fixed:** The first raw JSON browser capture was too small to read. Replaced it with a formatted browser view that preserves the exact endpoint response and capture timestamp. The Power BI Desktop process was not running during this pass, so no fresh Desktop screenshot or refresh was possible; the prior refresh limitation remains open.

**Next:** M6 remains the next build milestone. To strengthen M3 further, start Power BI Desktop and capture a fresh model/report view when the application is available; do not claim a full refresh until it completes.

**Open questions:** M3 full UI refresh and report-page evidence remain open. M4 replay evidence is still historical (2026-12-15), not a fresh end-to-end replay.

### Session 14 — 2026-12-28 — M1–M5 screenshot verification

**Built:** Added explicit photo-status notes to the M1, M2, M4 and M5 evidence indexes and updated the top-level evidence index. Preserved the existing genuine Power BI model-view screenshot for M3.

**Verified:** Confirmed the local Docker stack had healthy Airflow API, Airflow scheduler, Airflow DAG processor and Kafka Connect containers; Kafka was healthy and Spark was running. Airflow responded on port 8080. Kafka Connect REST returned the connector list containing `atlas-wellops-cmms`. The existing M3 model-view image remains the only verified application screenshot in the evidence pack.

**Decisions:** Did not retain desktop captures that showed unrelated browser content. M1, M2, M4 and M5 remain without verified photos. No application logic, source data, replay state or Notion records were changed.

**Broke / fixed:** Desktop Commander could execute screen capture, but foreground-window switching did not reliably bring the target application to the screen. The resulting unrelated captures were moved outside the repository to the local temporary folder `AppData\Local\Temp\atlas-rejected-evidence-captures` and excluded from the evidence pack.

**Next:** Capture M1, M2, M4 and M5 from the correct application windows with a working interactive screenshot path. M6 remains the next build milestone.

**Open questions:** The existing M3 screenshot covers the Power BI model view only. The full Power BI UI refresh limitation remains open.

### Session 13 — 2026-12-28 — M1–M5 evidence consolidation

**Built:** Added a top-level evidence index and dedicated M1, M2, M3, and M4 evidence packs. Added small synthetic data samples for M1. Generated the missing printable M3 Power BI readiness PDF from the existing Markdown report. M5 evidence was inspected and its existing index retained.

**Verified:** Re-ran the full repository test suite: 89 passed, one upstream AnyIO/Pytest deprecation warning. Re-ran dbt Core 1.12.8 tests: Silver 20/20 passed and Gold 72/72 passed. Recounted the active Bronze lake: 1,152 Parquet files, 33,395,880 rows, 34 dataset folders. Verified the M3 PBIX, model-view image, readiness report and generated PDF. Confirmed the M5 evidence folder contains Airflow, Kafka, Debezium, freshness, reconciliation, incident and test records.

**Decisions:** Kept historical end-to-end replay and rebuild results labelled with their original dates. Did not rerun Silver rebuild or Kafka/Spark replay because those operations rewrite lake outputs or write to Kafka and the operational database. Used the dbt Core 1.12.8 executable explicitly because the default command resolves to dbt 2.0.20, which is incompatible with this project's Postgres adapter.

**Broke / fixed:** The first dbt test attempts used the default dbt 2.0.20 command and failed on unsupported adapter/environment configuration. Re-ran with dbt Core 1.12.8 and the project runtime environment; all 92 current dbt tests passed.

**Next:** M6 remains the next milestone. No application logic was changed in this evidence pass.

**Open questions:** The historical M1 idempotency and M2 deterministic rebuild outputs were not preserved as original terminal transcripts; their recorded results remain in Sessions 5 and 6. M4 end-to-end replay results are historical, not a fresh replay. M3's full UI refresh limitation remains open.

### Session 12 — 2026-12-28 — Milestone M5 (complete)

**Built:** Added `scripts.atlas_observability` for field-level daily-report freshness, Debezium connector health, and five cross-layer/invariant reconciliations. Added the five-minute `atlas_observability` DAG. Added shared success/failure callbacks to all three Atlas DAGs; task execution timeouts enforce runtime deadlines under Airflow 3. Added runbooks for freshness, pipeline failure, reconciliation failure, campaign P90, campaign NPT, well anomaly, and rig-engine RUL. Added M5 evidence capture under `docs/evidence/m5/`.

**Verified:** Kafka reports all eight Atlas topics. Debezium connector `atlas-wellops-cmms` and task 0 are RUNNING. Airflow parsed the three Atlas DAGs with no import errors; the observability DAG is unpaused and both scheduled and manual runs succeeded. Freshness records show all three field feeds and Debezium health as healthy after recovery. Five reconciliation checks passed: phase hours versus daily reports, cost variance identity, closed WCE versus final actual, phase execution row count, and daily report row count. INCIDENT_001 was detected and resolved. Fault-injection timeline: simulated onset timestamp 2026-12-28 19:31:26.270Z (backdated by the test harness), monitor detection 19:33:26.270Z, resolution 19:33:32.258Z; recorded time-to-detect 120 seconds and time-to-resolve 126 seconds. These are controlled test timings, not a live outage duration. Ruff and compileall passed; pytest passed 89 tests with one upstream AnyIO/Pytest deprecation warning.

**Decisions:** Freshness compares each field's latest daily-report event date with that field's latest campaign actual end date; this avoids false alarms caused by different historical field timelines. Debezium connector health is recorded separately. INCIDENT_001 injects a three-day stale watermark and does not modify source rows. A real upstream outage would also require restoring the feed and backfilling missing data. Airflow 3 does not support the legacy SLA callback, so task execution timeouts provide deadline enforcement.

**Broke / fixed:** The first freshness comparison incorrectly compared field timelines with each other and marked two healthy historical feeds stale. Changed the check to compare each field against its own expected campaign end date. The first in-container connector check used localhost; configured the Kafka Connect service hostname for Airflow tasks.

**Next:** Complete M6: finish the ten main Power BI pages and three drill-through pages, validate the report, capture screenshots, publish Gold samples, and update the README. No RLS roles or video deliverable are in scope.

**Open questions:** M6 remains open. INCIDENT_002 remains a stretch exercise.

### Session 11 — 2026-12-15 — Milestone M4 (complete)

**Built:** Added reproducible Kafka topic setup, Debezium Postgres CDC for `phase_execution`, `daily_report`, `npt_event`, and `work_orders`; a day-by-day campaign replay; 3W and C-MAPSS replay producers with speed, gap, and out-of-order controls; three Spark Structured Streaming jobs; idempotent alert staging and trigger logic; DLQ handling; and operator documentation.
**Verified:** `scripts.setup_kafka_topics` completed idempotently and `scripts.setup_cdc` confirmed the Debezium connector was running. C01 replay generated 8 `campaign_phase_p90` alerts and 113 `campaign_npt` alerts, with zero temporary report/NPT rows left after cleanup. The labeled 3W hydrate event raised `well_anomaly` before the labeled minute ended and populated one `gold.fact_well_event.detection_lead_time_minutes` value at 0.35 minutes. A 40-cycle C-MAPSS replay generated a `rig_engine_rul` warning with 16 predicted remaining cycles. A malformed sensor message reached `atlas.dlq` and the stream continued. Python compilation, 6 streaming tests, 83 generator tests, Ruff, SQLFluff, schema application, and `git diff --check` passed.
**Decisions:** Used Debezium's native top-level `after` JSON shape, a text staging table with a trigger that casts details to JSONB and updates Gold lead time, static Silver event/RUL lookups for label enrichment, deterministic alert IDs with database conflict handling, and filesystem checkpoints to match the active lake.
**Broke / fixed:** Fixed 3W file ordering and timestamp awareness, campaign CDC JSON paths, JSONB JDBC casting, Gold event-key timezone representation, engine run selection for a usable tail, missing topic creation, and DLQ handling for parsed sensor frames.
**Next:** Begin M5 observability and incident response, starting with freshness monitoring and the Orion West feed-drop runbook.
**Open questions:** None.

### Session 10 — 2026-12-15 — Milestone M3 (complete)

**Built:** Persisted the Power BI Desktop Import model as `powerbi/Atlas Energy.pbix`, captured the live model view, and added M3 readiness evidence. The model contains 31 tables (15 dimensions, 15 facts, `_Measures`), 40 measures, 57 relationships (51 active, 6 inactive role-playing dates), a marked `dim_date`, and Import storage. Added a SQLFluff configuration for dbt staging wrappers and corrected the Gold SQL and Python lint findings reported by CI.
**Verified:** Power BI Authoring MCP connected to the live `Atlas Energy` instance and returned 150 wells, 3,504 phase rows, 1,892,923 sensor event rows, 242,360 production rows, 9,942 Brent rows, and exact cost reconciliation of 0. WCE and actual cost both equal $10,979,059,560.58. I-14 reproduced: DS-03 ratio 1.2280, Orion West NPT 10,765.13 h, Manta Deep average phase hours 54.1424, and learning ratio declines from 1.2120 to 0.8700. Ruff passed, SQLFluff passed, 83 generator tests passed, the dbt fixture build passed 2/2, and the full Gold build passed 138/138 with no warnings or errors.
**Decisions:** The saved `.pbix` is the M3 deliverable; the cached model was accepted because all tables and measures are live-queryable through MCP. The full UI refresh was cancelled after it stalled in Desktop; the model was saved and revalidated from cache, and the limitation is recorded in the evidence. The dbt staging wrappers exclude SQLFluff rule AM04 because the source-table shape is supplied by dbt `ref()` and cannot be inferred by static SQL lint.
**Broke / fixed:** CI lint initially failed on 59 Ruff findings and broad SQL formatting violations. Ruff fixes and SQL formatting were applied, semantic `USING` joins were converted to explicit `ON` joins, and the remaining dbt/Jinja ambiguity was handled by the documented AM04 exclusion. The local Brent fixture was restored to all 9,942 canonical rows after the dbt fixture test.
**Next:** Begin M4 streaming and CDC.
**Open questions:** The `Unprocessed` database status reflects the cancelled Desktop refresh, not a failed DAX/model query. A later full refresh should be run when the local PostgreSQL source is stable.

### Session 9 — 2026-12-15 — Shared Airflow DAGs verified

**Built:** Added Airflow 3-compatible failure callbacks, retries, and execution timeouts to the shared Atlas Bronze→Silver and Silver→Gold DAGs. Updated Silver publication to truncate-and-reload existing `stg` tables in place so dependent Gold views remain valid.
**Verified:** Airflow parsed all three shared DAGs with no import errors; all Airflow services were healthy. `atlas_bronze_to_silver` completed successfully in 140 seconds with Silver `PASS=57`, and `atlas_silver_to_gold` completed successfully in 366 seconds with Gold `PASS=138`. The publisher refreshed 37 tables and 2,508,781 rows.
**Decisions:** Raised the shared Airflow scheduler memory limit from 1 GB to 2 GB because the final Silver sensor-window model was killed by the prior limit. Used execution timeouts instead of removed Airflow 3 SLA arguments.
**Broke / fixed:** Fixed the initial Silver OOM and the publish failure caused by dropping `stg` tables that Gold views depend on.
**Next:** Keep the shared DAGs paused until an intentional scheduled or manual production run is requested.
**Open questions:** None.

### Session 8 — 2026-12-07 — Milestone M3 (Power BI semantic model built; save and screenshots open)
**Built:** Power BI Import model over atlas.gold, built via the Power BI modeling connector: PgServer/PgDatabase parameters, 14 dimensions + dim_drillship_rate, 15 facts, _Measures table with 40 DAX measures, 57 relationships (51 active, 6 inactive role-playing dates), dim_date marked as date table, Auto date/time disabled. The model is versioned as TMDL in the Power BI Project.
**Verified:** Row counts match Gold (150 wells, 3,504 phase rows, 1,892,923 sensor windows, 9,942 Brent rows). Cost Variance Reconciliation = 0. Total WCE = total actual. I-14 rediscovered in-model: DS-03 hours ratio 1.228 (worst), Orion West NPT 10,765.13 h, Manta Deep avg phase hours 54.14, learning ratio 1.21 to 0.87. Zero orphan rows on all relationships.
**Decisions:** Pure star; dimensions filter facts only. SCD2 dims import is_current rows (dim_well, dim_drillship, dim_equipment); rate history in dim_drillship_rate. fact_well_event_* optimisation/partition tables excluded. fact_hse_incident.well_id not imported. Active date relationships: planned start (phase), actual delivery (delivery), opened (work order), inspection date (integrity); others inactive for USERELATIONSHIP. Added ex-contingency cost measures.
**Broke / fixed:** Second fact batch failed silently on first create and was re-created; Desktop auto-created 27 date relationships (Auto date/time), removed with model annotation and table deletes.
**Next:** Save as .pbip in Desktop, commit powerbi/, capture screenshots, run CI in GitHub Actions to close M3. Then M4.
**Open questions:** Contingency makes headline cost variance look like underspend (-$936M vs +$147M ex-contingency). Revenue ($559B) and cost of delay ($10.7B) look too large versus $11.9B AFE; check planned_initial_rate scaling. TRIR needs an exposure-hours fact in Gold. dim_event_type key formula undocumented. Move optimisation tables out of gold.

### Session 7 ? 2026-12-06 ? Milestone M3 (implementation built; exit criteria partially complete)

**Built:** Implemented `dbt_gold` using dbt-postgres with 37 staging wrappers, all 14 dimensions and 15 facts in Postgres `gold`. Added 72 dbt tests covering dimension keys, fact key relationships, exact cost variance decomposition, and final WCE versus actual. Drafted a CI workflow, M3 query-optimization evidence, and a Power BI starter package with import table list, relationship guidance, and starter DAX measures. Gold includes planned/actual phase hours, AFE/WCE/actual costs, normalized rig performance inputs, learning sequence inputs, well delivery and cost-of-delay estimate, production revenue estimates, operations, NPT, sensor event windows, engine health, work orders, HSE, integrity, injectivity, opex, and Brent.

**Verified:** `dbt parse` succeeded. Full `dbt build --project-dir dbt_gold --profiles-dir dbt_gold --target local` completed with 29 tables, 37 views, and final `PASS=138, WARN=0, ERROR=0, SKIP=0` (72 tests included). I-14 signals were rechecked: DS-03 has the highest average actual/planned phase ratio (1.231); learning ratio trends from 1.190 at sequence 1 to 0.839 at sequence 12, with small intermediate bumps; Manta Deep has the highest average actual phase hours (54.14); Orion West has the highest NPT (10,765.13 hours). The query exercise used 1,945,171 sensor windows: a January 2023 scan was 221.542 ms on heap, 213.649 ms with BRIN (planner retained parallel sequential scan), and 99.729 ms on year-range partitions plus BRIN (partition pruning reduced buffers from 13,897 to 1,926).

**Decisions:** The user authorized the assistant to draft the Gold schema. `dim_date` spans 1987?2026 for the complete Brent history. Phase performance resolves the well SCD2 row at planned phase start. Power BI uses PostgreSQL Import and the starter package documents relationship setup; Power BI Desktop was not available in the app inventory during this session, so no connected `.pbip` report or screenshots are claimed. The CI workflow was not run in GitHub Actions; there are no project-local DAG files for an Airflow import check. Cost of delay, gas revenue, and NPT cost are documented as estimates with explicit assumptions. `fact_well_event.detection_lead_time_minutes` remains null until M4 streaming measures detection time.

**Broke / fixed:** The first build exposed an expensive correlated WCE query, a duplicate well join column, and two relationship tests aimed at the wrong grains; grouped joins, an effective-date SCD2 join, and correct natural-key tests resolved them. Rebuilt successfully.

**Next:** Stop at M3 as requested. To close M3 exit criteria later, run CI in GitHub Actions and connect the Gold schema in Power BI Desktop Import mode, save the `.pbip`, and capture screenshots. M4 streaming/CDC has not started.
**Open questions:** Confirm commercial assumptions for gas pricing and cost-of-delay valuation before using those estimates for decisions. The schema is the first draft and is ready for user review.


### Session 6 — 2026-12-06 — Milestone M2 (complete)

**Built:** Implemented the Silver layer in DuckDB/dbt-duckdb with 37 staging and intermediate models. The models standardize types and codes, deduplicate Bronze records, conform well/equipment crosswalks, create well/drillship-rate/equipment history models, quarantine daily reports with reason codes, reconcile phase hours, aggregate 3W sensor event windows, and calculate rig-engine health and predicted remaining useful life. Added repeat-build verification and publication of all Silver models plus DQ results to Postgres.
**Verified:** `python -m scripts.run_silver` completed with `PASS=57, WARN=0, ERROR=0` (37 models and 20 data tests). `python -m scripts.verify_silver_rebuild` confirmed all 37 models reproduced with matching row counts and row-value hashes. Phase-hour reconciliation covers 3,504 phases with no differences. The final publish loaded 37 tables and 2,508,781 rows into `stg`; 1,945,171 sensor windows were produced; quarantine has zero rows. Six Silver checks persisted to `obs.dq_results` all have status `pass`; `obs.pipeline_runs` records `atlas_publish_stg` as successful with 2,508,781 rows.
**Decisions:** Limited the dbt run to one thread because parallel execution exhausted shared-machine memory on the 3W sensor aggregation. Converted sensor numeric inputs to bounded decimal precision and rounded aggregate outputs to one decimal; repeated-build hashes then matched. Kept the lake on the documented shared filesystem path.
**Broke / fixed:** The first logical rebuild check detected small floating-point variation in event-window averages. Ordered floating-point aggregates exceeded available memory; decimal inputs and deterministic precision resolved repeatability without the ordering sort. The final full build and repeatability check passed.
**Next:** Begin M3: implement and test the Gold star schema, CI, query-optimization exercise, and initial Power BI model.
**Open questions:** Confirm whether a reusable organizational policy exists for mapping Volve series and Petrobras 3W instances to fictional Atlas wells. Replace the generic D15 equipment BOM if the private equipment list/schematics become available. The M2 build uses local filesystem storage rather than MinIO.

### Session 5 — 2026-12-06 — Milestone M1B (complete)

**Built:** Added repeatable Postgres DDL and a bulk loader for WellOps/CMMS, plus idempotent Bronze ingestion for generated Parquet and raw Volve, 3W WELL-*, C-MAPSS FD001 and Brent sources. Bronze files preserve source columns and add UTC ingest_ts, source_file and content-derived batch_id. Updated the architecture and environment example for the active shared-platform filesystem lake.
**Verified:** Applied the DDL to the existing native Postgres atlas database. Loaded 211,502 rows into 17 WellOps/CMMS tables and logged the load to obs.pipeline_runs. Bronze now has 27 expected primary/companion dataset folders, 1,152 Parquet files and 33,395,880 rows; this includes 32,872,250 3W rows, 20,631 C-MAPSS cycles and 9,942 Brent rows. Every file has the three Bronze metadata columns. A full repeat wrote zero files and skipped all 1,152 source batches. Postgres has wellops (13 tables), cmms (4) and obs (5); stg and gold schemas are present.
**Decisions:** The active lake is the shared filesystem path data/lake/atlas; the shared platform's SeaweedFS S3 profile is optional and stopped. The architecture documents this local-first deviation from the original MinIO target. Raw D16, D18, D20 and D23 source tables keep their source shape in Bronze; conformance belongs in Silver.
**Broke / fixed:** Project-local .env was absent, so runtime configuration now reads the project .env first and the shared platform .env second without printing credentials. The first Bronze smoke pass used temporary source-suffixed names for Brent and C-MAPSS; those temporary outputs were removed and the canonical dataset names were ingested.
**Next:** Build and verify M2 Silver from Bronze; this was completed and recorded in Session 6.
**Open questions:** The Volve well/source and Petrobras 3W crosswalk rules are not fully specified; current Volve mapping uses deterministic type-matched source-series reuse, and 3W well-to-Atlas mapping still needs an explicit reusable policy.

### Session 4 — 2026-12-06 — Milestone M1A (complete)

**Built:** Completed the seeded M1A universe builder. It now writes 30 tables, including 150 wells, 14 campaigns, 3,504 planned/executed phases, AFE and actual cost lines, WCE snapshots, NPT and daily reports, a generic zone-level completion BOM, injector tests, integrity inspections, engine work orders, HSE/exposure, opex, rate history, and well-source crosswalks. Added actual first-rate dates and a line-level cost variance decomposition. Added pandas/openpyxl runtime requirements for Volve rate mapping.
**Verified:** pytest generators/tests — 83 passed (one upstream pytest deprecation warning). The universe build completed and wrote all 30 Parquet tables. Checks assert the cost variance identity to the cent, WCE equals AFE at approval and actual at close, zone/component and injector test counts, rates begin no earlier than actual first rate, repeat builds are identical, and I-14 signals are recovered: DS-03 worst normalized performance, learning ratio declines from 1.190 at sequence 1 to 0.839 at the last sequence, Manta Deep has highest planned hours, Orion West has highest NPT.
**Decisions:** OP/WI rates use date-shifted and scaled Volve series; GP/GI rates are synthetic. Actual first-rate date is actual well close plus the configured tie-in lag. D15 is a generic Atlas BOM with one assembly per zone, priced to CMP-07 planned materials, because the equipment list/schematic files are not present in this checkout; component names and vendor are explicitly generic. Synthetic Parquet stays gitignored.
**Broke / fixed:** Initial rate generation was slow because it created a pandas Series for every source field and row; switched to tuple iteration and scalar conversion. Rate timing initially used planned instead of actual first-rate dates; the invariant exposed it and it was corrected.
**Next:** Start M1B: reconcile the shared platform's available services, create/review the WellOps and CMMS schema DDL, and implement idempotent Bronze batch ingestion with provenance metadata.
**Open questions:** Shared platform README/compose is not in this repo, so confirm its available MinIO/Postgres endpoints from the platform owner docs before connecting. Exact D15 components remain generic until the private equipment list is available.

### Session 3 — 2026-11-01 — Milestone M0 (complete)

**Built:** Shared platform started and verified (kafka, kafka-connect, airflow x3 healthy). Git installed; repo skeleton, .gitignore, .env.example; four commits. Database `atlas` on native Postgres 18 with schemas wellops, cmms, stg, gold, obs. Dataset inventory v2 script and report. Data dictionary v3.1, charter provenance, and six-design edits applied across the docs. Volve production, well technical data and reports downloaded to datasets/raw/volve (gitignored).
**Verified:** docker ps shows (healthy) on the five services. Smoke tests: container to Postgres returned ('de_user','airflow'); platform_check DAG succeeded with ('de_user','sourcedb','logical'); Debezium PostgresConnector listed. \dn lists the five Atlas schemas. Inventory v2: Brent covers 1987-05-20 to 2026-07-27 (PASS); Volve production workbook found (15,634 daily rows); Volve daily drilling reports found (1,759 XML files, 23,447 activity rows, 64 activity codes); T-JUS-CKGL not in 3W (27 real signals listed in dictionary); C-MAPSS has no RUL files (derive from train_FD001). Power BI Desktop connected to atlas in Import mode and loaded gold.m0_connection_test; table dropped. git status clean, four commits.
**Decisions:** Shared platform profiles used, no "Atlas profile"; healthcheck exit criterion amended. Atlas has its own database `atlas`. Six completion designs P1Z, P2Z, P3Z, I1Z, I2Z, I3Z; Atlas builds its own generic versions and the original schematic PDFs stay private (reference_private/, gitignored, never committed or published). A-01 confirmed; A-05 confirmed as a simplification. Injector mix I3Z 30%, I2Z 30%, I1Z 40%. D09 uses sampled vocabulary and comment text from the Volve DDRs with generated structure; D09 gets report_type, activity_state and state_detail. 3W real = WELL-* instances only (40 wells, reused with the crosswalk). C-MAPSS uses train_FD001 only. Brent and ROP csv kept in datasets/raw; F9A used privately for ROP calibration only; a live ROP stream is an M4 stretch needing a BQ first. Power BI stays in Import mode (composite model for obs.alerts is an M6 stretch). HSE (D22) stays synthetic; BSEE optional benchmark.
**Broke / fixed:** Docker engine not ready on first run; commands run from the wrong folder; git not installed (winget); docs sat in Project_Documentations; first inventory run used the old v1 script; my file-name search missed the Volve DDR folders and wrongly concluded none existed (corrected after you spotted the folders).
**Next:** Start M1A in a new chat in the Atlas project: config file and reference tables (fields, drillships, phase catalogue).
**Open questions:** ARCHITECTURE.md not yet in docs/; check for employer content before any push to GitHub; filesystem lake at data\lake\atlas instead of MinIO needs doc edits at M1B; Airflow cannot see data\duckdb and the image has no dbt (decide at M1B); GitHub remote not yet created; Volve well count and mapping of Volve activity codes to the 24 phases (M1A).

### Session 2 — Corrections applied, hand-off to the Atlas project

**Built:** v3 docs updated: GT/GTV plug renamed to bridge plug (set in DRL-11, recovered in CMP-03); hop/pull BOP confirmed as one phase; six completion designs added (P3Z, P2Z, P1Z, I3Z, I2Z, I1Z) with zone effects on CMP-05, 06, 07 and 09; tubing type follows the design; D15 to be built from the schematics.
**Verified:** n/a (documentation only).
**Decisions:** completion design and zone count are attributes of each well; injectivity tests run once per zone; schematics are the source of truth for equipment.
**Broke / fixed:** none.
**Next:** upload docs, schematics and equipment list to the Atlas project; start M0 there once the Docker platform is ready.
**Open questions:** A-01 (injectivity tests on injectors only) and A-05 (same phases for all designs).

### Session 1 — Requirements expansion (v3 documentation)

**Built:** v3 documentation set. Atlas is now an offshore well delivery campaign platform: 150 wells, 3 fields (Jubilee Alpha 56, Manta Deep 44, Orion West 50), well mix OP/GP/WI/GI, 14 campaigns on 5 drillships, 24 phases (12 drilling, 12 completion) with planned vs actual time and AFE vs WCE vs actual cost. 24 datasets across 8 source systems, plus `SYNTHETIC_DATA_SPEC.md` with causal rules and invariants.
**Verified:** n/a (documentation only).
**Decisions:** PostgreSQL and DuckDB are the core engines; Power BI replaces Metabase; Parquet lake on MinIO (Delta at the cloud redo); Spark kept only for the streaming jobs; dbt-duckdb for Silver and dbt-postgres for Gold; CDC from WellOps and CMMS; cost variance decomposed exactly into time, rate and other effects.
**Broke / fixed:** none.
**Next:** run `scripts/inventory_datasets.py`, confirm assumptions A-01 to A-05, supply the smart completions equipment list, reset Docker and write the compose file.
**Open questions:** definitions of GT and GTV plug as used by the team; whether producers skip the injectivity-test phase; tubing type by well type.

### Session 0 — Documentation reset

**Built:** v2 documentation set for Atlas (local-first restart).
**Verified:** n/a (documentation only).
**Decisions:** Delta Lake over Iceberg (Fabric and Databricks are Delta-first); Kafka over Redpanda; Airflow over Dagster; dbt v1 first; Metabase for dashboards; Spark in local mode; 8 departments; 15 datasets, 5 real and 10 synthetic.
**Broke / fixed:** none.
**Next:** run `scripts/inventory_datasets.py` against the dataset folders and reconcile `DATA_DICTIONARY.md`, then reset Docker and write the compose file.
**Open questions:** whether the Volve download includes the daily drilling reports (decides if D06 is real or synthetic).


### Session 17 - 2027-01-02 - Documentation and public-release preparation

**Built:** Reconciled the README, architecture, Power BI guide, data dictionary and milestone plan with the current implementation inventory. Added a public-release checklist and an M6 evidence index. Documented the single-database PostgreSQL layout, filesystem-backed shared lake, 35-table semantic model, single-user/no-RLS report design, and remaining source-data licensing decisions.

**Verified:** Confirmed the PBIP project and existing milestone evidence folders are present. Confirmed the current Power BI README had stale M3 wording and a stale Actual Cost example; corrected the measure example to use fact_phase_cost_line[actual_usd]. No connector, database, report model, commit or remote repository was changed in this documentation pass.

**Limitations:** No new Power BI screenshots or PDF export were fabricated. Existing PDF export must be visually checked against the final saved PBIP before public use. No software licence was selected on the owner's behalf. Third-party data redistribution rights remain to be checked individually.

**Next:** Review the release checklist, verify third-party dataset terms, decide the project software licence, capture current Power BI evidence if desired, then run the final staged-diff and secret scan before publication.


### Session 18 - 2027-01-02 - Project licence

**Built:** Added the root MIT License for original Atlas source code and documentation, with copyright attributed to Demigod-88. Updated the README and public-release checklist to state the licence scope and explicitly exclude third-party datasets, trademarks and external assets.

**Limitations:** This licence does not clear Volve, Petrobras 3W, NASA C-MAPSS, Brent-price data, images, fonts or other third-party assets for redistribution. Their individual terms and notices still require verification.

### Session 19 - 2027-01-02 - Actual cost by drillship

**Built:** Added `drillship_id` to `gold.fact_phase_cost_line` (taken from `fact_phase_performance`, so rig swaps are respected) and an active relationship to `dim_drillship`.

**Verified:** dbt build of the model passed (10 of 10, including 9 data tests). Actual cost across the five drillships sums to the $10.98bn total with no unassigned rows. Ruff, sqlfluff and 88 pytest tests passed. The edited TMDL loads offline.

**Broke / fixed:** Actual cost was not filtered by drillship, so "Cost variance by drillship" showed identical bars and the Campaign Detail well table repeated wells under every rig.

**Next:** Reopen the PBIP, refresh, check Rig Performance and Campaign Detail, then re-export the PDF and commit it.
**Follow-up:** PDF re-exported after the fix (Rig Performance checked) and README links restored.
