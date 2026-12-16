"""Step 8: rig engines (cmms.equipment) and the C-MAPSS run schedule (xwalk_equipment_source).

Only run lengths are read from the C-MAPSS file. The sensor rows are loaded as-is in M1B and
re-dated in Silver using the run schedule built here.
"""
import random
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from generators.config import load_config

RAW_DIR = Path(__file__).resolve().parents[1] / "datasets" / "raw"


def load_unit_lengths(cfg=None, raw_dir=RAW_DIR):
    """{unit: number of cycles} from the C-MAPSS training file."""
    cfg = cfg or load_config()
    name = cfg["engines"]["cmapss_file"]
    matches = sorted(Path(raw_dir).rglob(name))
    if not matches:
        raise FileNotFoundError(f"{name} not found under {raw_dir}")
    counts = Counter()
    with open(matches[0], encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if parts:
                counts[int(parts[0])] += 1
    return dict(sorted(counts.items()))


def build_engines(cfg=None, unit_lengths=None):
    cfg = cfg or load_config()
    unit_lengths = unit_lengths or load_unit_lengths(cfg)
    ecfg, window = cfg["engines"], cfg["history_window"]
    rng = random.Random(f"{cfg['seed']}:engines")
    units = sorted(unit_lengths)
    equipment, runs = [], []

    for ds in cfg["drillships"]:
        build_year = cfg["drillship_reference"][ds]["build_year"]
        for n in range(1, cfg["engines_per_drillship"] + 1):
            eid = f"{ds}-ENG{n}"
            equipment.append({
                "equipment_id": eid,
                "drillship_id": ds,
                "equipment_type": ecfg["equipment_type"],
                "install_date": date(build_year, 1, 1),
                "source_unit_ref": f"C-MAPSS {ecfg['cmapss_subset']} (see xwalk_equipment_source)",
            })
            run_no, run_start = 0, None
            while True:
                unit = rng.choice(units)
                length = unit_lengths[unit]
                if run_no == 0:
                    if build_year < window["start"].year:      # mid-life at the start of the window
                        run_start = window["start"] - timedelta(days=rng.randrange(length))
                    else:
                        run_start = date(build_year, 1, 1)
                run_no += 1
                full_end = run_start + timedelta(days=length - 1)
                fails = full_end <= window["end"]
                valid_to = full_end if fails else window["end"]
                runs.append({
                    "equipment_id": eid,
                    "drillship_id": ds,
                    "source_dataset": "C-MAPSS",
                    "source_subset": ecfg["cmapss_subset"],
                    "source_unit": unit,
                    "run_no": run_no,
                    "valid_from": run_start,
                    "valid_to": valid_to,
                    "unit_cycles": length,
                    "cycles_used": (valid_to - run_start).days + 1,
                    "ends_in_failure": fails,
                })
                if not fails:
                    break
                run_start = full_end + timedelta(days=ecfg["overhaul_days"] + 1)
                if run_start > window["end"]:
                    break
    return {"equipment": equipment, "xwalk_equipment_source": runs}


def engine_failures(runs):
    """[(drillship_id, failure_date, equipment_id)] for every run that ends in a failure."""
    return [(r["drillship_id"], r["valid_to"], r["equipment_id"]) for r in runs if r["ends_in_failure"]]


def make_wear_lookup(runs, start, end):
    """{(drillship_id, date): mean wear over the rig's engines}.

    Wear is the share of the current run already elapsed (0 to 1). An engine that is in
    overhaul or not yet running counts as 0. A missing key means no engine was running.
    """
    engines = {}
    for r in runs:
        engines.setdefault(r["drillship_id"], set()).add(r["equipment_id"])
    total = {}
    for r in runs:
        day, last = max(r["valid_from"], start), min(r["valid_to"], end)
        while day <= last:
            key = (r["drillship_id"], day)
            total[key] = total.get(key, 0.0) + ((day - r["valid_from"]).days + 1) / r["unit_cycles"]
            day += timedelta(days=1)
    return {k: v / len(engines[k[0]]) for k, v in total.items()}