"""Replay 3W and C-MAPSS sensor histories to Atlas Kafka topics."""

from __future__ import annotations

import argparse
import random
import time
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pyarrow.parquet as pq
from confluent_kafka import Producer

from scripts.runtime_config import REPO_ROOT
from streaming.logic import encode_event, event_envelope

RAW_DIR = REPO_ROOT / "datasets" / "raw"
SYNTHETIC_DIR = REPO_ROOT / "datasets" / "synthetic"
WELL_TOPIC = "atlas.scada.well_sensors"
ENGINE_TOPIC = "atlas.scada.rig_engine_sensors"


def _producer(bootstrap_servers: str) -> Producer:
    return Producer(
        {
            "bootstrap.servers": bootstrap_servers,
            "acks": "all",
            "enable.idempotence": True,
            "client.id": "atlas-m4-replay",
        }
    )


def _delivery_report(err, msg):
    if err is not None:
        raise RuntimeError(f"Kafka delivery failed for {msg.topic()}: {err}")


def _three_w_mapping(well_id: str) -> tuple[str, int]:
    import duckdb

    path = REPO_ROOT.parent / "data" / "lake" / "atlas" / "silver" / "intermediate" / "xwalk_well_source_conformed.parquet"
    with duckdb.connect() as con:
        row = con.execute(
            """select source_instance, date_shift_days
               from read_parquet(?)
               where well_id = ? and source_dataset = 'Petrobras 3W'""",
            [str(path), well_id],
        ).fetchone()
    if row is None:
        raise ValueError(f"no Petrobras 3W mapping for {well_id}")
    return row[0], int(row[1])


def _three_w_files(source_instance: str) -> list[Path]:
    files = sorted(
        (RAW_DIR / "petrobras_3w").glob(f"*/{source_instance}_*.parquet"),
        key=lambda path: path.name,
    )
    if not files:
        raise FileNotFoundError(f"no 3W files for {source_instance}")
    return files


def iter_three_w(
    *,
    well_id: str,
    source_instance: str,
    date_shift_days: int,
    start_ts: datetime | None = None,
    end_ts: datetime | None = None,
    gap_every: int = 0,
    out_of_order: bool = False,
    seed: int = 20260101,
) -> Iterator[dict]:
    rng = random.Random(seed)
    previous = None
    sequence = 0
    for path in _three_w_files(source_instance):
        rows = sorted(pq.read_table(path).to_pylist(), key=lambda row: row["timestamp"])
        for row in rows:
            source_ts = row["timestamp"]
            if source_ts.tzinfo is None:
                source_ts = source_ts.replace(tzinfo=UTC)
            if start_ts is not None and start_ts.tzinfo is None:
                start_ts = start_ts.replace(tzinfo=UTC)
            if end_ts is not None and end_ts.tzinfo is None:
                end_ts = end_ts.replace(tzinfo=UTC)
            if start_ts is not None and source_ts < start_ts:
                continue
            if end_ts is not None and source_ts > end_ts:
                break
            if gap_every and sequence % gap_every == 0:
                sequence += 1
                continue
            shifted_ts = source_ts + timedelta(days=date_shift_days)
            if out_of_order and previous is not None and rng.random() < 0.05:
                shifted_ts = previous - timedelta(seconds=1)
            payload = {
                key: value
                for key, value in row.items()
                if key not in {"timestamp", "class", "state"}
            }
            payload.update(
                {
                    "source_instance": source_instance,
                    "class": row.get("class"),
                    "state": row.get("state"),
                }
            )
            yield event_envelope(
                source="3w",
                source_ts=shifted_ts,
                entity_id=well_id,
                payload=payload,
                sequence=sequence,
            )
            previous = shifted_ts
            sequence += 1


def _engine_run(equipment_id: str, tail_cycles: int) -> dict:
    table = pq.read_table(SYNTHETIC_DIR / "xwalk_equipment_source.parquet")
    rows = [
        row
        for row in table.to_pylist()
        if row["equipment_id"] == equipment_id
    ]
    usable = [row for row in rows if int(row["cycles_used"]) >= tail_cycles]
    if not usable:
        raise ValueError(f"no C-MAPSS run for {equipment_id}")
    return usable[-1]


def _engine_rows(source_unit: int) -> list[dict]:
    path = RAW_DIR / "nasa_cmapss" / "train_FD001.txt"
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            values = line.split()
            if not values or int(values[0]) != source_unit:
                continue
            rows.append(
                {
                    "source_unit": int(values[0]),
                    "cycle": int(values[1]),
                    "op_setting_1": float(values[2]),
                    "op_setting_2": float(values[3]),
                    "op_setting_3": float(values[4]),
                    **{
                        f"sensor_{index}": float(values[index + 4])
                        for index in range(1, 22)
                    },
                }
            )
    if not rows:
        raise ValueError(f"no C-MAPSS rows for unit {source_unit}")
    return rows


def iter_engine(
    *,
    equipment_id: str,
    tail_cycles: int = 40,
) -> Iterator[dict]:
    run = _engine_run(equipment_id, tail_cycles)
    all_rows = _engine_rows(int(run["source_unit"]))
    used = int(run["cycles_used"])
    rows = all_rows[max(0, used - tail_cycles):used]
    for row in rows:
        source_ts = datetime.combine(run["valid_from"], datetime.min.time(), UTC)
        source_ts += timedelta(days=row["cycle"] - 1)
        payload = {
            **row,
            "equipment_id": equipment_id,
            "drillship_id": run["drillship_id"],
            "run_no": int(run["run_no"]),
        }
        yield event_envelope(
            source="cmapss",
            source_ts=source_ts,
            entity_id=equipment_id,
            payload=payload,
            sequence=row["cycle"],
        )


def replay(
    *,
    events: Iterator[dict],
    topic: str,
    bootstrap_servers: str,
    speed_factor: float,
    dry_run: bool,
    max_records: int,
) -> int:
    producer = None if dry_run else _producer(bootstrap_servers)
    previous_ts = None
    count = 0
    for event in events:
        if count >= max_records:
            break
        source_ts = datetime.fromisoformat(event["source_ts"])
        if previous_ts is not None and speed_factor > 0:
            time.sleep(max(0.0, (source_ts - previous_ts).total_seconds() / speed_factor))
        if dry_run:
            print(encode_event(event))
        else:
            producer.produce(
                topic,
                key=event["entity_id"],
                value=encode_event(event),
                on_delivery=_delivery_report,
            )
            producer.poll(0)
        previous_ts = source_ts
        count += 1
    if producer is not None:
        producer.flush(30)
    return count


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=("3w", "engine"), required=True)
    parser.add_argument("--well-id")
    parser.add_argument("--source-instance")
    parser.add_argument("--equipment-id")
    parser.add_argument("--bootstrap-servers", default="localhost:29092")
    parser.add_argument("--speed-factor", type=float, default=3600)
    parser.add_argument("--max-records", type=int, default=1000)
    parser.add_argument("--gap-every", type=int, default=0)
    parser.add_argument("--out-of-order", action="store_true")
    parser.add_argument("--start-ts")
    parser.add_argument("--end-ts")
    parser.add_argument("--tail-cycles", type=int, default=40)
    parser.add_argument("--dry-run", action="store_true")
    return parser


def main() -> None:
    args = _parser().parse_args()
    if args.source == "3w":
        if not args.well_id:
            raise ValueError("--well-id is required for 3W replay")
        source_instance, date_shift_days = _three_w_mapping(args.well_id)
        if args.source_instance and args.source_instance != source_instance:
            raise ValueError(
                f"{args.well_id} maps to {source_instance}, not {args.source_instance}"
            )
        start_ts = datetime.fromisoformat(args.start_ts) if args.start_ts else None
        end_ts = datetime.fromisoformat(args.end_ts) if args.end_ts else None
        events = iter_three_w(
            well_id=args.well_id,
            source_instance=source_instance,
            date_shift_days=date_shift_days,
            start_ts=start_ts,
            end_ts=end_ts,
            gap_every=args.gap_every,
            out_of_order=args.out_of_order,
        )
        topic = WELL_TOPIC
    else:
        if not args.equipment_id:
            raise ValueError("--equipment-id is required for engine replay")
        events = iter_engine(
            equipment_id=args.equipment_id,
            tail_cycles=args.tail_cycles,
        )
        topic = ENGINE_TOPIC
    count = replay(
        events=events,
        topic=topic,
        bootstrap_servers=args.bootstrap_servers,
        speed_factor=args.speed_factor,
        dry_run=args.dry_run,
        max_records=args.max_records,
    )
    print(f"Replayed {count} records to {topic}.")


if __name__ == "__main__":
    main()
