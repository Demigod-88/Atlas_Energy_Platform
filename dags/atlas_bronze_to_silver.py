from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow.sdk import dag, task

PROJECT = Path("/opt/atlas")
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from scripts.airflow_callbacks import log_dag_failure, log_dag_success


def run_checked(args: list[str]) -> None:
    env = os.environ.copy()
    env.update({
        "ATLAS_LAKE_ROOT": "/data/lake/atlas",
        "ATLAS_DUCKDB": "/data/lake/atlas/runtime/atlas_airflow.duckdb",
        "ATLAS_DB": "atlas",
        "DBT_THREADS": "1",
    })
    subprocess.run(args, cwd=PROJECT, env=env, check=True)


@dag(
    dag_id="atlas_bronze_to_silver",
    description="Ingest Atlas Bronze, build Silver in DuckDB, and publish Silver to Postgres stg.",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    tags=["atlas", "batch", "bronze", "silver"],
    on_failure_callback=log_dag_failure,
    on_success_callback=log_dag_success,
)
def atlas_bronze_to_silver():
    @task(execution_timeout=timedelta(minutes=30), retries=1, retry_delay=timedelta(seconds=10))
    def ingest_bronze():
        run_checked(["python", "-m", "scripts.atlas_bronze_batch"])

    @task(execution_timeout=timedelta(minutes=45), retries=1, retry_delay=timedelta(seconds=10))
    def build_silver():
        run_checked(["python", "-m", "scripts.run_silver"])

    @task(execution_timeout=timedelta(minutes=30), retries=1, retry_delay=timedelta(seconds=10))
    def publish_silver_to_stg():
        run_checked(["python", "-m", "scripts.publish_stg"])

    ingest_bronze() >> build_silver() >> publish_silver_to_stg()


atlas_bronze_to_silver()
