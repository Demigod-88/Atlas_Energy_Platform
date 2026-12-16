"""Replay a campaign through OLTP updates so Debezium emits CDC events."""

from __future__ import annotations

import argparse
import time
import uuid
from datetime import UTC, datetime, timedelta

import psycopg
from psycopg.types.json import Jsonb

from scripts.runtime_config import pg_kwargs


def _fetch_campaign(
    conn, campaign_id: str
) -> tuple[tuple, list[dict], list[dict], list[dict], list[dict]]:
    with conn.cursor() as cur:
        cur.execute(
            """select c.campaign_id, c.planned_start_date, c.planned_end_date,
                      c.actual_start_date, c.actual_end_date
               from wellops.campaign c where c.campaign_id = %s""",
            (campaign_id,),
        )
        campaign = cur.fetchone()
        if campaign is None:
            raise ValueError(f"unknown campaign {campaign_id}")
        cur.execute(
            """select w.well_id from wellops.well w
               where w.campaign_id = %s order by w.sequence_in_campaign""",
            (campaign_id,),
        )
        wells = [row[0] for row in cur.fetchall()]
        cur.execute(
            """select p.* from wellops.well_phase_plan p
               where p.well_id = any(%s) and p.plan_version = 1
               order by p.planned_start_ts, p.well_id""",
            (wells,),
        )
        plans = [dict(zip([col.name for col in cur.description], row)) for row in cur.fetchall()]
        cur.execute(
            """select p.* from wellops.phase_execution p
               where p.well_id = any(%s) order by p.actual_start_ts, p.well_id""",
            (wells,),
        )
        phases = [dict(zip([col.name for col in cur.description], row)) for row in cur.fetchall()]
        cur.execute(
            """select d.* from wellops.daily_report d
               where d.well_id = any(%s) order by d.report_date, d.report_id""",
            (wells,),
        )
        daily = [dict(zip([col.name for col in cur.description], row)) for row in cur.fetchall()]
        cur.execute(
            """select n.* from wellops.npt_event n
               where n.well_id = any(%s) order by n.start_ts, n.npt_id""",
            (wells,),
        )
        npt = [dict(zip([col.name for col in cur.description], row)) for row in cur.fetchall()]
    return campaign, plans, phases, daily, npt


def _table_columns(conn, table: str) -> list[str]:
    with conn.cursor() as cur:
        cur.execute(
            """select column_name from information_schema.columns
               where table_schema = %s and table_name = %s
               order by ordinal_position""",
            tuple(table.split(".", 1)),
        )
        return [row[0] for row in cur.fetchall()]


def _insert_replay_rows(conn, table: str, rows: list[dict], id_column: str, prefix: str):
    if not rows:
        return
    columns = _table_columns(conn, table)
    for row in rows:
        values = dict(row)
        values[id_column] = f"{prefix}-{row[id_column]}"
        with conn.cursor() as cur:
            cur.execute(
                f"""insert into {table} ({", ".join(columns)})
                    values ({", ".join(["%s"] * len(columns))})
                    on conflict do nothing""",
                [values[column] for column in columns],
            )


def _delete_replay_rows(conn, table: str, id_column: str, prefix: str):
    with conn.cursor() as cur:
        cur.execute(
            f"delete from {table} where {id_column} like %s",
            (f"{prefix}-%",),
        )


def replay_campaign(
    *,
    campaign_id: str,
    speed_factor: float,
    dry_run: bool,
) -> str:
    run_id = f"campaign-{campaign_id}-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
    prefix = f"RPL-{run_id}"
    if dry_run:
        with psycopg.connect(**pg_kwargs()) as conn:
            campaign, plans, phases, daily, npt = _fetch_campaign(conn, campaign_id)
        print(
            f"{campaign_id}: {len(plans)} plans, {len(phases)} phases, "
            f"{len(daily)} reports, {len(npt)} NPT events"
        )
        return run_id

    with psycopg.connect(**pg_kwargs()) as conn:
        campaign, plans, phases, daily, npt = _fetch_campaign(conn, campaign_id)
        started = datetime.now(UTC)
        phase_by_key = {(row["well_id"], row["phase_code"]): row for row in phases}
        original_phase_rows = list(phases)
        with conn.cursor() as cur:
            cur.execute(
                """insert into obs.replay_runs
                   (replay_run_id,replay_type,entity_id,started_at,status,details)
                   values (%s,'campaign',%s,%s,'running',%s)""",
                (run_id, campaign_id, started, Jsonb({"speed_factor": speed_factor})),
            )

        try:
            start = datetime.combine(campaign[1], datetime.min.time(), UTC)
            end = datetime.combine(campaign[2], datetime.min.time(), UTC)
            cursor = start
            inserted_daily = set()
            inserted_npt = set()
            while cursor <= end:
                for plan in plans:
                    key = (plan["well_id"], plan["phase_code"])
                    phase = phase_by_key[key]
                    planned_start = plan["planned_start_ts"]
                    if planned_start.tzinfo is None:
                        planned_start = planned_start.replace(tzinfo=UTC)
                    if cursor < planned_start:
                        continue
                    elapsed = max(0.0, (cursor - planned_start).total_seconds() / 3600)
                    actual_hours = min(float(phase["actual_hours"]), elapsed)
                    status = "complete" if cursor >= phase["actual_end_ts"].replace(tzinfo=UTC) else "in_progress"
                    with conn.cursor() as cur:
                        cur.execute(
                            """update wellops.phase_execution
                               set status=%s, actual_start_ts=%s, actual_end_ts=%s,
                                   actual_hours=%s, last_updated_ts=%s
                               where phase_execution_id=%s""",
                            (
                                status,
                                planned_start,
                                cursor if status == "in_progress" else phase["actual_end_ts"],
                                actual_hours,
                                cursor,
                                phase["phase_execution_id"],
                            ),
                        )
                for row in daily:
                    if row["report_date"] <= cursor.date() and row["report_id"] not in inserted_daily:
                        _insert_replay_rows(
                            conn,
                            "wellops.daily_report",
                            [row],
                            "report_id",
                            prefix,
                        )
                        inserted_daily.add(row["report_id"])
                for row in npt:
                    if row["start_ts"].replace(tzinfo=UTC) <= cursor and row["npt_id"] not in inserted_npt:
                        replay_row = dict(row)
                        replay_row["description"] = f"{row['description'] or ''} [replay {run_id}]"
                        _insert_replay_rows(
                            conn,
                            "wellops.npt_event",
                            [replay_row],
                            "npt_id",
                            prefix,
                        )
                        inserted_npt.add(row["npt_id"])
                conn.commit()
                if speed_factor > 0:
                    time.sleep(1 / speed_factor)
                cursor += timedelta(days=1)

            with conn.cursor() as cur:
                cur.execute(
                    """update obs.replay_runs
                       set ended_at=%s,status='success',details=%s
                       where replay_run_id=%s""",
                    (
                        datetime.now(UTC),
                        Jsonb(
                            {
                                "speed_factor": speed_factor,
                                "phase_updates": len(phases),
                                "daily_reports": len(inserted_daily),
                                "npt_events": len(inserted_npt),
                            }
                        ),
                        run_id,
                    ),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            with conn.cursor() as cur:
                cur.execute(
                    """update obs.replay_runs
                       set ended_at=%s,status='failed',details=details || %s::jsonb
                       where replay_run_id=%s""",
                    (
                        datetime.now(UTC),
                        Jsonb({"error": "campaign replay failed"}),
                        run_id,
                    ),
                )
            conn.commit()
            raise
        finally:
            _delete_replay_rows(conn, "wellops.daily_report", "report_id", prefix)
            _delete_replay_rows(conn, "wellops.npt_event", "npt_id", prefix)
            for row in original_phase_rows:
                with conn.cursor() as cur:
                    cur.execute(
                        """update wellops.phase_execution
                           set status=%s, actual_start_ts=%s, actual_end_ts=%s,
                               actual_hours=%s, npt_hours=%s, last_updated_ts=%s
                           where phase_execution_id=%s""",
                        (
                            row["status"],
                            row["actual_start_ts"],
                            row["actual_end_ts"],
                            row["actual_hours"],
                            row["npt_hours"],
                            row["last_updated_ts"],
                            row["phase_execution_id"],
                        ),
                    )
            conn.commit()
    return run_id


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-id", required=True)
    parser.add_argument("--speed-factor", type=float, default=24)
    parser.add_argument("--dry-run", action="store_true")
    return parser


def main() -> None:
    args = _parser().parse_args()
    run_id = replay_campaign(
        campaign_id=args.campaign_id,
        speed_factor=args.speed_factor,
        dry_run=args.dry_run,
    )
    print(f"Campaign replay complete: {run_id}")


if __name__ == "__main__":
    main()
