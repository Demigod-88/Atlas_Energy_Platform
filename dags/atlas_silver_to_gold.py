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
    dag_id="atlas_silver_to_gold",
    description="Refresh Postgres stg from the current DuckDB Silver build, then build and test Gold with dbt.",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    tags=["atlas", "batch", "silver", "gold"],
    on_failure_callback=log_dag_failure,
    on_success_callback=log_dag_success,
)
def atlas_silver_to_gold():
    @task(execution_timeout=timedelta(minutes=30), retries=1, retry_delay=timedelta(seconds=10))
    def refresh_stg_from_silver():
        run_checked(["python", "-m", "scripts.publish_stg"])

    @task(execution_timeout=timedelta(minutes=45), retries=1, retry_delay=timedelta(seconds=10))
    def build_gold():
        run_checked([
            "dbt", "build",
            "--project-dir", "dbt_gold",
            "--profiles-dir", "dbt_gold",
            "--target", "local",
        ])

    refresh_stg_from_silver() >> build_gold()


atlas_silver_to_gold()
