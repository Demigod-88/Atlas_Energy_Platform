"""Shared Airflow callbacks for Atlas run observability."""
from __future__ import annotations

from datetime import UTC, datetime

import psycopg
from psycopg.types.json import Jsonb

from scripts.runtime_config import pg_kwargs


def _record(context: dict, status: str) -> None:
    dag_run = context.get("dag_run")
    if dag_run is None:
        return
    ended = datetime.now(UTC)
    started = dag_run.start_date or ended
    try:
        with psycopg.connect(**pg_kwargs()) as conn, conn.cursor() as cur:
            cur.execute(
                """INSERT INTO obs.pipeline_runs
                   (run_id, dag_id, task_id, start_ts, end_ts, status, rows_in, rows_out, details)
                   VALUES (%s, %s, %s, %s, %s, %s, NULL, NULL, %s)""",
                (
                    f"airflow-{dag_run.run_id}",
                    dag_run.dag_id,
                    "__dag__",
                    started,
                    ended,
                    status,
                    Jsonb({"run_id": dag_run.run_id, "logical_date": str(dag_run.logical_date)}),
                ),
            )
    except (psycopg.Error, OSError, ValueError) as exc:  # callbacks must not mask the original DAG result
        print(f"Atlas observability callback could not write pipeline_runs: {exc}")


def log_dag_failure(context: dict) -> None:
    _record(context, "failed")


def log_dag_success(context: dict) -> None:
    _record(context, "success")
