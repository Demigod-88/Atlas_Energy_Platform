# Atlas Energy Platform — Architecture (v3, local-first)

> **Implementation status (2026-12-15):** M0–M3 are complete. The filesystem lake, Postgres `wellops`/`cmms`/`stg`/`gold` schemas, 37 Silver models, 66 Gold models, full dbt tests, CI checks, and the saved MCP-validated Power BI semantic model are implemented. M4 and later milestones remain planned.

## 1. Principles

- Raw lands first and is immutable; every other layer rebuilds from it.
- Every job is idempotent and safe to re-run.
- **PostgreSQL and DuckDB are the core engines.** Postgres is the operational (OLTP) store and the warehouse. DuckDB is the processing engine for the lake. Other tools appear only where they are necessary: Kafka and Debezium for streaming and CDC, Spark only for the streaming jobs, Airflow for orchestration.
- Portable choices that map to Fabric, Databricks and Google Cloud (Section 15).
- Run only what the current milestone needs (compose profiles).

## 2. Logical architecture

```mermaid
flowchart LR
  subgraph Sources
    GEN["Synthetic generators + campaign simulator"]
    FILES["Batch files: Volve, 3W, C-MAPSS, Brent"]
    OLTP[("WellOps + CMMS Postgres OLTP")]
    REPLAY["Sensor replay producer"]
  end
  GEN --> OLTP
  GEN --> BR
  FILES --> AF["Airflow batch ingest, DuckDB"]
  AF --> BR[("Bronze: Parquet on local filesystem lake")]
  OLTP -->|Debezium CDC| K[["Kafka"]]
  REPLAY --> K
  K --> SS["Spark Structured Streaming"]
  SS --> BR
  SS --> AL[("obs.alerts")]
  BR --> SV[("Silver: Parquet, DuckDB + dbt-duckdb")]
  SV --> STG[("Postgres stg schema")]
  STG --> DBT["dbt-postgres"]
  DBT --> GD[("Postgres gold star schema")]
  GD --> PBI["Power BI Desktop report"]
  AF -.-> OBS[("obs schema")]
  DBT -.-> OBS
  SS -.-> OBS
  OBS --> PBI
```

## 3. Components and decisions

| Layer | Tool | Role | Decision |
| --- | --- | --- | --- |
| Object storage | Local filesystem at `data/lake/atlas`; optional SeaweedFS S3 endpoint | Local lake storage | Filesystem is the active shared-platform setup; SeaweedFS can be enabled with the `s3` profile |
| Lake format | Parquet, Hive-partitioned | Bronze and Silver | One simple open format. Delta Lake enters at the Fabric and Databricks redo. |
| Batch processing | **DuckDB** (SQL, Python, dbt-duckdb) | Bronze→Silver, validation, DQ checks, exploration | Handles this data volume comfortably on one machine; reads and writes Parquet and S3 |
| OLTP | **PostgreSQL** (`wellops_oltp`) | Schemas `wellops` and `cmms`; logical replication on | Normalised operational systems; the source of CDC |
| Warehouse | **PostgreSQL** (`atlas_dw`) | Schemas `stg`, `gold`, `obs`, `ops` | Power BI connects here; Silver is loaded in through DuckDB's Postgres extension |
| Streaming | Kafka (KRaft), Kafka Connect, Debezium | CDC and sensor topics | Maps to Eventstream or Pub/Sub |
| Stream processing | PySpark Structured Streaming | The only Spark workload | Used where DuckDB cannot help (continuous streaming); retains Spark skills for the cloud redo |
| Transformation | dbt Core v1: `dbt-duckdb` (Silver) and `dbt-postgres` (Gold) | Models, tests, docs, lineage | Two targets, one consistent testing and docs approach |
| Orchestration | Airflow 3.x (patched release) | DAGs, Assets, SLAs, callbacks | Already practised |
| Dashboard | **Power BI Desktop** | Executive command center | Replaces any earlier dashboard tool |
| CI | GitHub Actions | Lint, tests, DAG integrity, dbt build | Uses small sample fixtures |

## 4. Docker layout

The shared platform is in the parent GitHub folder. Its active profiles provide Airflow, Kafka, Debezium Connect, Kafka UI, and Spark. PostgreSQL 18 runs as a native Windows service and publishes on localhost. The active lake root is `ATLAS_LAKE_ROOT` (default `../data/lake/atlas`); the optional SeaweedFS S3-compatible service is in the `s3` profile and is not required for the current batch build. DuckDB and Python ingestion run from the project environment.

## 5. Medallion layers

| Layer | Storage | Rules |
| --- | --- | --- |
| **Bronze** | Parquet on local lake, `bronze/<dataset>/ingest_date=…` | Unmodified source columns plus `ingest_ts`, `source_file`, `batch_id`. Append-only and idempotent by source content hash. |
| **Silver** | Parquet on local lake, `silver/<dataset>/` | Typed, UTC, conformed IDs, de-duplicated, SCD2 for wells, drillships and equipment. Bad rows go to `quarantine/<dataset>` with a reason code. |
| **Stage** | Postgres `stg.<dataset>` | Silver published to the warehouse as dbt input (mirrors the lakehouse→warehouse hop in Fabric) |
| **Gold** | Postgres `gold` | dbt-built star schema |

## 6. Simulation clock and crosswalks

Described in `DATA_DICTIONARY.md` Section 3: one Atlas calendar, with re-dating of real series to each fictional well's first-rate date, and crosswalk tables so every re-dating is auditable.

## 7. OLTP design and the campaign simulator

`wellops` holds the operational record of well delivery: `campaign`, `well`, `phase_execution`, `daily_report`, `npt_event`, `cost_posting`. `cmms` holds `equipment`, `work_orders`, `technicians`, `fault_codes`. History is bulk-loaded; for live demonstrations a **campaign simulator** replays a chosen campaign day by day, inserting daily reports and updating phase status and NPT in `wellops`. Debezium turns each change into a Kafka event.

## 8. Streaming design

| Topic | Source | Content |
| --- | --- | --- |
| `atlas.wellops.phase_execution` (+ `daily_report`, `npt_event`) | Debezium | Live campaign progress |
| `atlas.cmms.work_orders` | Debezium | Maintenance changes |
| `atlas.scada.well_sensors` | Replay (3W) | Pressure and temperature readings |
| `atlas.scada.rig_engine_sensors` | Replay (C-MAPSS) | Engine operating settings and sensors |
| `atlas.alerts` | Streaming jobs | Alerts raised |
| `atlas.dlq` | Any consumer | Messages that fail parsing |

- JSON v1 envelope: `event_id`, `source_ts` (simulation time), `ingest_ts`, entity ID, `payload`. Schema Registry and Avro come in Fallowmesh.
- Replay has a speed factor, gap injection and out-of-order delivery (used heavily on Orion West).
- **Campaign tracker:** compares each open phase's elapsed hours with its P50 and P90 plan; raises a behind-plan alert past P90; raises NPT alerts on new NPT events.
- **Well anomaly logic:** thresholds and rate-of-change on 3W pressure and temperature, with detection lead time measured against labels.
- **Rig engine logic:** health index to predicted RUL, warning and critical thresholds.
- Checkpoints in MinIO, watermarks for late data, `foreachBatch` sink writes alerts to `obs.alerts`. Poison messages go to the DLQ instead of stopping the job.

### M4 implemented streaming and CDC

`scripts/setup_kafka_topics.py` creates the eight topics, and
`scripts/setup_cdc.py` registers the Debezium Postgres connector for the four
CDC tables. `streaming/campaign_replay.py` emits day-by-day campaign updates,
daily reports and NPT events, then restores the OLTP state. The sensor producer
uses the Silver 3W crosswalk and C-MAPSS run schedule, with deterministic
envelopes, configurable speed, gaps and out-of-order delivery.

`streaming/spark_jobs.py` runs three Structured Streaming jobs. Their
`foreachBatch` sinks write to `obs.alert_staging`; a database trigger performs
the idempotent insert into `obs.alerts` and updates
`gold.fact_well_event.detection_lead_time_minutes`. Invalid records are written
to `atlas.dlq`. Checkpoints live on the shared filesystem lake, not MinIO,
matching the M1B storage decision.

## 9. Warehouse and dbt

Silver project (`dbt-duckdb`): sources are Bronze Parquet, models write Silver Parquet. Gold project (`dbt-postgres`): `staging/` (1:1 with `stg`) → `intermediate/` (phase actuals, variance decomposition, WCE accuracy, rig normalisation, cost of delay) → `marts/` (Gold). Tests: unique and not-null on keys, relationships on every foreign key, accepted values, and custom tests for the invariants that apply downstream (cost identity, final WCE = actual, phase hours = daily report hours, campaign totals). Docs via `dbt docs`.

### M3 implemented Gold facts and analytical conventions

The Gold models are under `dbt_gold/models`. All 15 Section 7 facts and all 14 dimensions are materialized in Postgres `gold`; 37 staging wrappers expose Postgres `stg` as dbt sources. `fact_phase_performance` uses one row per well and phase, with the well SCD2 row valid at the phase planned start. The Silver variance decomposition is carried through and checked to the cent. Final WCE is compared with accumulated actual spend at the last snapshot sequence. `dim_date` spans 1987?2026 to cover the complete Brent source history. `fact_well_event` represents labeled sensor event windows; detection lead time remains null until M4 streaming measures it.

Assumptions: cost of delay is a screening estimate using planned initial rate, price on the planned first-rate date, field realization differential, and the oil Sm?-to-bbl conversion; it is not a discounted cash-flow valuation. Daily estimated revenue uses 6 bbl/boe for gas-equivalent conversion and a fixed $4/Mcf gas price; replace these placeholders with approved commercial assumptions before business use. NPT cost impact allocates rig dayrate plus field spread uniformly by hour. Engine health is one row per source cycle/day in this dataset, rather than a daily rollup when more than one cycle exists.

## 10. Airflow DAG catalogue

| DAG | Purpose |
| --- | --- |
| `atlas_generate_universe` | One-off: run generators, load OLTP, write synthetic Parquet |
| `atlas_bronze_batch` | Idempotent batch ingestion (one task group per dataset) |
| `atlas_silver_build` | `dbt-duckdb` run and test, quarantine |
| `atlas_publish_stg` | Silver → Postgres `stg` via DuckDB's Postgres extension |
| `atlas_gold_build` | `dbt-postgres` build, then docs |
| `atlas_observability` | Every five minutes, check field-level source freshness and Debezium connector health; run cross-layer reconciliations into `obs` |
| `atlas_campaign_replay` | Triggers the campaign simulator for a chosen campaign |

Every Atlas DAG has success and failure callbacks that record run status in `obs.pipeline_runs`. Task `execution_timeout` values enforce runtime deadlines; Airflow 3 does not support the legacy SLA callback.

## 11. Observability

| `obs` table | Holds |
| --- | --- |
| `pipeline_runs` | run, dag, task, start, end, status, rows in and out |
| `dq_results` | dataset, layer, check, observed, threshold, status |
| `freshness` | source, last event, expected interval, lag, status |
| `alerts` | type, entity, severity, event time, detected time, details |
| `incidents` | title, started, detected, resolved, time-to-detect, time-to-resolve, postmortem path |

Airflow shows that a task succeeded, not that the data is right; dbt tests and DuckDB checks cover the data. Reconciliations from the invariants (phase hours vs daily reports, cost roll-ups, final WCE = actual) run as scheduled checks.

## 12. Incident response

Runbooks in `docs/runbooks/`, one per alert type. **INCIDENT_001:** the Orion West feed (sensor or operations reporting) goes silent without an error, so any last-known-value view would hide it. The freshness monitor must catch it; the write-up covers detection, triage, fix (restore, backfill, re-run affected Gold) and the design change (show staleness explicitly). **INCIDENT_002 (stretch):** the campaign tracker stalls during a live replay because of CDC lag or a connector stall; CDC lag is monitored as its own signal, distinct from consumer lag.

## 13. Power BI

- **Source:** the Postgres `atlas_dw` Gold schema, via Power BI Desktop's PostgreSQL connector (older versions needed the Npgsql provider installed; check your version). **Import mode**, so the report opens offline without Docker running.
- **Model:** the Gold star schema as-is, with a marked date table, role-playing dates (plan start, actual start, first rate), and relationships matching the dbt tests.
- **Measures:** a documented DAX measure catalogue (time variance, cost variance and its three effects, WCE accuracy, rig performance index, learning curve, cost of delay, TRIR). Keep calculation logic in dbt where it is testable and use DAX for presentation-layer aggregation.
- **Security:** row-level security roles per field.
- **Pages:** the ten pages in the BRD, with drill-through from portfolio to campaign to well to phase.
- **Delivery:** the M3 semantic model is saved as `powerbi/Atlas Energy.pbix`; model-view and readiness evidence are committed under `docs/evidence/`. Publishing to the Power BI service is optional and needs a licence. DuckDB is not a Power BI source here; Power BI reads Postgres.

## 14. CI/CD and performance

- **CI:** ruff and sqlfluff lint, pytest on generators and transformation logic with small fixtures, Airflow DAG import test, `dbt build` on sample data against a disposable Postgres. The full stack is not run in CI.
- **Query-optimisation exercise:** a multi-million-row fact (sensor history or daily reports at scale) in Postgres, a realistic time-window query with `EXPLAIN ANALYZE`, then a BRIN index and monthly partitioning; record plan and timing before and after.
- **Security:** `.env` gitignored; no credentials in compose files or docs.

## 15. Cloud redo mapping (verify service names at redo time)

| Local | Microsoft Fabric | Databricks | Google Cloud |
| --- | --- | --- | --- |
| MinIO + Parquet | OneLake Lakehouse (Delta) | Delta on cloud storage with Unity Catalog | Cloud Storage (+ BigQuery) |
| DuckDB processing | Fabric notebooks / Spark | Notebooks and jobs | BigQuery SQL / Dataproc |
| Postgres warehouse + dbt | Fabric Warehouse | Databricks SQL | BigQuery |
| Spark streaming + Kafka | Eventstream | Structured Streaming + Kafka | Pub/Sub + Dataflow |
| Debezium CDC | Fabric mirroring or CDC connectors | Lakeflow/CDC tooling | Datastream |
| Airflow | Data Factory pipelines | Workflows | Cloud Composer |
| Power BI Desktop report | Power BI service (same report) | Power BI or Databricks dashboards | Power BI or Looker Studio |
| `obs` schema | Monitoring hub + custom tables | System tables + custom tables | Cloud Monitoring + custom tables |

Power BI carries over almost unchanged, since the model and DAX are the same.

## 16. Decided / open

**Decided:** Postgres and DuckDB as core engines; Parquet lake (Delta at the cloud redo); Spark only for streaming; Kafka over Redpanda; Airflow over Dagster; dbt v1; Power BI for the dashboard; one Postgres container per role (OLTP vs warehouse).
**Open:** whether to drop Spark entirely in favour of Python consumers (saves resources, loses Spark practice); whether to add Grafana for operational alerts; dbt v2 trial after M3.
