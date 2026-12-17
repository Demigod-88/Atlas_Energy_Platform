<div align="center">

# 🛢️ Atlas Energy Platform

*An end-to-end data engineering project — batch + streaming + CDC → tested warehouse → BI — built on an offshore well-delivery business problem.*

![Status](https://img.shields.io/badge/status-M0%E2%80%93M4%20complete-brightgreen)
![Python](https://img.shields.io/badge/python-3.13-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-336791?logo=postgresql&logoColor=white)
![dbt](https://img.shields.io/badge/dbt-core%20v1-ff694a?logo=dbt&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-processing-FFF100)
![Power BI](https://img.shields.io/badge/Power%20BI-command%20center-F2C811?logo=powerbi&logoColor=black)
![License](https://img.shields.io/badge/data-fictional%20%2F%20synthetic-orange)

</div>

---

An offshore **well delivery platform** for a fictional operator: **150 wells** across **3 fields**, **14 campaigns** on **5 drillships**, with planned-vs-actual ⏱️ **time** and 💰 **AFE vs WCE vs actual** cost tracked for all 24 drilling and completion phases — built locally first (PostgreSQL, DuckDB, Kafka, Airflow, dbt), with a Power BI executive command center and a documented cloud migration path.

> ⚠️ **All company names, wells, rigs, rates and costs are fictional or synthetic.** Real public datasets (Equinor Volve, Petrobras 3W, NASA C-MAPSS, Brent spot prices) are used and attributed under their licences; no proprietary or employer data appears anywhere in this project.

---

## 🎯 What this demonstrates

Not a dashboard project — a **data platform**. The engineering claims it makes, and where to verify each:

| Engineering skill | Where it's shown |
|---|---|
| 🧪 **Tested, invariant-enforced data** | 14 generator invariants as pytest, dbt tests on every key/relationship, exact cost-variance decomposition reconciled to the cent (`dbt_gold/tests`, `generators/tests`) |
| 🔁 **Idempotent, replayable pipelines** | Bronze keyed on source content hash; Silver rebuild-from-Bronze reproduces byte-identically (`scripts/verify_silver_rebuild.py`) |
| 🗺️ **Data modelling** | Medallion Bronze→Silver→Gold; SCD2 for wells/rigs/equipment; 15 facts + 14 dimensions star schema with conformed crosswalks |
| 🌊 **Batch + streaming + CDC in one platform** | Kafka/Debezium CDC, sensor replay with gaps & out-of-order, Spark Structured Streaming alerts, DLQ handling |
| 🔭 **Data quality & trust** | `obs` schema: freshness monitoring, DQ results, quarantine with reason codes, reconciliation checks scheduled in Airflow |
| ⚡ **Query optimisation** | Multi-million-row fact, `EXPLAIN ANALYZE` before/after with BRIN index + partitioning (`docs/evidence/M3_QUERY_OPTIMIZATION.md`) |
| 🔄 **CI/CD** | GitHub Actions: ruff + sqlfluff lint, pytest, DAG integrity, dbt build on sample fixtures |
| 📊 **Analytics serving** | Power BI Import model over Postgres Gold; row-level security by field |

## ✨ What it does

| | Feature | Detail |
|---|---|---|
| 🌍 | **Synthetic campaign universe** | A rule-driven generator (seeded, deterministic) producing 150+ wells, 3 fields, 14 campaigns, 5 drillships, 24 phases, AFE/WCE/actual cost lines, NPT, daily reports, injectivity tests, HSE and opex. Invariants I-01 to I-14 enforced by pytest. |
| 🥉→🥈→🏆 | **Medallion lakehouse** | Bronze (immutable Parquet, content-hash idempotent) → Silver (typed, conformed, SCD2, quarantine with reason codes — DuckDB + dbt-duckdb) → Stage (Postgres `stg`) → Gold (Postgres star schema, dbt-postgres). |
| 🌊 | **Streaming & CDC** | Debezium CDC from operational Postgres (`wellops`, `cmms`) into Kafka, plus a sensor replay producer (3W well sensors, C-MAPSS rig engines) with speed factor, gap injection and out-of-order delivery. PySpark Structured Streaming raises campaign-tracker alerts (behind-plan past P90, NPT), 3W anomaly alerts and rig-engine RUL alerts; poison messages land in a DLQ. |
| 🔭 | **Observability** | An `obs` schema with pipeline runs, DQ results, freshness, alerts and incidents; scheduled invariant reconciliations; runbooks per alert type. |
| 📊 | **Power BI command center** | 31-table star model, 40 measures, 57 relationships in Import mode, connected to Postgres Gold; drill-through from portfolio → campaign → well → phase; row-level security per field. |
| 🎯 | **Rediscovers planted signals** | After normalisation the model reveals DS-03 as the weakest rig, a downward learning curve, Manta Deep as the hardest field, and Orion West with the most NPT. |

## 🏗️ Architecture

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
  AF --> BR[("Bronze: Parquet lake")]
  OLTP -->|Debezium CDC| K[["Kafka"]]
  REPLAY --> K
  K --> SS["Spark Structured Streaming"]
  SS --> BR
  SS --> AL[("obs.alerts")]
  BR --> SV[("Silver: Parquet, DuckDB + dbt-duckdb")]
  SV --> STG[("Postgres stg")]
  STG --> DBT["dbt-postgres"]
  DBT --> GD[("Gold star schema")]
  GD --> PBI["Power BI Desktop"]
  AF -.-> OBS[("obs schema")]
  DBT -.-> OBS
  SS -.-> OBS
  OBS --> PBI
```

🐘 **PostgreSQL** and 🦆 **DuckDB** are the core engines; Kafka/Debezium handle streaming and CDC; Spark is used **only** for streaming jobs; Airflow orchestrates. Every choice maps to a Fabric / Databricks / Google Cloud equivalent for a later cloud redo (see `docs/ARCHITECTURE.md` §15).

## 📁 Repo layout

| Path | Contents |
| --- | --- |
| 📚 `docs/` | Charter, BRD, architecture, data dictionary, synthetic data spec, build plan, build log, runbooks, evidence |
| ⚙️ `generators/` | Synthetic data generators, reference YAML, invariant tests |
| 🗄️ `pipelines/` | OLTP schema SQL |
| 🥈 `dbt_silver/` | dbt-duckdb project: conformance, SCD2, quarantine, phase actuals, health index |
| 🏆 `dbt_gold/` | dbt-postgres project: 15 facts + 14 dimensions, invariant tests |
| 🌊 `streaming/` | Kafka topics, CDC setup, campaign replay, sensor producer, Spark jobs |
| 🛠️ `scripts/` | Ingestion, OLTP load, Silver build/publish/verify, dataset inventory |
| 📊 `powerbi/` | Saved semantic model (`Atlas Energy.pbix`) and exports |
| 🔄 `.github/workflows/` | CI: ruff + sqlfluff lint, pytest, DAG integrity, dbt build on sample fixtures |

## 📖 Documentation set

| File | Purpose |
| --- | --- |
| 🎯 `docs/PROJECT_CHARTER.md` | Why Atlas exists: vision, objectives, scope, principles, provenance |
| ❓ `docs/BRD.md` | Business questions, requirements, KPI definitions, traceability |
| 🏗️ `docs/ARCHITECTURE.md` | Layers, streaming, orchestration, observability, Power BI, cloud mapping |
| 📔 `docs/DATA_DICTIONARY.md` | The 24 datasets, glossary, simulation clock, crosswalks, Gold schema |
| 🧬 `docs/SYNTHETIC_DATA_SPEC.md` | Generator rules: well mix, campaigns, phase baselines, cost model, invariants |
| 🗺️ `docs/BUILD_PLAN.md` | Milestones M0–M6 with exit criteria |
| 📝 `docs/BUILD_LOG.md` | Session-by-session build log |

## 📦 Datasets

> 📥 **The raw datasets live on the [`datasets-v1` release](https://github.com/Demigod-88/Atlas_Energy_Platform/releases/tag/datasets-v1)** — they're too large (~2.5 GB, files over GitHub's 100 MB limit) for the repo itself. Look for the *Releases* section on the right-hand sidebar of this repo page (or via the tags dropdown), or go straight to the link above.

| Asset | Extract into | Contents |
| --- | --- | --- |
| 🛢️ `F9A.zip` | `datasets/raw/F9A/` | F9A time-series (rig engine source) |
| ⚙️ `nasa_cmapss.zip` | `datasets/raw/nasa_cmapss/` | NASA C-MAPSS run-to-failure cycles |
| 🌊 `petrobras_3w_0.zip` … `petrobras_3w_9.zip` | `datasets/raw/petrobras_3w/0` … `/9` | Petrobras 3W class folders (real WELL-* instances) |
| 📄 `volve.zip` | `datasets/raw/volve/` | Volve production, reports, well technical data, DDRs |

```powershell
# example
Expand-Archive petrobras_3w_4.zip -DestinationPath datasets/raw/petrobras_3w/4
```

After download, run `python scripts/inventory_datasets.py` to reconcile the inventory (`docs/DATASET_INVENTORY.md`).

**Provenance:** Volve production + DDR vocabulary (real, Equinor Open Data Licence), 3W well sensors (real WELL-* instances only; SIMULATED/DRAWN files labelled and excluded), C-MAPSS (real, repurposed as drillship engine health), Brent (real public series). The remaining 19 datasets are synthetic. Gas producers/injectors have no real source data; their rates are synthetic and labelled.

## 🚀 Getting started

```powershell
# prerequisites: Python 3.13, PostgreSQL 18 (native service), Docker (Airflow, Kafka, Debezium, Spark)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # then edit credentials
```

1. 🌍 **Generate the universe** — run the generators (`generators/build_universe.py`), load OLTP (`scripts/load_oltp.py`, `scripts/apply_oltp_schema.py`).
2. 🥉 **Bronze** — `scripts/atlas_bronze_batch.py`: idempotent Parquet ingest into the lake root (`ATLAS_LAKE_ROOT`).
3. 🥈 **Silver** — `scripts/run_silver.py` / `scripts/prepare_silver.py` (dbt-duckdb), then `scripts/publish_stg.py` to load Postgres `stg`; `scripts/verify_silver_rebuild.py` proves reproducibility.
4. 🏆 **Gold** — `dbt build` in `dbt_gold/` (dbt-postgres) builds the star schema and runs invariant tests.
5. 🌊 **Streaming** — `scripts/setup_kafka_topics.py`, `scripts/setup_cdc.py`, then the campaign replay and Spark jobs in `streaming/`.
6. 📊 **Power BI** — open `powerbi/Atlas Energy.pbix`: Import mode, reads Postgres Gold; the report opens offline without Docker running.

🔑 Key environment variables (see `.env.example`): `PG_HOST/PORT/USER/PASSWORD`, `ATLAS_DB`, `KAFKA_BOOTSTRAP_SERVERS`, `KAFKA_CONNECT_URL`, `SEED`, `N_WELLS`, `ATLAS_LAKE_ROOT`, `ATLAS_DUCKDB`.

## 📍 Status

- ✅ **M0–M4 complete** — foundation, synthetic universe + Bronze, Silver, Gold + Power BI model, streaming/CDC with alerts, DLQ and detection-lead evidence.
- 🔜 **M5** — observability hardening and the INCIDENT_001 exercise (silent feed drop caught by the freshness monitor).
- 🔜 **M6** — full ten-page Power BI command center, RLS roles, README walkthrough.

## 📜 Licence & attribution

- 🇳🇴 **Equinor Volve** data — Equinor Open Data Licence (attributed; used for production series and DDR vocabulary only).
- 🇧🇷 **Petrobras 3W** — real WELL-* instances only, attributed.
- 🚀 **NASA C-MAPSS** — NASA Prognostics data repository, repurposed.
- 🎭 **All other content** — fictional/synthetic, created for this project.

---

<div align="center">

*Built to prove one thing end to end: **raw feeds in, tested warehouse out, and every number reconciles — exactly how do you know?***

</div>
