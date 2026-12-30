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
        "ATLAS_DB": "atlas",
        "PG_HOST": env.get("PG_HOST") or env.get("DE_PG_HOST", "host.docker.internal"),
        "PG_PORT": env.get("PG_PORT") or env.get("DE_PG_PORT", "5432"),
        "PG_USER": env.get("PG_USER") or env.get("DE_PG_USER", "de_user"),
        "PG_PASSWORD": env.get("PG_PASSWORD") or env.get("DE_PG_PASSWORD", ""),
        "KAFKA_CONNECT_URL": "http://kafka-connect:8083/connectors/atlas-wellops-cmms/status",
    })
    subprocess.run(args, cwd=PROJECT, env=env, check=True)


@dag(
    dag_id="atlas_observability",
    description="Check Atlas source freshness and reconcile operational, Silver, and Gold data.",
    start_date=datetime(2026, 1, 1),
    schedule="*/5 * * * *",
    catchup=False,
    default_args={"retries": 1, "retry_delay": timedelta(seconds=30)},
    tags=["atlas", "observability", "m5"],
    on_failure_callback=log_dag_failure,
    on_success_callback=log_dag_success,
)
def atlas_observability():
    @task(execution_timeout=timedelta(minutes=2))
    def check_freshness():
        run_checked(["python", "-m", "scripts.atlas_observability", "freshness"])

    @task(execution_timeout=timedelta(minutes=5))
    def reconcile_layers():
        run_checked(["python", "-m", "scripts.atlas_observability", "reconcile"])

    check_freshness() >> reconcile_layers()


atlas_observability()
