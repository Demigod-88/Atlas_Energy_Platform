"""Step 11: actual cost postings and WCE snapshots (D12/D13)."""
import random
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from generators.config import load_config
from generators.plans import make_rate_lookup
from generators.reference import build_rig_rate_history


def _cents(value):
    return int((Decimal(str(value)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _money(cents):
    return Decimal(cents).scaleb(-2)


def build_costs(cfg=None, plan_tables=None, execution_tables=None):
    """Return actual_spend, wce_snapshots and exact line-level variance effects."""
    cfg = cfg or load_config()
    plan_tables = plan_tables or {}
    execution_tables = execution_tables or {}
    afe = plan_tables.get("afe_phase_cost", [])
    plans = plan_tables.get("well_phase_plan", [])
    executions = execution_tables.get("phase_execution", [])
    assignments = execution_tables.get("well_rig_assignment", [])
    wells = execution_tables.get("well_master", plan_tables.get("well_master", []))

    plan_by_key = {(r["well_id"], r["phase_code"]): r for r in plans}
    exec_by_key = {(r["well_id"], r["phase_code"]): r for r in executions}
    rig_by_well = {r["well_id"]: r["drillship_id"] for r in assignments}
    afe_by_key = {(r["well_id"], r["phase_code"], r["cost_category"]): r for r in afe}
    well_by_id = {r["well_id"]: r for r in wells}
    lookup = make_rate_lookup(build_rig_rate_history(cfg))
    rng = random.Random(f"{cfg['seed']}:costs")

    spend, variance = [], []
    next_posting = 1
    actual_by_line = {}
    for key, baseline in sorted(afe_by_key.items()):
        wid, code, category = key
        p, ex = plan_by_key[(wid, code)], exec_by_key.get((wid, code))
        hours = ex["actual_hours"] if ex else 0.0
        rig = ex["drillship_id"] if ex else rig_by_well.get(wid, p["planned_drillship_id"])
        actual_rate = round(lookup(rig, (ex["actual_start_ts"].date() if ex else p["planned_start_ts"].date())) / 24)
        planned_rate = baseline["planned_rate_usd_hr"]
        planned_hours = baseline["planned_hours"] or 0.0
        afe_c = _cents(baseline["afe_amount_usd"])

        if category == "RIG":
            amount_c = _cents(hours * actual_rate)
        elif category == "SPREAD":
            amount_c = _cents(hours * planned_rate)
        elif category == "CONTINGENCY":
            amount_c = 0
        else:
            # Modest independent scope/material noise; variance is reconciled exactly below.
            amount_c = _cents(float(baseline["afe_amount_usd"]) * rng.lognormvariate(-0.5 * 0.12**2, 0.12))

        end = ex["actual_end_ts"].date() if ex else p["planned_end_ts"].date()
        lag = rng.randint(0, cfg["cost"]["max_posting_lag_days"])
        posting_date = end + timedelta(days=lag)
        actual_by_line[key] = amount_c
        spend.append({
            "posting_id": f"POST-{next_posting:07d}", "well_id": wid, "phase_code": code,
            "cost_category": category, "posting_date": posting_date,
            "amount_usd": _money(amount_c),
            "hours": hours if category in ("RIG", "SPREAD") else None,
            "rate_usd_hr": actual_rate if category == "RIG" else (planned_rate if category == "SPREAD" else None),
        })
        next_posting += 1

        time_effect = _cents((hours - planned_hours) * planned_rate) if category in ("RIG", "SPREAD") else 0
        rate_effect = _cents((actual_rate - planned_rate) * hours) if category == "RIG" else 0
        other_effect = amount_c - afe_c - time_effect - rate_effect
        variance.append({
            "well_id": wid, "phase_code": code, "cost_category": category,
            "actual_minus_afe_usd": _money(amount_c - afe_c),
            "time_effect_usd": _money(time_effect), "rate_effect_usd": _money(rate_effect),
            "other_effect_usd": _money(other_effect),
        })

    # Snapshot sequence: AFE approval, four progress points and close. A phase completed
    # before a snapshot is valued at actual; other phases carry a noisy forecast.
    pcts = [0.0, *cfg["cost"]["wce_snapshot_pcts"], 1.0]
    wce = []
    for wid, well in sorted(well_by_id.items()):
        well_plans = sorted((p for p in plans if p["well_id"] == wid), key=lambda r: r["planned_start_ts"])
        if not well_plans:
            continue
        start = well_plans[0]["planned_start_ts"]
        end = max(p["planned_end_ts"] for p in well_plans)
        for seq, pct in enumerate(pcts, start=1):
            snap_date = (start + (end - start) * pct).date()
            for key, line in sorted(afe_by_key.items()):
                line_wid, code, category = key
                if line_wid != wid:
                    continue
                ex = exec_by_key.get((wid, code))
                if pct == 0:
                    estimate = _cents(line["afe_amount_usd"])
                elif pct == 1 or ex and ex["actual_end_ts"].date() <= snap_date:
                    estimate = actual_by_line[key]
                else:
                    base = _cents(line["afe_amount_usd"])
                    # Forecast error contracts toward zero with progress; seeded per well/line/snapshot.
                    local = random.Random(f"{cfg['seed']}:wce:{wid}:{code}:{category}:{seq}")
                    sigma = 0.18 * (1 - pct)
                    estimate = max(0, _cents((base / 100) * local.lognormvariate(-0.5 * sigma**2, sigma)))
                wce.append({
                    "well_id": wid, "phase_code": code, "cost_category": category,
                    "snapshot_date": snap_date, "snapshot_seq": seq,
                    "wce_amount_usd": _money(estimate), "well_pct_complete": pct * 100,
                })

    originals = list(plan_tables.get("afe_header_revisions", []))
    by_well_afe, by_well_wce = {}, {}
    for row in afe:
        by_well_afe[row["well_id"]] = by_well_afe.get(row["well_id"], 0) + _cents(row["afe_amount_usd"])
    for row in wce:
        if row["snapshot_seq"] == 5:
            by_well_wce[row["well_id"]] = by_well_wce.get(row["well_id"], 0) + _cents(row["wce_amount_usd"])
    supplements = []
    for wid, forecast in sorted(by_well_wce.items()):
        baseline = by_well_afe[wid]
        if forecast > baseline * (1 + cfg["cost"]["afe_supplement_trigger"]) and rng.random() < 0.65:
            snap = next(r for r in wce if r["well_id"] == wid and r["snapshot_seq"] == 5)
            supplements.append({
                "afe_id": f"AFE-{wid}", "well_id": wid, "revision_no": 2,
                "revision_date": snap["snapshot_date"], "approved_amount_usd": _money(forecast - baseline),
                "revision_type": "supplement", "reason": "WCE forecast exceeded original AFE by more than 10%",
            })
    headers = originals + supplements
    return {"actual_spend": spend, "wce_snapshots": wce, "cost_variance_decomposition": variance,
            "afe_header_revisions": headers}
