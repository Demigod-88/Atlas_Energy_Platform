"""Write generated tables to Parquet."""
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

REPO_ROOT = Path(__file__).resolve().parents[1]
SYNTHETIC_DIR = REPO_ROOT / "datasets" / "synthetic"


def write_table(name, rows, out_dir=SYNTHETIC_DIR):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.parquet"
    table = pa.Table.from_pylist(rows)
    # Columns that are entirely null have no usable type; store them as strings.
    schema = pa.schema([
        pa.field(f.name, pa.string()) if pa.types.is_null(f.type) else f
        for f in table.schema
    ])
    pq.write_table(table.cast(schema), path)
    return path