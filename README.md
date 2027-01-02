# Atlas Energy Platform

**An end-to-end data platform for offshore well delivery: batch, streaming and CDC ingestion, a tested dimensional warehouse, observability, and a 13-page Power BI command centre.**

[![Atlas CI](https://github.com/Demigod-88/Atlas_Energy_Platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Demigod-88/Atlas_Energy_Platform/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.13-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-336791?logo=postgresql&logoColor=white)
![dbt](https://img.shields.io/badge/dbt-Core-ff694a?logo=dbt&logoColor=white)
![Airflow](https://img.shields.io/badge/Apache-Airflow-017CEE?logo=apacheairflow&logoColor=white)
![Kafka](https://img.shields.io/badge/Apache-Kafka-231F20?logo=apachekafka&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-PBIP-F2C811?logo=powerbi&logoColor=black)
[![License: MIT](https://img.shields.io/badge/code-MIT-green)](LICENSE)

![Executive Portfolio page](docs/images/executive-portfolio.png)

**[View the full report (PDF)](powerbi/exports/Atlas_Energy_Report.pdf)** · [Architecture](docs/ARCHITECTURE.md) · [Business requirements](docs/BRD.md) · [Data dictionary](docs/DATA_DICTIONARY.md)

## The problem

A well-delivery organisation needs one answer to questions that usually live in separate systems: Are campaigns on time and on budget? Why did cost move, through time, rates or something else? Where is non-productive time coming from? Can the numbers be trusted today?

Atlas answers them for a fictional operator with 150 wells, 3 fields, 14 campaigns, 5 drillships and 24 drilling and completion phases. All company, well, rig and operational records are fictional or synthetic. No employer data is used.

## At a glance

| | |
|---|---|
| **Bronze lake** | 33.4 million rows in 1,152 Parquet files, with idempotent re-ingestion |
| **Warehouse** | 14 dimensions and 15 facts, with SCD2 history and source crosswalks |
| **Semantic model** | 35 tables, 40 DAX measures, 57 relationships |
| **Largest report fact** | 1.89 million well events |
| **Report** | 10 main pages and 3 drill-through pages |
| **Quality** | dbt tests, reconciliation checks, quarantine and pytest suites |

## Architecture

```mermaid
flowchart LR
  subgraph Sources
    GEN["Synthetic generators"]
    FILES["Volve, 3W, C-MAPSS, Brent"]
    OLTP[("WellOps and CMMS<br/>Postgres")]
    REPLAY["Sensor replay"]
  end
  GEN --> OLTP
  GEN --> BR
  FILES --> AF["Airflow batch"] --> BR[("Bronze<br/>Parquet")]
  OLTP -->|Debezium CDC| K[["Kafka"]]
  REPLAY --> K
  K --> SS["Spark Structured<br/>Streaming"]
  SS --> BR
  SS --> OBS[("obs schema")]
  BR --> SV[("Silver<br/>DuckDB + dbt")]
  SV --> STG[("Postgres stg")] --> DBT["dbt-postgres"] --> GD[("Gold<br/>star schema")]
  GD --> PBI["Power BI"]
  AF -.-> OBS
  DBT -.-> OBS
```

## Engineering highlights

- **Cost variance that reconciles.** AFE-to-actual variance is split into time, rate and other effects, and the report shows the unexplained remainder ($0.00).
- **History that stays correct.** Phase performance resolves to the well version in effect at planned start (SCD2).
- **Rerunnable ingestion.** A repeat Bronze load wrote no files and skipped all 1,152 existing batches.
- **Change data capture.** Debezium streams operational changes from Postgres into Kafka.
- **Observability as data.** Freshness, quality results, pipeline runs and incidents are tables, and they have their own report page.
- **Rehearsed failures.** Runbooks cover a [simulated silent feed](docs/runbooks/INCIDENT_001.md) and a [paused CDC connector drill](docs/runbooks/INCIDENT_002.md), including what each drill did not cover.

## The report

| Campaign performance | Cost: AFE, WCE, actual |
|---|---|
| ![Campaign performance](docs/images/campaign-performance.png) | ![Cost analysis](docs/images/cost-afe-wce-actual.png) |
| **NPT and reliability** | **Phase analysis** |
| ![NPT and reliability](docs/images/npt-reliability.png) | ![Phase analysis](docs/images/phase-analysis.png) |
| **Production and injection** | **Data trust** |
| ![Production and injection](docs/images/production-injection.png) | ![Data trust](docs/images/data-trust.png) |

What the report surfaces on this synthetic portfolio:

- Actual hours run 4.1% over plan, and non-productive time is 14.9%.
- Equipment failure is the largest cause of non-productive time.
- Well cost estimate error falls as wells progress towards completion.

<details>
<summary><b>Semantic model diagram</b></summary>

![Power BI semantic model](docs/images/semantic-model.png)

</details>

## Run it locally

Prerequisites: Python 3.13, PostgreSQL 18, Docker Desktop, Power BI Desktop, and the shared platform services (Airflow, Kafka, Spark) in a sibling `../platform` directory.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # then fill in your local credentials
```

Raw source files are published in the [datasets-v1 release](https://github.com/Demigod-88/Atlas_Energy_Platform/releases/tag/datasets-v1). dbt does not read `.env`, so set the connection variables in your shell first:

```powershell
$env:PG_HOST = "localhost"; $env:PG_PORT = "5432"; $env:PG_USER = "de_user"
$env:PG_PASSWORD = "<your password>"; $env:ATLAS_DB = "atlas"; $env:DBT_THREADS = "1"

python -m generators.build_universe
python -m scripts.apply_oltp_schema
python -m scripts.load_oltp
python -m scripts.atlas_bronze_batch
python -m scripts.run_silver
python -m scripts.publish_stg
dbt build --project-dir dbt_gold --profiles-dir dbt_gold --target local
```

Then open `powerbi/Atlas Energy.pbip` and refresh. The model connects to `localhost:5432`, database `atlas`. See [powerbi/README.md](powerbi/README.md) and [streaming/README.md](streaming/README.md).

## Repository map

| Path | Contents |
|---|---|
| `generators/` | Seeded synthetic data generators and invariant tests |
| `dags/` | Airflow DAGs for Bronze to Silver, Silver to Gold, and observability |
| `dbt_silver/`, `dbt_gold/` | Conformance models, star schema and data tests |
| `streaming/` | CDC setup, replay producers and Spark jobs |
| `scripts/`, `pipelines/` | Ingestion, loading, publishing and OLTP SQL |
| `powerbi/` | Power BI Project, theme and PDF export |
| `docs/` | Charter, requirements, architecture, runbooks and [evidence](docs/evidence/README.md) |
| `datasets/sample_outputs/` | Small samples of Gold tables |

## Scope and limits

- This is a single-user portfolio project running locally; the report has no row-level security.
- The lake is a local filesystem rather than object storage.
- Operational data is synthetic, so the findings illustrate the analytics and are not industry benchmarks.

## Licence and data credits

Original code and documentation are released under the [MIT License](LICENSE). Third-party data keeps its own terms: Equinor Volve, Petrobras 3W, NASA C-MAPSS and a public Brent price series. See [DATA_LICENSES.md](DATA_LICENSES.md) for credits.
