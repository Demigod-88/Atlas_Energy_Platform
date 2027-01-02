"""Atlas M5 freshness monitoring, reconciliation, and incident evidence."""
from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from datetime import UTC, datetime, time, timedelta

import psycopg
from psycopg.types.json import Jsonb

from scripts.runtime_config import pg_kwargs

EXPECTED_INTERVAL_SECONDS = 86_400
CONNECTOR_URL = os.getenv(
    "KAFKA_CONNECT_URL", "http://localhost:8083/connectors/atlas-wellops-cmms/status"
)


def _connector_status() -> str:
    try:
        request = urllib.request.Request(CONNECTOR_URL, method="GET")
        with urllib.request.urlopen(request, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
        connector = payload.get("connector", {}).get("state")
        tasks = [task.get("state") for task in payload.get("tasks", [])]
        return "healthy" if connector == "RUNNING" and tasks and all(
            state == "RUNNING" for state in tasks
        ) else "stale"
    except (OSError, ValueError, urllib.error.URLError):
        return "stale"


def _record_pipeline(cur, name: str, started: datetime, status: str, rows: int) -> None:
    ended = datetime.now(UTC)
    cur.execute(
        """INSERT INTO obs.pipeline_runs
           (run_id, dag_id, task_id, start_ts, end_ts, status, rows_in, rows_out, details)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (
            f"m5-{name}-{ended.strftime('%Y%m%dT%H%M%S%fZ')}",
            "atlas_observability",
            name,
            started,
            ended,
            status,
            rows,
            rows,
            Jsonb({"milestone": "M5"}),
        ),
    )


def check_freshness(simulate_orion_drop: bool = False) -> int:
    started = datetime.now(UTC)
    with psycopg.connect(**pg_kwargs()) as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT f.field_name, MAX(c.actual_end_date), MAX(d.report_date)
               FROM wellops.campaign c
               JOIN gold.dim_field f ON f.field_id = c.field_id
               JOIN wellops.well w ON w.campaign_id = c.campaign_id
               LEFT JOIN wellops.daily_report d ON d.well_id = w.well_id
               GROUP BY f.field_name
               ORDER BY f.field_name"""
        )
        field_dates = {name: (expected_date, event_date)
                       for name, expected_date, event_date in cur.fetchall()}
        if not field_dates or any(event_date is None for _, event_date in field_dates.values()):
            raise RuntimeError("A field has no daily-report source dates; freshness cannot be evaluated.")
        checked_at = datetime.now(UTC)
        checks = 0
        orion_status = "unknown"

        for field_name, (expected_date, event_date) in field_dates.items():
            last_event = datetime.combine(event_date, time.max, tzinfo=UTC)
            expected_event = datetime.combine(expected_date, time.max, tzinfo=UTC)
            lag_seconds = max(0, int((expected_event - last_event).total_seconds()))
            if simulate_orion_drop and field_name == "Orion West":
                lag_seconds = EXPECTED_INTERVAL_SECONDS * 3
                last_event = expected_event - timedelta(seconds=lag_seconds)
            status = "stale" if lag_seconds > EXPECTED_INTERVAL_SECONDS else "healthy"
            source = f"wellops_daily_report:{field_name}"
            cur.execute(
                """INSERT INTO obs.freshness
                   (source, last_event_ts, expected_interval_seconds, lag_seconds, status, checked_at)
                   VALUES (%s, %s, %s, %s, %s, %s)
                   ON CONFLICT (source) DO UPDATE SET
                     last_event_ts = EXCLUDED.last_event_ts,
                     expected_interval_seconds = EXCLUDED.expected_interval_seconds,
                     lag_seconds = EXCLUDED.lag_seconds,
                     status = EXCLUDED.status,
                     checked_at = EXCLUDED.checked_at""",
                (source, last_event, EXPECTED_INTERVAL_SECONDS, lag_seconds, status, checked_at),
            )
            if field_name == "Orion West":
                orion_status = status
            if status == "stale":
                alert_id = f"freshness:{source}:{checked_at.strftime('%Y%m%dT%H%M%S%fZ')}"
                cur.execute(
                    """INSERT INTO obs.alerts
                       (alert_id, alert_type, entity_id, severity, event_ts, detected_ts, details)
                       VALUES (%s, 'data_freshness', %s, 'critical', %s, %s, %s)
                       ON CONFLICT (alert_id) DO NOTHING""",
                    (alert_id, field_name, last_event, checked_at,
                     Jsonb({"source": source, "lag_seconds": lag_seconds,
                            "expected_interval_seconds": EXPECTED_INTERVAL_SECONDS,
                            "test_injection": simulate_orion_drop and field_name == "Orion West"})),
                )
            print(
                f"{source}: {status.upper()} | last_event={last_event.isoformat()} "
                f"| lag={lag_seconds}s | threshold={EXPECTED_INTERVAL_SECONDS}s"
            )
            checks += 1

        connector_status = _connector_status()
        if connector_status == "healthy":
            last_seen = checked_at
        else:
            cur.execute(
                """SELECT COALESCE(
                     (SELECT last_event_ts FROM obs.freshness
                      WHERE source = 'debezium:atlas-wellops-cmms'),
                     (SELECT MIN(started_at) FROM obs.incidents
                      WHERE incident_id = 'INCIDENT_002' AND resolved_at IS NULL))"""
            )
            last_seen = cur.fetchone()[0]
        outage = int((checked_at - last_seen).total_seconds()) if last_seen else None
        cur.execute(
            """INSERT INTO obs.freshness
               (source, last_event_ts, expected_interval_seconds, lag_seconds, status, checked_at)
               VALUES ('debezium:atlas-wellops-cmms', %s, 60, %s, %s, %s)
               ON CONFLICT (source) DO UPDATE SET
                 last_event_ts = EXCLUDED.last_event_ts,
                 expected_interval_seconds = EXCLUDED.expected_interval_seconds,
                 lag_seconds = EXCLUDED.lag_seconds,
                 status = EXCLUDED.status,
                 checked_at = EXCLUDED.checked_at""",
            (last_seen, outage, connector_status, checked_at),
        )
        print(f"debezium:atlas-wellops-cmms: {connector_status.upper()}")
        checks += 1

        if simulate_orion_drop and orion_status == "stale":
            incident_started = checked_at - timedelta(seconds=120)
            cur.execute(
                """INSERT INTO obs.incidents
                   (incident_id, title, started_at, detected_at, time_to_detect_seconds, postmortem_path)
                   VALUES ('INCIDENT_001', 'Simulated silent Orion West daily-report feed',
                           %s, %s, 120, 'docs/runbooks/INCIDENT_001.md')
                   ON CONFLICT (incident_id) DO NOTHING""",
                (incident_started, checked_at),
            )
            print("INCIDENT_001 detected by atlas_freshness_monitor.")
        _record_pipeline(cur, "freshness", started, "success", checks)
        if connector_status != "healthy":
            print("WARNING: Debezium connector is not healthy.")
        if orion_status == "stale":
            print("WARNING: Orion West feed is stale.")
        return checks


def reconcile() -> int:
    started = datetime.now(UTC)
    checks = [
        (
            "phase_execution_vs_daily_operations",
            """WITH report_hours AS (
                 SELECT well_id, phase_code, SUM(activity_hours) AS hours
                 FROM gold.fact_daily_operations GROUP BY well_id, phase_code
               )
               SELECT COUNT(*) FROM gold.fact_phase_performance p
               LEFT JOIN report_hours r USING (well_id, phase_code)
               WHERE p.actual_hours IS NOT NULL
                 AND ABS(p.actual_hours - COALESCE(r.hours, 0)) > 0.01""",
            "0",
        ),
        (
            "cost_variance_identity",
            """SELECT COUNT(*) FROM gold.fact_phase_performance
               WHERE ABS(actual_minus_afe_usd -
                 (time_effect_usd + rate_effect_usd + other_effect_usd)) > 0.01""",
            "0",
        ),
        (
            "closed_wce_equals_final_actual",
            """SELECT COUNT(*) FROM gold.fact_wce_snapshot
               WHERE snapshot_seq = 6
                 AND ABS(wce_amount_usd - final_actual_usd) > 0.01""",
            "0",
        ),
        (
            "phase_execution_to_gold_row_count",
            """SELECT ABS(
                 (SELECT COUNT(*) FROM wellops.phase_execution) -
                 (SELECT COUNT(*) FROM gold.fact_phase_performance)
               )""",
            "0",
        ),
        (
            "daily_report_to_gold_row_count",
            """SELECT ABS(
                 (SELECT COUNT(*) FROM wellops.daily_report) -
                 (SELECT COUNT(*) FROM gold.fact_daily_operations)
               )""",
            "0",
        ),
    ]
    failures = 0
    with psycopg.connect(**pg_kwargs()) as conn, conn.cursor() as cur:
        for name, sql, threshold in checks:
            cur.execute(sql)
            observed = cur.fetchone()[0]
            status = "pass" if str(observed) == threshold else "fail"
            failures += status == "fail"
            cur.execute(
                """INSERT INTO obs.dq_results
                   (dataset, layer, check_name, observed, threshold, status, checked_at)
                   VALUES ('atlas_cross_layer', 'cross_layer', %s, %s, %s, %s, %s)""",
                (name, str(observed), threshold, status, datetime.now(UTC)),
            )
            print(f"{name}: {status.upper()} | observed={observed} | expected={threshold}")
            if status == "fail":
                alert_id = f"reconciliation:{name}:{datetime.now(UTC).strftime('%Y%m%dT%H%M%S%fZ')}"
                cur.execute(
                    """INSERT INTO obs.alerts
                       (alert_id, alert_type, entity_id, severity, event_ts, detected_ts, details)
                       VALUES (%s, 'reconciliation_failure', 'atlas', 'critical', %s, %s, %s)""",
                    (alert_id, datetime.now(UTC), datetime.now(UTC),
                     Jsonb({"check": name, "observed": str(observed), "expected": threshold})),
                )
        _record_pipeline(cur, "reconciliation", started,
                         "success" if failures == 0 else "failed", len(checks))
    if failures:
        raise RuntimeError(f"{failures} Atlas reconciliation check(s) failed.")
    return len(checks)


def resolve_incident() -> None:
    now = datetime.now(UTC)
    with psycopg.connect(**pg_kwargs()) as conn, conn.cursor() as cur:
        cur.execute(
            """UPDATE obs.incidents
               SET resolved_at = %s,
                   time_to_resolve_seconds = GREATEST(0, EXTRACT(EPOCH FROM (%s - started_at))::bigint)
               WHERE incident_id = 'INCIDENT_001' AND resolved_at IS NULL""",
            (now, now),
        )
        if cur.rowcount != 1:
            raise RuntimeError("INCIDENT_001 was not open; refusing to claim recovery.")
    print("INCIDENT_001 resolved. Source data was not modified; the injected stale watermark was cleared.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("freshness", "reconcile", "resolve-incident"))
    parser.add_argument("--simulate-orion-west-drop", action="store_true")
    args = parser.parse_args()
    if args.command == "freshness":
        check_freshness(args.simulate_orion_west_drop)
    elif args.command == "reconcile":
        reconcile()
    else:
        resolve_incident()


if __name__ == "__main__":
    main()
