"""Publish every dbt Silver model to Postgres stg through DuckDB's postgres extension."""
import json
from datetime import UTC, datetime

import duckdb
import psycopg
from psycopg.types.json import Jsonb

from scripts.runtime_config import REPO_ROOT, duckdb_path, pg_kwargs


def _attach_postgres(con):
    cfg = pg_kwargs()
    con.execute("INSTALL postgres")
    con.execute("LOAD postgres")
    parts = [("host", cfg["host"]), ("port", cfg["port"]), ("dbname", cfg["dbname"]),
             ("user", cfg["user"]), ("password", cfg["password"])]
    connstr = " ".join(f"{key}={value}" for key, value in parts)
    escaped = connstr.replace("'", "''")
    con.execute(f"ATTACH '{escaped}' AS pg_atlas (TYPE POSTGRES)")


def _silver_models():
    manifest_path = REPO_ROOT / "dbt_silver" / "target" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return sorted(
        (node for node in manifest["nodes"].values()
         if node.get("resource_type") == "model" and node.get("package_name") == "atlas_silver"),
        key=lambda n: (n["schema"], n["name"]),
    )


def _dq_metrics(con):
    checks = [
        ("phase_actual_reconciliation", "unreconciled_phase_count",
         "select count(*) from main_intermediate.phase_actual_reconciliation where not is_reconciled", "0"),
        ("daily_operations_report", "quarantine_rows_missing_reason",
         "select count(*) from main_intermediate.quarantine_daily_report where reason_code is null", "0"),
        ("daily_operations_report", "quarantine_row_count",
         "select count(*) from main_intermediate.quarantine_daily_report", "reported"),
        ("cost_variance_decomposition", "cost_identity_failures",
         "select count(*) from main_staging.stg_cost_variance_decomposition where actual_minus_afe_usd <> time_effect_usd + rate_effect_usd + other_effect_usd", "0"),
        ("wce_snapshots", "close_wce_mismatches",
         "select count(*) from main_staging.stg_wce_snapshots w join main_staging.stg_actual_spend a using (well_id, phase_code, cost_category) where w.snapshot_seq=6 and w.wce_amount_usd<>a.amount_usd", "0"),
        ("xwalk_well_source_conformed", "crosswalk_rows",
         "select count(*) from main_intermediate.xwalk_well_source_conformed", "300"),
    ]
    return [(dataset, name, con.execute(sql).fetchone()[0], threshold)
            for dataset, name, sql, threshold in checks]


def main():
    con = duckdb.connect(str(duckdb_path()))
    _attach_postgres(con)
    models = _silver_models()
    started = datetime.now(UTC)
    total_rows = 0
    con.execute("BEGIN")
    for node in models:
        schema, name = node["schema"], node["name"]
        relation = f'"{schema}"."{name}"'
        target = f'pg_atlas.stg."{name}"'
        count = con.execute(f"select count(*) from {relation}").fetchone()[0]
        exists = con.execute(
            """select count(*)
               from pg_atlas.pg_catalog.pg_tables
               where schemaname = 'stg' and tablename = ?""",
            [name],
        ).fetchone()[0]
        if exists:
            con.execute(f"truncate table {target}")
            con.execute(f"insert into {target} select * from {relation}")
        else:
            con.execute(f"create table {target} as select * from {relation}")
        total_rows += count
        print(f"stg.{name}: {count:,} rows")
    con.execute("COMMIT")

    now = datetime.now(UTC)
    dq = _dq_metrics(con)
    for dataset, name, observed, threshold in dq:
        status = "pass" if threshold == "reported" or str(observed) == threshold else "fail"
        con.execute(
            """insert into pg_atlas.obs.dq_results
               (dataset,layer,check_name,observed,threshold,status,checked_at)
               values (?, 'silver', ?, ?, ?, ?, ?)""",
            [dataset, name, str(observed), threshold, status, now],
        )

    con.execute("DETACH pg_atlas")
    con.close()
    with psycopg.connect(**pg_kwargs()) as conn, conn.cursor() as cur:
        cur.execute(
            """insert into obs.pipeline_runs
               (run_id,dag_id,task_id,start_ts,end_ts,status,rows_in,rows_out,details)
               values (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (now.strftime("silver-publish-%Y%m%dT%H%M%S%fZ"), "atlas_publish_stg", "publish_silver_models",
             started, now, "success", total_rows, total_rows,
             Jsonb({"model_count": len(models), "model_rows": total_rows})),
        )
    print(f"Published {len(models)} Silver tables and {total_rows:,} rows; DQ checks written to obs.dq_results.")


if __name__ == "__main__":
    main()
