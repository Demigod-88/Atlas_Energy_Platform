"""Step 6: reference tables D01, D03 (+ rate history), D05 (+ design catalogue)."""
from datetime import date

from generators.config import field_id, field_name, load_config, load_phases

ZONE_WORDS = {1: "Single", 2: "Two", 3: "Three"}


def build_field_master(cfg=None):
    cfg = cfg or load_config()
    rows = []
    for key in cfg["fields"]:
        ref = cfg["field_reference"][key]
        rows.append({
            "field_id": field_id(key),
            "field_name": field_name(key),
            "field_type": ref["field_type"],
            "water_depth_m": ref["water_depth_m"],
            "first_oil_date": ref["first_oil_date"],
            "realisation_diff_usd_bbl": ref["realisation_diff_usd_bbl"],
            "spread_rate_usd_day": int(cfg["spread_rate_kusd_day"][key] * 1000),
        })
    return rows


def build_drillship_master(cfg=None):
    cfg = cfg or load_config()
    return [{
        "drillship_id": ds,
        "name": spec["name"],
        "build_year": cfg["drillship_reference"][ds]["build_year"],
        "water_depth_rating_m": cfg["drillship_reference"][ds]["water_depth_rating_m"],
        "contractor": cfg["drillship_reference"][ds]["contractor"],
    } for ds, spec in cfg["drillships"].items()]


def build_rig_rate_history(cfg=None):
    """One period per drillship per calendar year: base dayrate x market multiplier."""
    cfg = cfg or load_config()
    window = cfg["history_window"]
    rows = []
    for ds, spec in cfg["drillships"].items():
        first = max(window["start"].year, cfg["drillship_reference"][ds]["build_year"])
        for year in range(first, window["end"].year + 1):
            rate = spec["base_dayrate_kusd"] * cfg["dayrate_year_multiplier"][year] * 1000
            rows.append({
                "drillship_id": ds,
                "valid_from": date(year, 1, 1),
                "valid_to": date(year, 12, 31),
                "dayrate_usd": int(round(rate, -3)),
            })
    return rows


def build_phase_catalog(phases=None):
    phases = phases or load_phases()
    return [{
        "phase_code": p["code"],
        "phase_name": p["name"],
        "category": p["category"],
        "sequence_no": p["sequence_no"],
        "applies_to_types": ",".join(p["applies_to_types"]),
    } for p in phases]


def build_completion_design_catalog(cfg=None):
    cfg = cfg or load_config()
    rows = []
    for role, label, tubing in (("producers", "producer", "production tubing"),
                                ("injectors", "injector", "injection tubing")):
        for code in sorted(cfg["completion_design_mix"][role], reverse=True):
            z = int(code[1])
            text = (f"{ZONE_WORDS[z]}-zone smart {label}: {z} independently controlled "
                    f"{'interval' if z == 1 else 'intervals'}, each isolated by a packer and fitted with a "
                    f"downhole gauge and a remotely operated flow control valve, completed on a single "
                    f"{tubing} string with a surface-controlled subsurface safety valve.")
            if label == "injector":
                text += " One injectivity test is run per zone."
            rows.append({
                "design_code": code,
                "design_name": f"{z}-zone {label}",
                "well_role": label,
                "zone_count": z,
                "tubing_type": tubing,
                "design_description": text,
            })
    return rows


def build_all_reference():
    return {
        "field_master": build_field_master(),
        "drillship_master": build_drillship_master(),
        "rig_rate_history": build_rig_rate_history(),
        "phase_catalog": build_phase_catalog(),
        "completion_design_catalog": build_completion_design_catalog(),
    }


def main():
    from generators.writer import write_table
    for name, rows in build_all_reference().items():
        print(f"{name}: {len(rows)} rows -> {write_table(name, rows)}")


if __name__ == "__main__":
    main()