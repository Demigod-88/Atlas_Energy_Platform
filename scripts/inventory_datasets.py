"""Atlas dataset inventory v2: summarises and checks what the docs assume."""
import re
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

RAW = Path(sys.argv[1] if len(sys.argv) > 1 else "datasets/raw")
OUT = Path("docs/DATASET_INVENTORY.md")
L, C = [], []
def add(s=""): L.append(s)
def check(n, ok, d): C.append(f"| {n} | {'PASS' if ok else 'FAIL'} | {d} |")

# Brent
b = RAW / "brent-daily.csv"
if b.exists():
    df = pd.read_csv(b)
    d = pd.to_datetime(df.iloc[:, 0], errors="coerce")
    p = pd.to_numeric(df.iloc[:, 1], errors="coerce")
    add(f"## Brent\n{len(df)} rows, {d.min().date()} to {d.max().date()}, null prices {int(p.isna().sum())}, non-positive {int((p<=0).sum())}")
    check("D23 covers 2015-01-01..2025-12-31", d.min() <= pd.Timestamp("2015-01-01") and d.max() >= pd.Timestamp("2025-12-31"), f"{d.min().date()}..{d.max().date()}")
else:
    check("D23 file present", False, "brent-daily.csv missing")

# Volve production / DDR
files = [p for p in RAW.rglob("*") if p.is_file()]
check("D16 Volve production file present", any(re.search(r"production data", p.name, re.IGNORECASE) and p.suffix == ".xlsx" for p in files), "Volve production data.xlsx")
ddr_xml = [p for p in files if p.suffix == ".xml" and re.search(r"daily.?drilling.?report", str(p.parent), re.IGNORECASE)]
check("D09 Volve DDR present", len(ddr_xml) > 0, f"{len(ddr_xml)} XML files under a 'Daily Drilling Report' folder")

# 3W
w = RAW / "petrobras_3w"
agg = defaultdict(lambda: [0, 0])
wells, cols_by_class = set(), {}
for cdir in sorted(w.iterdir()) if w.exists() else []:
    for p in cdir.glob("*.parquet"):
        kind = p.name.split("_")[0]
        kind = "WELL" if kind.startswith("WELL") else kind
        pf = pq.ParquetFile(p)
        a = agg[(cdir.name, kind)]; a[0] += 1; a[1] += pf.metadata.num_rows
        if kind == "WELL": wells.add(p.name.split("_")[0])
        cols_by_class.setdefault(cdir.name, pf.schema_arrow.names)
add("\n## 3W (class folder x source type)\n| folder | type | files | rows |\n|---|---|---|---|")
for (f, k), (n, r) in sorted(agg.items()): add(f"| {f} | {k} | {n} | {r:,} |")
add(f"\nDistinct real WELL instances: {len(wells)}")
cols = set().union(*cols_by_class.values()) if cols_by_class else set()
check("D18 sensor T-JUS-CKGL exists (dictionary assumes)", "T-JUS-CKGL" in cols, "")
check("D18 schema identical across class folders", len({tuple(v) for v in cols_by_class.values()}) <= 1, f"{len(cols)} columns")

# C-MAPSS
nc = RAW / "nasa_cmapss"
add("\n## C-MAPSS\n| file | rows | cols | units | max cycle |\n|---|---|---|---|---|")
for p in sorted(nc.glob("*.txt")):
    x = pd.read_csv(p, sep=r"\s+", header=None)
    add(f"| {p.name} | {len(x)} | {x.shape[1]} | {x[0].nunique()} | {x[1].max()} |")
check("C-MAPSS RUL files present", any(p.name.startswith("RUL_") for p in nc.glob("*.txt")), "needed only for test sets")

OUT.write_text("# Dataset inventory (v2)\n\n" + "\n".join(L) + "\n\n## Checks\n| check | result | detail |\n|---|---|---|\n" + "\n".join(C) + "\n", encoding="utf-8")
print("\n".join(C))