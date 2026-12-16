"""Post-delivery tables and synthetic equipment/integrity reference events."""
import random
from datetime import timedelta
from decimal import Decimal

from generators.config import load_config


def build_post_delivery(cfg=None, plan_tables=None, execution_tables=None):
    cfg = cfg or load_config()
    plan_tables = plan_tables or {}
    execution_tables = execution_tables or {}
    wells = execution_tables.get("well_master", plan_tables.get("well_master", []))
    plans = plan_tables.get("well_phase_plan", [])
    afe = plan_tables.get("afe_phase_cost", [])
    rng = random.Random(f"{cfg['seed']}:post_delivery")
    by_well = {}
    for p in plans:
        by_well.setdefault(p["well_id"], []).append(p)
    materials = {(r["well_id"], r["phase_code"]): r["afe_amount_usd"] for r in afe
                 if r["phase_code"] == "CMP-07" and r["cost_category"] == "MATERIALS"}

    equipment, tests, inspections = [], [], []
    for well in wells:
        wid, design, zones = well["well_id"], well["completion_design"], well["zone_count"]
        phases = by_well.get(wid, [])
        end = max((p["planned_end_ts"] for p in phases), default=None)
        if end is None:
            continue
        role = "injector" if well["well_type"] in ("WI", "GI") else "producer"
        first_rate = well.get("actual_first_rate_date")
        if first_rate is None:
            lag_range = cfg["post_delivery"]["tie_in_lag_days"][role]
            first_rate = end.date() + timedelta(days=rng.randint(*lag_range))

        # Per-well generic BOM; one zone-specific assembly per zone. Costs reconcile
        # exactly to the planned CMP-07 materials allowance.
        total_cents = int((Decimal(str(materials.get((wid, "CMP-07"), 0))) * 100).quantize(Decimal(1)))
        base, remainder = divmod(total_cents, zones)
        for zone in range(1, zones + 1):
            cost = base + (1 if zone <= remainder else 0)
            equipment.append({
                "component_id": f"{wid}-{design}-Z{zone:02d}", "design_code": design,
                "zone_no": zone, "well_id": wid, "assembly_name": f"Zone {zone} smart completion assembly",
                "component_type": "smart completion assembly",
                "description": f"Generic Atlas zone assembly for {design}; tubing follows well role.",
                "quantity": 1, "unit_cost_usd": Decimal(cost).scaleb(-2),
                "vendor": "Synthetic Atlas vendor", "delivered_date": end.date(),
            })

        if role == "injector":
            field_scale = {"JA": 1.0, "MD": 1.15, "OW": 0.9}[well["field_id"]]
            for zone in range(1, zones + 1):
                test_id = f"TEST-{wid}-Z{zone:02d}"
                for step, rate_factor in enumerate((0.5, 0.75, 1.0), start=1):
                    pressure = 80 + 12 * zone + 18 * step + rng.gauss(0, 2)
                    inj_rate = (3000 if well["well_type"] == "WI" else 250000) * field_scale * rate_factor
                    tests.append({
                        "test_id": test_id, "well_id": wid, "zone_no": zone,
                        "test_date": end.date() - timedelta(days=2) + timedelta(days=step - 1),
                        "step_no": step, "injection_rate_sm3d": round(inj_rate, 2),
                        "pressure_bar": round(pressure, 2),
                        "injectivity_index": round(inj_rate / pressure, 4),
                    })

        inspections.append({"inspection_id": f"INSP-{wid}-01", "well_id": wid,
                            "inspection_type": "post-delivery integrity baseline",
                            "inspection_date": first_rate + timedelta(days=30),
                            "due_date": first_rate + timedelta(days=365),
                            "result": rng.choices(["pass", "monitor", "repair"], [0.88, 0.10, 0.02])[0]})

    return {"smart_completion_equipment": equipment,
            "injectivity_test_results": tests,
            "well_integrity_inspections": inspections}
