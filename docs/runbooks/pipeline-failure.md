# Pipeline failure runbook

## Trigger
An Atlas Airflow DAG or task fails, or exceeds its execution timeout.

## Triage
1. Read the failed task log and identify the first failing operation.
2. Check upstream dependencies and Docker health.
3. Check `obs.pipeline_runs` for the run and recent failures.
4. Check Postgres, Kafka Connect, Kafka and Spark only when the failed task depends on them.

## Recovery
Fix the root cause, confirm the affected input is safe to replay, and rerun the failed DAG. Do not clear or delete data to make a retry pass. Confirm downstream row counts and DQ checks.
