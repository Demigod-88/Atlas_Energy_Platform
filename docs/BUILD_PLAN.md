# Atlas Energy Platform — Build Plan (v3)

No dates. A milestone is done only when its exit criteria are verified and logged in `BUILD_LOG.md`. The "You should be able to explain" lines are self-checks for you, not a quiz from anyone else.

**Progress (2026-12-29):** M0 through M5 are complete. M1–M5 evidence is consolidated under `docs/evidence/`; fresh verification on 2026-12-28 passed 89 pytest tests, 20 Silver dbt tests, and 72 Gold dbt tests. On 2026-12-29, Kafka Connect connector/task health and Airflow component health were freshly captured. M3 model detail crops were derived from the original Power BI screenshot; no new Desktop capture or refresh was possible because Power BI Desktop was not running. M5 freshness monitoring, Airflow callbacks, scheduled cross-layer reconciliations, alert runbooks, and INCIDENT_001 are implemented and verified. M6 remains open.

**Cut line:** if time runs short, trim M5 extras and M6 polish first. M0–M4 are the core.

---

## M0 — Foundation (complete; see BUILD_LOG.md Session 3)

**Objective:** a clean, reproducible starting point.

**Deliverables**

- Shared platform (see its README) starts and stops cleanly using its existing profiles (airflow, cdc, tools; spark from M4); every service that supports a healthcheck reports healthy and the README smoke tests pass.
- Repo skeleton (`docs/`, `datasets/raw`, `datasets/synthetic`, `generators/`, `pipelines/`, `dbt_silver/`, `dbt_gold/`, `streaming/`, `monitoring/`, `powerbi/`, `scripts/`, `.github/`), `.env.example`, `.gitignore`.
- `scripts/inventory_datasets.py` run; `DATA_DICTIONARY.md` reconciled with your actual files (Volve DDR present? Brent covers 2015–2025?).
- Six well schematics and the smart completions equipment list uploaded to the project; open assumptions A-01 and A-05 confirmed; completion design catalogue and D15 built from them.
- Power BI Desktop installed; a test connection to a Postgres container on localhost works.

**Exit criteria:** platform services healthy and smoke tests passing; the `atlas` database and schemas exist; inventory report committed; BUILD_LOG entry written.

**You should be able to explain:** what a healthcheck proves that "Up" does not; why generator parameters are kept out of the data.

---

## M1 — Data universe and Bronze (M1A and M1B complete; see BUILD_LOG.md Sessions 4–5)

**M1A — Synthetic campaign universe**

- Generators for all synthetic datasets, following `SYNTHETIC_DATA_SPEC.md`: 150 wells, 3 fields, 14 campaigns, 5 drillships, 24 phases, AFE, WCE snapshots, actual spend, NPT, daily reports, injectivity tests, HSE, opex, work orders.
- Invariants I-01 to I-14 implemented as pytest tests; same seed gives identical output.
- Crosswalk tables built (`xwalk_well_source`, `xwalk_equipment_source`).

**M1B — Bronze**

- OLTP schemas (`wellops`, `cmms`) created and bulk-loaded.
- `atlas_bronze_batch`: every dataset lands in Parquet on MinIO with `ingest_ts`, `source_file`, `batch_id`; re-runs create no duplicates.

**Exit criteria:** all tests I-01 to I-14 pass; all 24 datasets in Bronze; row counts logged to `obs.pipeline_runs`.

**You should be able to explain:** why the plan knows field and well type but not rig efficiency; how the cost identity (time + rate + other) is built into the data.

---

## M2 — Silver (DuckDB) (complete; see BUILD_LOG.md Session 6)

**Deliverables**

- `dbt_silver` (dbt-duckdb): unit, timestamp and code standardisation, crosswalk conformance, de-duplication, SCD2 for wells, drillships (rates) and equipment, quarantine with reason codes.
- Phase actuals derived from daily reports and reconciled to `phase_execution`.
- 3W event windows and rig-engine health index with predicted RUL.
- DuckDB data quality checks into `obs.dq_results`; `atlas_publish_stg` loads Silver into Postgres `stg` through DuckDB's Postgres extension.

**Exit criteria:** Silver rebuilt from Bronze reproduces identically; every quarantined row has a reason; phase hours reconcile with daily reports.

**You should be able to explain:** SCD2 and why drillship rates need it; how DuckDB reads and writes Parquet on S3; why bad rows are quarantined, not dropped.

---

## M3 — Gold (Postgres + dbt) and the Power BI model (complete; see BUILD_LOG.md Session 9)

**Deliverables**

- `dbt_gold` (dbt-postgres): all dimensions and facts in `DATA_DICTIONARY.md` Section 7.
- Planned vs actual time and AFE vs WCE vs actual cost per phase and cost category; exact variance decomposition; WCE accuracy by bucket; rig normalisation; learning curve; cost of delay; post-delivery performance.
- dbt tests on every key and relationship, plus the invariant tests (cost identity, final WCE = actual, campaign totals).
- CI pipeline: lint, unit tests, DAG integrity, `dbt build` on sample data.
- **Query-optimisation exercise** completed and written up (before and after `EXPLAIN ANALYZE`).
- Power BI model saved: connected to Gold in Import mode, 31 tables, 40 measures, 57 relationships, marked date table, and model-view evidence captured.

**Exit criteria:** `dbt build` passes; CI is green; **analysis rediscovers the planted signals (I-14):** after normalisation DS-03 is the weakest rig, the learning curve slopes down, Manta Deep is the hardest field, Orion West has the most NPT. The saved semantic model is queryable through the Power BI Authoring MCP and reproduces the same signals.

**You should be able to explain:** the grain of `fact_phase_performance`; why the cost variance identity holds exactly; why BRIN suits time-series here.

---

## M4 — Streaming and CDC (complete; see BUILD_LOG.md Session 11)

**Deliverables**

- Kafka topics per `ARCHITECTURE.md` Section 8; Debezium capturing `wellops` and `cmms` tables.
- Campaign simulator replaying a chosen campaign day by day into `wellops`.
- Replay producer for 3W and rig engine sensors with speed factor, gap injection and out-of-order toggles.
- Spark Structured Streaming jobs: campaign tracker alerts (behind-plan past P90, NPT), 3W anomaly alerts, rig engine RUL alerts, DLQ handling.
- Alerts in `obs.alerts`; 3W detection lead time measured.

**Exit criteria:** during a replayed campaign, a phase that runs past its P90 plan raises an alert; a replayed hydrate event alerts before its labelled window ends; a bad message lands in the DLQ without stopping the job.

**You should be able to explain:** checkpoints and watermarks; CDC lag versus consumer lag; why poison messages must not kill the stream.

---

## M5 — Observability and incident response (complete; see BUILD_LOG.md Session 12)

**Deliverables**

- `atlas_observability` runs every five minutes, checking field-level daily-report freshness and Debezium connector health. Atlas DAGs log success/failure callbacks to `obs.pipeline_runs`; task execution timeouts enforce runtime limits. Airflow 3 no longer supports the legacy SLA callback, so timeouts are used for deadline enforcement. Cross-layer and invariant reconciliations are scheduled into `obs`.
- Runbooks for each alert type in `docs/runbooks/`.
- **INCIDENT_001:** inject a three-day stale Orion West feed watermark, catch it with the freshness monitor, clear the injected lag, and verify recovery. Record detection and resolution in `obs.incidents`. This controlled test does not mutate source rows; a real upstream outage would also require feed restoration and backfill.
- Stretch: INCIDENT_002, the campaign tracker stalls during a live replay.

**Exit criteria:** the incident is caught by the monitor, not by eye; the postmortem names a concrete design change.

**You should be able to explain:** pipeline versus data observability; why "last known value" is a dangerous default.

---

## M6 — Power BI command center

**Deliverables**

- Ten-page report (BRD Section 7) with drill-through from portfolio to campaign to well to phase.
- DAX measure catalogue documented; row-level security roles per field, tested with "view as role".
- Saved as `.pbip` in the repo, plus PDF export and screenshots.
- README with architecture diagram, how to run, results and the incident write-up; walkthrough video (5–10 minutes); small samples of Gold under `datasets/sample_outputs/`.

**Exit criteria:** every BQ in the BRD is answerable from a report page; the README passes the five-minute stranger test; the project lives entirely in GitHub.

**You should be able to explain:** the journey from a raw daily report to a Power BI number, layer by layer; which logic lives in dbt and which in DAX, and why.

---

## After Atlas

1. Extract everything worth keeping from the Claude Project (final `BUILD_LOG.md`, a `LEARNINGS.md`, doc updates) into the repo.
2. Create the next project's workspace.
3. Later, redo Atlas on Fabric, Databricks or Google Cloud using the mapping in `ARCHITECTURE.md` Section 15.
