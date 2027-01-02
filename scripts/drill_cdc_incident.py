"""INCIDENT_002 drill: stall the CDC connector, change OLTP data, detect, recover."""

from __future__ import annotations

import sys
import time
import urllib.request

import psycopg

from scripts.atlas_observability import check_freshness, reconcile
from scripts.runtime_config import pg_kwargs

API = "http://localhost:8083/connectors/atlas-wellops-cmms"


def sql(query: str) -> int:
    with psycopg.connect(**pg_kwargs()) as conn:
        return conn.execute(query).rowcount


def connector(action: str, wanted: str) -> None:
    urllib.request.urlopen(urllib.request.Request(f"{API}/{action}", method="PUT"), timeout=10)
    for _ in range(30):
        time.sleep(1)
        body = urllib.request.urlopen(f"{API}/status", timeout=10).read().decode()
        if body.count(f'"{wanted}"') >= 2:  # connector and its task
            print(f"connector is {wanted}")
            return
    raise SystemExit(f"connector did not reach {wanted}")


def run_reconcile() -> None:
    try:
        reconcile()
    except RuntimeError as exc:
        print(exc)


def pause() -> None:
    connector("pause", "PAUSED")
    added = sql(
        """INSERT INTO obs.incidents (incident_id, title, started_at, postmortem_path, cause, remediation)
           VALUES ('INCIDENT_002', 'CDC connector stall', now(), 'docs/runbooks/INCIDENT_002.md',
                   'Drill: Debezium connector paused; changes waited in Postgres',
                   'Resume connector and confirm the change reaches Kafka. Planned: CDC lag alert')
           ON CONFLICT (incident_id) DO NOTHING"""
    )
    if not added:
        print("WARNING: INCIDENT_002 already exists; its original timestamps are kept.")


def change() -> None:
    sql(
        """INSERT INTO wellops.daily_report
           (report_id, well_id, report_date, phase_code, report_type, activity_hours, summary_text)
           VALUES ('DRILL-0001', 'W0150', DATE '2024-06-02', 'CMP-12', 'DCR', 1.0,
                   'Synthetic CDC drill row')"""
    )
    print("inserted DRILL-0001")


def detect() -> None:
    check_freshness()
    found = sql(
        """UPDATE obs.incidents i
           SET detected_at = f.checked_at,
               time_to_detect_seconds = EXTRACT(EPOCH FROM f.checked_at - i.started_at)::bigint
           FROM obs.freshness f
           WHERE f.source = 'debezium:atlas-wellops-cmms' AND f.status = 'stale'
             AND i.incident_id = 'INCIDENT_002' AND i.detected_at IS NULL"""
    )
    print("incident marked detected" if found else "nothing new detected")
    run_reconcile()


def resume() -> None:
    connector("resume", "RUNNING")


def close() -> None:
    sql("DELETE FROM wellops.daily_report WHERE report_id = 'DRILL-0001'")
    check_freshness()
    run_reconcile()
    sql(
        """UPDATE obs.incidents
           SET resolved_at = now(),
               time_to_resolve_seconds = EXTRACT(EPOCH FROM now() - started_at)::bigint
           WHERE incident_id = 'INCIDENT_002' AND resolved_at IS NULL"""
    )
    print("INCIDENT_002 closed")


if __name__ == "__main__":
    steps = {f.__name__: f for f in (pause, change, detect, resume, close)}
    if len(sys.argv) != 2 or sys.argv[1] not in steps:
        raise SystemExit(f"usage: python -m scripts.drill_cdc_incident {'|'.join(steps)}")
    steps[sys.argv[1]]()
