"""D16 post-delivery rate history and auditable well-to-source crosswalk."""
import math
import random
from datetime import timedelta
from pathlib import Path

import pandas as pd

from generators.config import load_config
from generators.engines import RAW_DIR


def _source_file(raw_dir):
    matches = sorted(Path(raw_dir).rglob("*production data.xlsx"))
    if not matches:
        raise FileNotFoundError(f"Volve production data.xlsx not found under {raw_dir}")
    return matches[0]


def build_rates(cfg=None, plan_tables=None, execution_tables=None, raw_dir=RAW_DIR):
    cfg = cfg or load_config()
    plan_tables = plan_tables or {}
    wells = (execution_tables or {}).get("well_master", plan_tables.get("well_master", []))
    source = pd.read_excel(_source_file(raw_dir), sheet_name="Daily Production Data")
    source["DATEPRD"] = pd.to_datetime(source["DATEPRD"]).dt.date
    source = source.sort_values("DATEPRD")
    source_op = source[source["WELL_TYPE"].astype(str).str.upper().eq("OP")]
    source_wi_all = source[source["WELL_TYPE"].astype(str).str.upper().eq("WI")]
    # A few Volve WI-labelled rows have no positive injection volume. Do not
    # use those as injector templates: their oil/gas fields are not injection.
    source_wi = source_wi_all.groupby("WELL_BORE_CODE", group_keys=False).filter(
        lambda g: pd.to_numeric(g["BORE_WI_VOL"], errors="coerce").gt(0).any()
    )
    groups = {"producer": [g.sort_values("DATEPRD") for _, g in source_op.groupby("WELL_BORE_CODE")],
              "injector": [g.sort_values("DATEPRD") for _, g in source_wi.groupby("WELL_BORE_CODE")]}
    groups = {k: sorted(v, key=lambda g: str(g["WELL_BORE_CODE"].iloc[0])) for k, v in groups.items()}
    if not groups["producer"] or not groups["injector"]:
        raise ValueError("Volve source must contain both OP and WI series")

    window_end = cfg["history_window"]["end"]
    rng = random.Random(f"{cfg['seed']}:rates")
    crosswalk, rows = [], []
    role_index = {"producer": 0, "injector": 0}
    for well in sorted(wells, key=lambda r: r["well_id"]):
        role = "producer" if well["well_type"] in ("OP", "GP") else "injector"
        series = groups[role][role_index[role] % len(groups[role])]
        role_index[role] += 1
        source_first = series["DATEPRD"].iloc[0]
        atlas_first = well.get("actual_first_rate_date", well["planned_first_rate_date"])
        shift = (atlas_first - source_first).days
        primary = "BORE_OIL_VOL" if role == "producer" else "BORE_WI_VOL"
        positive = pd.to_numeric(series[primary], errors="coerce").dropna()
        positive = positive[positive > 0]
        # 95th percentile, not the first day: start-up volumes are tiny and inflate the scale
        source_base = float(positive.quantile(0.95)) if len(positive) else 1.0
        scale = float(well["planned_initial_rate"]) / source_base
        crosswalk.append({"well_id": well["well_id"], "source_dataset": "Volve production",
                          "source_well_code": str(series["WELL_BORE_CODE"].iloc[0]),
                          "date_shift_days": shift, "rate_scale": round(scale, 8)})

        if well["well_type"] in ("OP", "WI"):
            columns = ["DATEPRD", "BORE_OIL_VOL", "BORE_GAS_VOL", "BORE_WAT_VOL",
                       "BORE_WI_VOL", "ON_STREAM_HRS", "AVG_WHP_P", "AVG_WHT_P", "AVG_CHOKE_SIZE_P"]
            def scaled(x, scale=scale):
                if pd.isna(x):
                    return None
                return round(max(0.0, float(x) * scale), 4)
            def raw_number(x):
                if pd.isna(x):
                    return None
                return round(max(0.0, float(x)), 4)
            for src in series[columns].itertuples(index=False, name=None):
                day = src[0] + timedelta(days=shift)
                if day < atlas_first or day > window_end:
                    continue
                if well["well_type"] == "OP":
                    oil, gas, water, injection_water = (
                        scaled(src[1]), scaled(src[2]), scaled(src[3]), 0.0
                    )
                else:  # WI: only the injection stream is a valid production measure.
                    oil, gas, water, injection_water = 0.0, 0.0, 0.0, scaled(src[4]) or 0.0
                rows.append({"well_id": well["well_id"], "rate_date": day,
                             "oil_sm3": oil, "gas_sm3": gas,
                             "water_sm3": water, "injection_water_sm3": injection_water,
                             "injection_gas_sm3": 0.0, "on_stream_hours": min(24.0, raw_number(src[5]) or 0.0),
                             "avg_whp": raw_number(src[6]), "avg_wht": raw_number(src[7]),
                             "avg_choke_size": raw_number(src[8]), "data_origin": "real"})
        else:
            planned = float(well["planned_initial_rate"])
            decline = 0.00018 if well["well_type"] == "GP" else 0.000015
            day = atlas_first
            while day <= window_end:
                elapsed = (day - atlas_first).days
                rate = planned * math.exp(-decline * elapsed) if well["well_type"] == "GP" else planned
                rate *= max(0.0, 1 + rng.gauss(0, 0.035))
                rows.append({"well_id": well["well_id"], "rate_date": day,
                             "oil_sm3": 0.0, "gas_sm3": round(rate, 3) if well["well_type"] == "GP" else 0.0,
                             "water_sm3": 0.0, "injection_water_sm3": 0.0,
                             "injection_gas_sm3": round(rate, 3) if well["well_type"] == "GI" else 0.0,
                             "on_stream_hours": round(rng.uniform(20, 24), 2),
                             "avg_whp": round(rng.uniform(100, 250), 2), "avg_wht": round(rng.uniform(45, 85), 2),
                             "avg_choke_size": round(rng.uniform(20, 80), 2), "data_origin": "synthetic"})
                day += timedelta(days=1)
    rows.sort(key=lambda r: (r["well_id"], r["rate_date"]))
    return {"well_rate_daily": rows, "xwalk_well_source": crosswalk}
