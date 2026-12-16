"""Register local Bronze Parquet folders as DuckDB source views for dbt."""
import re
from datetime import datetime

import duckdb
import pyarrow as pa

from scripts.runtime_config import REPO_ROOT, duckdb_path, lake_root


def _sql_string(value):
    return "'" + value.replace("'", "''") + "'"


def main():
    lake = lake_root().resolve()
    bronze = lake / "bronze"
    if not bronze.exists():
        raise FileNotFoundError(f"Bronze path does not exist: {bronze}")
    db_path = duckdb_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    con.execute("CREATE SCHEMA IF NOT EXISTS bronze")
    for folder in sorted(p for p in bronze.iterdir() if p.is_dir()):
        files = list(folder.rglob("*.parquet"))
        if not files:
            continue
        glob = (folder / "**" / "*.parquet").as_posix()
        con.execute(
            f"CREATE OR REPLACE VIEW bronze.{folder.name} AS "
            f"SELECT * FROM read_parquet({_sql_string(glob)}, union_by_name=true)"
        )

    # The 3W source instance comes from file naming; take the earliest public
    # filename timestamp for each real WELL-* instance without scanning sensor rows.
    instances = {}
    source_root = REPO_ROOT / "datasets" / "raw" / "petrobras_3w"
    for path in source_root.rglob("WELL-*.parquet"):
        match = re.search(r"(WELL-\d+)_(\d{14})", path.name)
        if not match:
            continue
        instance = match.group(1)
        first = datetime.strptime(match.group(2), "%Y%m%d%H%M%S")
        if instance not in instances or first < instances[instance][0]:
            instances[instance] = (first, 0)
        instances[instance] = (instances[instance][0], instances[instance][1] + 1)
    values = [{"source_instance": key, "first_timestamp": val[0], "source_file_count": val[1]}
              for key, val in sorted(instances.items())]
    con.register("_well_source_instances", pa.Table.from_pylist(values))
    con.execute("CREATE OR REPLACE TABLE bronze.well_source_instances AS SELECT * FROM _well_source_instances")
    con.unregister("_well_source_instances")
    con.close()
    print(f"Registered {len(list(bronze.iterdir()))} Bronze sources and {len(values)} 3W instances.")


if __name__ == "__main__":
    main()
