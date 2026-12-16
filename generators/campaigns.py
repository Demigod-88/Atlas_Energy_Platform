"""Step 4: campaign schedule (D04). No randomness: fully determined by config."""
import math
from datetime import timedelta

from generators.config import WELL_TYPES, field_id, field_name, load_config, load_phases


def zone_mean(cfg, role):
    mix = cfg["completion_design_mix"][role]
    return sum(share * int(code[1]) for code, share in mix.items())


def expected_well_hours(cfg, phases, field, well_type):
    """Planned (P50) hours for an average well of this field and type, zone effects included."""
    p50 = {p["code"]: p["p50_hours"] for p in phases if well_type in p["applies_to_types"]}
    role = "producers" if well_type in ("OP", "GP") else "injectors"
    extra = zone_mean(cfg, role) - 1.0
    zone = cfg["zone_effects"]
    adj = sum(p50[c] * zone[c]["hours_per_extra_zone"] * extra for c in ("CMP-05", "CMP-06", "CMP-07"))
    if "CMP-09" in p50:
        adj += p50["CMP-09"] * extra          # one injectivity test per zone
    m = cfg["multipliers"]
    return (sum(p50.values()) + adj) * m["field_hours"][field] * m["type_hours"][well_type]


def expected_field_well_hours(cfg, phases, field):
    f = cfg["fields"][field]
    return sum(f["mix"][t] / f["wells"] * expected_well_hours(cfg, phases, field, t) for t in WELL_TYPES)


def split_wells(total, n):
    base, rem = divmod(total, n)
    return [base + (1 if i < rem else 0) for i in range(n)]


def build_campaigns(cfg=None, phases=None):
    cfg = cfg or load_config()
    phases = phases or load_phases()
    plan = [dict(c) for c in cfg["campaign_plan"]]

    # 1. Split each field's wells across its campaigns, in earliest_start order.
    for name, f in cfg["fields"].items():
        entries = sorted((c for c in plan if c["field"] == name),
                         key=lambda c: (c["earliest_start"], c["rig"]))
        for c, n in zip(entries, split_wells(f["wells"], f["campaigns"])):
            c["wells"] = n

    # 2. Schedule each rig's campaigns in listed order, respecting the minimum gap.
    gap = timedelta(days=cfg["scheduling"]["min_gap_days"])
    rig_free = {}
    for c in plan:
        hours = expected_field_well_hours(cfg, phases, c["field"])
        days = math.ceil(c["wells"] * hours / 24)
        start = c["earliest_start"]
        if c["rig"] in rig_free:
            start = max(start, rig_free[c["rig"]] + gap)
        c["start"], c["end"] = start, start + timedelta(days=days)
        rig_free[c["rig"]] = c["end"]

    # 3. Number campaigns by planned start; name them by order within the field.
    plan.sort(key=lambda c: (c["start"], c["rig"]))
    per_field, out = {}, []
    for i, c in enumerate(plan, start=1):
        per_field[c["field"]] = per_field.get(c["field"], 0) + 1
        out.append({
            "campaign_id": f"C{i:02d}",
            "campaign_name": f"{field_name(c['field'])} Campaign {per_field[c['field']]}",
            "field_id": field_id(c["field"]),
            "primary_drillship_id": c["rig"],
            "planned_start_date": c["start"],
            "planned_end_date": c["end"],
            "actual_start_date": None,
            "actual_end_date": None,
            "planned_well_count": c["wells"],
            "status": "planned",
        })
    return out