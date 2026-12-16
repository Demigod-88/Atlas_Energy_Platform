"""Step 7: planned timeline (D06), AFE lines (D11) and AFE headers (D14).

Integer arithmetic keeps every time-driven line exact to the cent:
hours are held in hundredths and hourly rates in whole dollars,
so hours_h x rate_usd_hr = cents.
"""
from datetime import datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal

from generators.campaigns import build_campaigns
from generators.config import field_id, load_config, load_phases
from generators.reference import build_rig_rate_history
from generators.wells import INJECTOR_TYPES, build_wells

CATEGORIES = ("RIG", "SPREAD", "SERVICES", "MATERIALS", "LOGISTICS", "CONTINGENCY")
NON_TIME = {"SERVICES": "services_kusd", "MATERIALS": "materials_kusd", "LOGISTICS": "logistics_kusd"}


def _d(x):
    return Decimal(str(round(x, 6)))


def _round_int(x):
    return int(x.to_integral_value(rounding=ROUND_HALF_UP))


def _money(cents):
    return Decimal(cents).scaleb(-2)


def zone_factors(cfg, code, z):
    """(hours factor, {cost category: factor}) for a phase in a z-zone design."""
    eff = cfg["zone_effects"].get(code)
    if eff is None:
        return 1.0, {}
    if code == "CMP-09":                       # one injectivity test per zone
        return float(z), {"SERVICES": float(z)}
    extra = z - 1
    hours = 1 + eff.get("hours_per_extra_zone", 0) * extra
    costs = {}
    if "services_per_extra_zone" in eff:
        costs["SERVICES"] = 1 + eff["services_per_extra_zone"] * extra
    if "materials_per_extra_zone" in eff:
        costs["MATERIALS"] = 1 + eff["materials_per_extra_zone"] * extra
    return hours, costs


def planned_hours_h(cfg, phase, field_key, well_type, z):
    """P50 hours for this well and phase, in hundredths of an hour."""
    m = cfg["multipliers"]
    hours_f, _ = zone_factors(cfg, phase["code"], z)
    hours = phase["p50_hours"] * m["field_hours"][field_key] * m["type_hours"][well_type] * hours_f
    return round(hours * 100)


def nontime_cents(cfg, phase, category, field_key, well_type, z):
    _, cost_f = zone_factors(cfg, phase["code"], z)
    m = cfg["multipliers"]
    dollars = (_d(phase[NON_TIME[category]]) * 1000 * _d(cost_f.get(category, 1.0))
               * _d(m["field_cost"][field_key]) * _d(m["type_cost"][well_type]))
    return _round_int(dollars * 100)


def make_rate_lookup(history):
    by_rig = {}
    for r in history:
        by_rig.setdefault(r["drillship_id"], []).append(r)

    def lookup(drillship_id, on):
        periods = by_rig[drillship_id]
        on = min(max(on, periods[0]["valid_from"]), periods[-1]["valid_to"])
        for p in periods:
            if p["valid_from"] <= on <= p["valid_to"]:
                return p["dayrate_usd"]
    return lookup


def build_plans(cfg=None, phases=None, campaigns=None, wells=None):
    cfg = cfg or load_config()
    phases = phases or load_phases()
    campaigns = campaigns or build_campaigns(cfg)
    wells = wells or build_wells(cfg, campaigns)
    lookup = make_rate_lookup(build_rig_rate_history(cfg))
    key_of = {field_id(k): k for k in cfg["fields"]}
    plan_cfg, afe_cfg = cfg["plan"], cfg["afe"]

    wells_by_campaign = {}
    for w in wells:
        wells_by_campaign.setdefault(w["campaign_id"], []).append(w)

    plans, afe_lines, headers, new_wells, new_campaigns = [], [], [], [], []
    for c in campaigns:
        ds = c["primary_drillship_id"]
        approval = c["planned_start_date"] - timedelta(days=afe_cfg["approval_lead_days"])
        rig_hr = round(lookup(ds, approval) / 24)
        cursor = datetime.combine(c["planned_start_date"], time())

        for w in wells_by_campaign[c["campaign_id"]]:
            fkey, wtype, z = key_of[w["field_id"]], w["well_type"], w["zone_count"]
            spread_hr = round(cfg["spread_rate_kusd_day"][fkey] * 1000 / 24)
            afe_id = f"AFE-{w['well_id']}"
            well_total = 0

            for p in phases:
                if wtype not in p["applies_to_types"]:
                    continue
                h50 = planned_hours_h(cfg, p, fkey, wtype, z)
                ratio90 = plan_cfg["p90_ratio_drilling" if p["category"] == "DRILLING" else "p90_ratio_completion"]
                h10, h90 = round(h50 * plan_cfg["p10_ratio"]), round(h50 * ratio90)
                start, end = cursor, cursor + timedelta(seconds=h50 * 36)   # 0.01 h = 36 s
                plans.append({
                    "well_id": w["well_id"], "phase_code": p["code"],
                    "planned_hours_p10": h10 / 100, "planned_hours_p50": h50 / 100, "planned_hours_p90": h90 / 100,
                    "planned_start_ts": start, "planned_end_ts": end,
                    "planned_drillship_id": ds, "plan_version": 1,
                })
                cursor = end

                cents = {"RIG": h50 * rig_hr, "SPREAD": h50 * spread_hr}
                for cat in NON_TIME:
                    cents[cat] = nontime_cents(cfg, p, cat, fkey, wtype, z)
                cents["CONTINGENCY"] = _round_int(Decimal(sum(cents.values())) * _d(cfg["cost"]["contingency_pct"]))

                for cat in CATEGORIES:
                    timed = cat in ("RIG", "SPREAD")
                    afe_lines.append({
                        "afe_id": afe_id, "well_id": w["well_id"], "phase_code": p["code"], "cost_category": cat,
                        "afe_amount_usd": _money(cents[cat]),
                        "planned_hours": h50 / 100 if timed else None,
                        "planned_rate_usd_hr": (rig_hr if cat == "RIG" else spread_hr) if timed else None,
                    })
                    well_total += cents[cat]

            lag = afe_cfg["planned_tie_in_lag_days"]["injector" if wtype in INJECTOR_TYPES else "producer"]
            new_wells.append(dict(w, planned_first_rate_date=(cursor + timedelta(days=lag)).date()))
            headers.append({
                "afe_id": afe_id, "well_id": w["well_id"], "revision_no": 1,
                "revision_date": approval, "approved_amount_usd": _money(well_total),
                "revision_type": "original", "reason": "Original AFE",
            })

        new_campaigns.append(dict(c, planned_end_date=cursor.date()))

    return {
        "campaign_master": new_campaigns, "well_master": new_wells,
        "well_phase_plan": plans, "afe_phase_cost": afe_lines, "afe_header_revisions": headers,
    }