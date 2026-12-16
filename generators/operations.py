"""Synthetic CMMS, HSE and monthly field operating cost tables."""
import random
from datetime import date, datetime, timedelta

from generators.config import load_config


def _poisson(rng, lam):
    threshold, product, count = 2.718281828459045 ** (-lam), 1.0, 0
    while product > threshold:
        product *= rng.random()
        count += 1
    return count - 1


def build_operations(cfg=None, execution_tables=None, plan_tables=None):
    cfg = cfg or load_config()
    execution_tables = execution_tables or {}
    plan_tables = plan_tables or {}
    rng = random.Random(f"{cfg['seed']}:operations")
    npt = execution_tables.get("npt_events", [])
    assignments = execution_tables.get("well_rig_assignment", [])
    phases = execution_tables.get("phase_execution", [])
    wells = {w["well_id"]: w for w in execution_tables.get("well_master", [])}

    work_orders, technicians, faults = [], [], []
    for i, (code, label) in enumerate((("ENG", "Main engine fault"), ("HYD", "Hydraulic fault"),
                                        ("ELE", "Electrical fault"), ("GEN", "General maintenance")), start=1):
        faults.append({"fault_code_id": f"FC-{code}", "fault_code": code, "description": label})
    for i in range(1, 21):
        technicians.append({"technician_id": f"TECH-{i:03d}", "technician_name": f"Technician {i:03d}",
                            "trade": ("mechanical", "electrical", "instrumentation")[i % 3]})
    for i, event in enumerate((e for e in npt if e.get("equipment_id")), start=1):
        opened = event["end_ts"]
        duration = timedelta(hours=rng.randint(18, 60))
        work_orders.append({
            "work_order_id": f"WO-{i:05d}", "equipment_id": event["equipment_id"],
            "drillship_id": event["drillship_id"], "wo_type": "corrective",
            "priority": rng.choice(("high", "urgent")), "opened_at": opened,
            "closed_at": opened + duration, "status": "closed",
            "technician_id": f"TECH-{rng.randint(1,20):03d}", "fault_code_id": "FC-ENG",
            "linked_npt_id": event["npt_id"],
        })

    # Monthly rig exposure overlaps only actual operating assignments.
    exposure = {}
    for a in assignments:
        cursor = a["from_ts"]
        while cursor < a["to_ts"]:
            key = (a["drillship_id"], cursor.year, cursor.month)
            month_end = datetime(cursor.year + (cursor.month == 12), cursor.month % 12 + 1, 1)
            until = min(a["to_ts"], month_end)
            exposure[key] = exposure.get(key, 0.0) + (until - cursor).total_seconds() / 3600
            cursor = until
    hse_exposure = [{"drillship_id": rig, "month": date(y, m, 1), "hours": round(h, 2)}
                    for (rig, y, m), h in sorted(exposure.items())]
    phase_by_rig = {}
    for p in phases:
        phase_by_rig.setdefault(p["drillship_id"], []).append(p)
    hse = []
    for row in hse_exposure:
        rig, month, hours = row["drillship_id"], row["month"], row["hours"]
        n = _poisson(rng, hours / 4000 * 1.8)
        month_phases = [p for p in phase_by_rig.get(rig, []) if p["actual_start_ts"].year == month.year and p["actual_start_ts"].month == month.month]
        for j in range(n):
            phase = rng.choice(month_phases) if month_phases else None
            category = rng.choice(["lifting", "marine", "slip_trip", "process_safety"])
            severity = rng.choices((1, 2, 3, 4, 5), (55, 26, 12, 5, 2))[0]
            incident_date = month + timedelta(days=rng.randrange(28))
            hse.append({"incident_id": f"HSE-{len(hse)+1:05d}",
                        "field_id": wells[phase["well_id"]]["field_id"] if phase else None,
                        "well_id": phase["well_id"] if phase else None, "drillship_id": rig,
                        "phase_code": phase["phase_code"] if phase else None,
                        "incident_date": incident_date, "category": category, "severity": severity,
                        "hours_lost": round(rng.lognormvariate(1.2, 0.8), 2),
                        "recordable_flag": severity >= 3})

    # Monthly costs follow fixed cost plus count of active producing wells.
    opex = []
    for field in cfg["fields"]:
        fid = "".join(part[0] for part in field.split("_"))
        for year in range(cfg["history_window"]["start"].year, cfg["history_window"]["end"].year + 1):
            for month in range(1, 13):
                active = sum(1 for w in wells.values() if w["field_id"] == fid and w["well_type"] in ("OP", "GP")
                             and w.get("planned_first_rate_date") and w["planned_first_rate_date"] <= date(year, month, 1))
                for category, fixed, per_well in (("BASE", 1800000, 75000), ("POWER", 300000, 18000), ("CHEMICALS", 220000, 9000)):
                    amount = fixed + active * per_well
                    opex.append({"field_id": fid, "month": date(year, month, 1), "cost_category": category,
                                 "opex_usd": amount})
    return {"work_orders": work_orders, "technicians": technicians, "fault_codes": faults,
            "hse_incidents": hse, "hse_exposure_hours": hse_exposure,
            "field_opex_monthly": opex}
