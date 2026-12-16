"""Idempotently reload generated WellOps/CMMS histories into Postgres."""
from datetime import UTC, datetime

import psycopg
import pyarrow.parquet as pq
from psycopg.types.json import Jsonb

from scripts.runtime_config import REPO_ROOT, pg_kwargs

SYNTHETIC = REPO_ROOT / "datasets" / "synthetic"
LOADS = [
    ("wellops", "phase_catalog", "phase_catalog", ["phase_code", "phase_name", "category", "sequence_no", "applies_to_types"]),
    ("wellops", "campaign", "campaign_master", ["campaign_id", "campaign_name", "field_id", "primary_drillship_id", "planned_start_date", "planned_end_date", "actual_start_date", "actual_end_date", "planned_well_count", "status"]),
    ("wellops", "well", "well_master", ["well_id", "field_id", "campaign_id", "sequence_in_campaign", "well_name", "well_type", "completion_design", "zone_count", "target_depth_m", "planned_first_rate_date", "actual_first_rate_date", "planned_initial_rate", "rate_unit", "status"]),
    ("cmms", "equipment", "equipment", ["equipment_id", "drillship_id", "equipment_type", "install_date", "source_unit_ref"]),
    ("cmms", "technicians", "technicians", ["technician_id", "technician_name", "trade"]),
    ("cmms", "fault_codes", "fault_codes", ["fault_code_id", "fault_code", "description"]),
    ("wellops", "well_phase_plan", "well_phase_plan", ["well_id", "phase_code", "planned_hours_p10", "planned_hours_p50", "planned_hours_p90", "planned_start_ts", "planned_end_ts", "planned_drillship_id", "plan_version"]),
    ("wellops", "phase_execution", "phase_execution", ["phase_execution_id", "well_id", "phase_code", "drillship_id", "status", "actual_start_ts", "actual_end_ts", "actual_hours", "npt_hours", "last_updated_ts"]),
    ("wellops", "daily_report", "daily_operations_report", ["report_id", "well_id", "report_date", "phase_code", "report_type", "depth_md_m", "activity_code", "activity_hours", "activity_state", "state_detail", "summary_text"]),
    ("wellops", "npt_event", "npt_events", ["npt_id", "well_id", "phase_code", "drillship_id", "start_ts", "end_ts", "hours", "cause_category", "description", "equipment_id"]),
    ("wellops", "well_rig_assignment", "well_rig_assignment", ["well_id", "drillship_id", "from_ts", "to_ts", "reason"]),
    ("wellops", "afe_phase_cost", "afe_phase_cost", ["afe_id", "well_id", "phase_code", "cost_category", "afe_amount_usd", "planned_hours", "planned_rate_usd_hr"]),
    ("wellops", "afe_header_revision", "afe_header_revisions", ["afe_id", "well_id", "revision_no", "revision_date", "approved_amount_usd", "revision_type", "reason"]),
    ("wellops", "wce_snapshot", "wce_snapshots", ["well_id", "phase_code", "cost_category", "snapshot_date", "snapshot_seq", "wce_amount_usd", "well_pct_complete"]),
    ("wellops", "actual_spend", "actual_spend", ["posting_id", "well_id", "phase_code", "cost_category", "posting_date", "amount_usd", "hours", "rate_usd_hr"]),
    ("wellops", "injectivity_test", "injectivity_test_results", ["test_id", "well_id", "zone_no", "test_date", "step_no", "injection_rate_sm3d", "pressure_bar", "injectivity_index"]),
    ("cmms", "work_orders", "work_orders", ["work_order_id", "equipment_id", "drillship_id", "wo_type", "priority", "opened_at", "closed_at", "status", "technician_id", "fault_code_id", "linked_npt_id"]),
]


def _rows(parquet_path, columns):
    rows = pq.read_table(parquet_path, columns=columns).to_pylist()
    if parquet_path.stem == "phase_catalog":
        for row in rows:
            row["applies_to_types"] = row["applies_to_types"].split(",")
    return [tuple(row[c] for c in columns) for row in rows]


def main():
    absent = [name for _, _, name, _ in LOADS if not (SYNTHETIC / f"{name}.parquet").exists()]
    if absent:
        raise FileNotFoundError("Missing generated Parquet tables: " + ", ".join(absent))
    run_id = datetime.now(UTC).strftime("universe-%Y%m%dT%H%M%SZ")
    truncate = ", ".join(f"{schema}.{table}" for schema, table, _, _ in reversed(LOADS))
    counts = []
    with psycopg.connect(**pg_kwargs()) as conn, conn.cursor() as cur:
        cur.execute(f"TRUNCATE {truncate} RESTART IDENTITY CASCADE")
        for schema, table, source, columns in LOADS:
            rows = _rows(SYNTHETIC / f"{source}.parquet", columns)
            cols = ", ".join(columns)
            with cur.copy(f"COPY {schema}.{table} ({cols}) FROM STDIN") as copy:
                for row in rows:
                    copy.write_row(row)
            counts.append((source, len(rows)))
        total = sum(n for _, n in counts)
        cur.execute(
            """INSERT INTO obs.pipeline_runs
               (run_id,dag_id,task_id,start_ts,end_ts,status,rows_in,rows_out,details)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (run_id, "atlas_generate_universe", "load_wellops_cmms",
             datetime.now(UTC), datetime.now(UTC), "success",
             total, total, Jsonb({"tables": dict(counts)})),
        )
    print(f"Loaded {total:,} rows into {len(LOADS)} WellOps/CMMS tables.")
    for name, count in counts:
        print(f"{name}: {count:,}")


if __name__ == "__main__":
    main()
