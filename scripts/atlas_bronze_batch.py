"""Idempotent local Bronze ingestion for generated Atlas tables and raw public sources."""
import argparse
import hashlib
from collections import defaultdict
from datetime import UTC, datetime

import pandas as pd
import psycopg
import pyarrow as pa
import pyarrow.csv as pacsv
import pyarrow.parquet as pq
from psycopg.types.json import Jsonb

from scripts.runtime_config import REPO_ROOT, lake_root, pg_kwargs

RAW = REPO_ROOT / "datasets" / "raw"
SYNTHETIC = REPO_ROOT / "datasets" / "synthetic"
META = ("ingest_ts", "source_file", "batch_id")
CMAPSS_COLUMNS = ["unit", "cycle", "op_setting_1", "op_setting_2", "op_setting_3"] + [
    f"sensor_{i}" for i in range(1, 22)
]


def _hash_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _inputs():
    result = []
    for path in sorted(SYNTHETIC.glob("*.parquet")):
        result.append((path.stem, path))
    for path in sorted((p for p in RAW.rglob("*.parquet")
                        if p.name.startswith("WELL-") and "petrobras_3w" in p.parts), key=str):
        result.append(("well_sensor_readings", path))
    result.extend([
        ("brent_price_daily", RAW / "brent-daily.csv"),
        ("volve_production_source", next(RAW.rglob("*production data.xlsx"))),
        ("rig_engine_sensor_cycles", RAW / "nasa_cmapss" / "train_FD001.txt"),
    ])
    return [(dataset, path) for dataset, path in result if path.exists()]


def _read(dataset, path):
    suffix = path.suffix.lower()
    if suffix == ".parquet":
        return pq.read_table(path)
    if suffix == ".xlsx":
        return pa.Table.from_pandas(pd.read_excel(path, sheet_name="Daily Production Data"),
                                    preserve_index=False)
    if suffix == ".csv":
        return pacsv.read_csv(path)
    if suffix == ".txt" and path.name == "train_FD001.txt":
        df = pd.read_csv(path, sep=r"\s+", header=None, names=CMAPSS_COLUMNS)
        return pa.Table.from_pandas(df, preserve_index=False)
    raise ValueError(f"Unsupported Bronze source: {path.name}")


def _append_metadata(table, source_file, batch_id, now):
    for name in META:
        if name in table.column_names:
            raise ValueError(f"Source already contains reserved Bronze metadata column {name!r}")
    n = table.num_rows
    table = table.append_column("ingest_ts", pa.array([now] * n, type=pa.timestamp("us", tz="UTC")))
    table = table.append_column("source_file", pa.array([source_file] * n, type=pa.string()))
    return table.append_column("batch_id", pa.array([batch_id] * n, type=pa.string()))


def _record_runs(run_id, stats, started, ended):
    with psycopg.connect(**pg_kwargs()) as conn, conn.cursor() as cur:
        for dataset, value in sorted(stats.items()):
            cur.execute(
                """INSERT INTO obs.pipeline_runs
                   (run_id,dag_id,task_id,start_ts,end_ts,status,rows_in,rows_out,details)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (run_id, "atlas_bronze_batch", dataset, started, ended, "success",
                 value["rows_in"], value["rows_out"], Jsonb(value)),
            )


def run(limit_per_dataset=None, include_raw=True):
    now = datetime.now(UTC)
    started = now
    ingest_date = now.date().isoformat()
    root = lake_root() / "bronze"
    root.mkdir(parents=True, exist_ok=True)
    existing = {p.stem for p in root.rglob("*.parquet")}
    stats = defaultdict(lambda: {"rows_in": 0, "rows_out": 0, "files_written": 0, "files_skipped": 0})
    processed = defaultdict(int)
    run_id = now.strftime("bronze-%Y%m%dT%H%M%S%fZ")

    for dataset, path in _inputs():
        is_raw = path.is_relative_to(RAW)
        if is_raw and not include_raw:
            continue
        if limit_per_dataset is not None and processed[dataset] >= limit_per_dataset:
            continue
        relpath = path.relative_to(REPO_ROOT).as_posix()
        source_hash = _hash_file(path)
        batch_id = hashlib.sha256(f"{dataset}|{relpath}|{source_hash}".encode()).hexdigest()[:24]
        target_dir = root / dataset / f"ingest_date={ingest_date}"
        target = target_dir / f"{batch_id}.parquet"
        processed[dataset] += 1
        if batch_id in existing:
            stats[dataset]["files_skipped"] += 1
            continue
        table = _read(dataset, path)
        rows = table.num_rows
        table = _append_metadata(table, relpath, batch_id, now)
        target_dir.mkdir(parents=True, exist_ok=True)
        pq.write_table(table, target, compression="zstd")
        existing.add(batch_id)
        stats[dataset]["rows_in"] += rows
        stats[dataset]["rows_out"] += table.num_rows
        stats[dataset]["files_written"] += 1

    ended = datetime.now(UTC)
    if stats:
        _record_runs(run_id, stats, started, ended)
    print(f"Bronze run {run_id}: {sum(v['files_written'] for v in stats.values()):,} files written, "
          f"{sum(v['files_skipped'] for v in stats.values()):,} already present.")
    for dataset, value in sorted(stats.items()):
        print(f"{dataset}: {value['rows_out']:,} rows, {value['files_written']} new files, "
              f"{value['files_skipped']} skipped")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit-per-dataset", type=int, help="Process at most this many source files per dataset.")
    parser.add_argument("--synthetic-only", action="store_true", help="Skip raw public source files.")
    args = parser.parse_args()
    run(limit_per_dataset=args.limit_per_dataset, include_raw=not args.synthetic_only)


if __name__ == "__main__":
    main()
