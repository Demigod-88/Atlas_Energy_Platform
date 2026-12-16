"""Step 9: execution. D07 rig assignment, D08 phase execution, D10 NPT, and actual campaign dates.

Hours are held in hundredths of an hour (1 unit = 36 seconds) so the later cost steps stay exact.
Hidden parameters (efficiency, propensity, learning, noise) act here and are never written out.
"""
import itertools
import math
import random
from datetime import datetime, time, timedelta

from generators.config import field_id, load_config, load_phases
from generators.engines import build_engines, engine_failures, make_wear_lookup
from generators.plans import build_plans

H = 36  # seconds per hundredth of an hour
CAUSE_TEXT = {
    "equipment failure": "Equipment failure",
    "weather": "Weather standby",
    "waiting on equipment": "Waiting on equipment",
    "stuck pipe or well control": "Stuck pipe or well control event",
    "service company": "Service company delay",
    "other": "Other delay",
}


def _poisson(rng, lam):
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def _duration_h(rng, mean_h, sigma):
    """NPT duration in hundredths of an hour (lognormal with the given mean, at least 15 minutes)."""
    mu = math.log(mean_h) - sigma ** 2 / 2
    return round(max(0.25, rng.lognormvariate(mu, sigma)) * 100)


def build_execution(cfg=None, phases=None, plan_tables=None, engine_tables=None):
    cfg = cfg or load_config()
    phases = phases or load_phases()
    plan_tables = plan_tables or build_plans(cfg)
    engine_tables = engine_tables or build_engines(cfg)

    ex, hid = cfg["execution"], cfg["hidden"]
    npt_cfg = ex["npt"]
    rng = random.Random(f"{cfg['seed']}:execution")
    window = cfg["history_window"]
    gap = timedelta(days=cfg["scheduling"]["min_gap_days"])
    buffer = timedelta(days=ex["swap"]["buffer_days"])
    overrun = timedelta(days=ex["swap"]["reserve_overrun_days"])
    key_of = {field_id(k): k for k in cfg["fields"]}
    category = {p["code"]: p["category"] for p in phases}
    phase_name = {p["code"]: p["name"] for p in phases}

    runs = engine_tables["xwalk_equipment_source"]
    wear = make_wear_lookup(runs, window["start"], window["end"])
    failures = {}
    for ds, day, eid in engine_failures(runs):
        failures.setdefault(ds, []).append((datetime.combine(day, time(12)), eid))
    for v in failures.values():
        v.sort()

    plans_by_well, wells_by_campaign = {}, {}
    for p in plan_tables["well_phase_plan"]:
        plans_by_well.setdefault(p["well_id"], []).append(p)
    for w in plan_tables["well_master"]:
        wells_by_campaign.setdefault(w["campaign_id"], []).append(w)

    # Busy intervals per rig. Future campaigns are reserved from their planned window;
    # a reservation is replaced by the actual window once that campaign has run.
    busy = {ds: {} for ds in cfg["drillships"]}
    for c in plan_tables["campaign_master"]:
        busy[c["primary_drillship_id"]][c["campaign_id"]] = (
            datetime.combine(c["planned_start_date"], time()) - gap,
            datetime.combine(c["planned_end_date"], time()) + overrun)

    def free(rig, start, end):
        return all(not (bs < end + buffer and be > start - buffer) for bs, be in busy[rig].values())

    base_rate = hid["npt"]["events_per_100h"] / 100
    mean_d, sigma_d = hid["npt"]["mean_duration_h"], npt_cfg["duration_sigma"]

    def run_well(w, rig, start, consumed):
        """Execute one well on `rig` from `start`. Returns (phase rows, NPT rows, end, consumed)."""
        local = set(consumed)
        fkey, seq = key_of[w["field_id"]], w["sequence_in_campaign"]
        learn = max(hid["learning"]["floor"], 1 - hid["learning"]["slope_per_well"] * (seq - 1))
        eff = hid["drillship_efficiency"][rig]
        prop = hid["field_npt_propensity"][fkey] * hid["drillship_npt_propensity"][rig]
        phase_rows, npt_rows, cursor = [], [], start

        for p in plans_by_well[w["well_id"]]:
            code = p["phase_code"]
            sigma = hid["noise_sigma"]["drilling" if category[code] == "DRILLING" else "completion"]
            base_h = max(1, round(p["planned_hours_p50"] * eff * learn * rng.lognormvariate(0, sigma) * 100))
            worn = wear.get((rig, cursor.date()), 0.0)

            events = []                                   # (offset_h, duration_h, cause, equipment_id)
            for cause, share in npt_cfg["cause_weights"].items():
                lam = base_rate * (base_h / 100) * prop * share
                if cause == "equipment failure":
                    lam *= 1 + npt_cfg["engine_wear_k"] * worn ** 2
                for _ in range(_poisson(rng, lam)):
                    events.append((rng.randrange(base_h), _duration_h(rng, mean_d, sigma_d), cause, None))
            npt_h = sum(e[1] for e in events)

            while True:                                   # engine failures that land inside this phase
                end = cursor + timedelta(seconds=(base_h + npt_h) * H)
                new = [f for f in failures.get(rig, []) if (rig, f[1], f[0]) not in local and cursor <= f[0] < end]
                if not new:
                    break
                for ts, eid in new:
                    local.add((rig, eid, ts))
                    offset = min(max(int((ts - cursor).total_seconds() / H), 0), base_h - 1)
                    dur = _duration_h(rng, npt_cfg["engine_failure_repair_mean_h"], sigma_d)
                    events.append((offset, dur, "equipment failure", eid))
                    npt_h += dur

            cum = 0                                       # lay events out one after another
            for offset, dur, cause, eid in sorted(events, key=lambda e: e[0]):
                s = cursor + timedelta(seconds=(offset + cum) * H)
                label = (f"Main engine failure ({eid})" if eid else CAUSE_TEXT[cause]) + f" during {phase_name[code].lower()}"
                npt_rows.append({
                    "well_id": w["well_id"], "phase_code": code, "drillship_id": rig,
                    "start_ts": s, "end_ts": s + timedelta(seconds=dur * H), "hours": dur / 100,
                    "cause_category": cause, "description": label, "equipment_id": eid,
                })
                cum += dur

            end = cursor + timedelta(seconds=(base_h + npt_h) * H)
            phase_rows.append({
                "phase_execution_id": f"PE-{w['well_id']}-{code}", "well_id": w["well_id"], "phase_code": code,
                "drillship_id": rig, "status": "complete", "actual_start_ts": cursor, "actual_end_ts": end,
                "actual_hours": (base_h + npt_h) / 100, "npt_hours": npt_h / 100, "last_updated_ts": end,
            })
            cursor = end
        return phase_rows, npt_rows, cursor, local

    assignments, phases_out, npt_out, new_campaigns, new_wells = [], [], [], [], []
    tiein_rng = random.Random(f"{cfg['seed']}:actual_tiein")
    consumed, last_end, npt_n = set(), {}, 0

    for c in plan_tables["campaign_master"]:
        rig = c["primary_drillship_id"]
        start = datetime.combine(c["planned_start_date"], time())
        if rig in last_end:
            start = max(start, last_end[rig] + gap)
        camp_start = cursor = start

        for w in wells_by_campaign[c["campaign_id"]]:
            used, result = rig, None
            if rng.random() < cfg["rig_swap_rate"]:
                est_end = cursor + timedelta(hours=1.3 * sum(p["planned_hours_p50"] for p in plans_by_well[w["well_id"]]))
                candidates = [d for d in sorted(cfg["drillships"]) if d != rig and free(d, cursor, est_end)]
                if candidates:
                    alt = rng.choice(candidates)
                    attempt = run_well(w, alt, cursor, consumed)
                    if free(alt, cursor, attempt[2]):
                        used, result = alt, attempt
            if result is None:
                result = run_well(w, rig, cursor, consumed)

            rows, npt_rows, end, local = result
            consumed |= local
            phases_out += rows
            for r in sorted(npt_rows, key=lambda r: r["start_ts"]):
                npt_n += 1
                npt_out.append({"npt_id": f"NPT-{npt_n:05d}", **r})
            assignments.append({"well_id": w["well_id"], "drillship_id": used, "from_ts": cursor, "to_ts": end,
                                "reason": "swap" if used != rig else "primary"})
            if used != rig:
                busy[used][f"swap-{w['well_id']}"] = (cursor, end)
                last_end[used] = max(last_end.get(used, end), end)
            role = "injector" if w["well_type"] in ("WI", "GI") else "producer"
            tiein_days = cfg["post_delivery"]["tie_in_lag_days"][role]
            actual_first_rate = cursor.date() + timedelta(days=tiein_rng.randint(*tiein_days))
            new_wells.append(dict(w, status="delivered", actual_first_rate_date=actual_first_rate))
            cursor = end

        busy[rig][c["campaign_id"]] = (camp_start, cursor)
        last_end[rig] = max(last_end.get(rig, cursor), cursor)
        new_campaigns.append(dict(c, actual_start_date=camp_start.date(), actual_end_date=cursor.date(),
                                  status="complete"))

    _assert_no_rig_overlap(assignments)
    return {"well_rig_assignment": assignments, "phase_execution": phases_out, "npt_events": npt_out,
            "campaign_master": new_campaigns, "well_master": new_wells}


def _assert_no_rig_overlap(assignments):
    by_rig = {}
    for a in assignments:
        by_rig.setdefault(a["drillship_id"], []).append(a)
    for rig, rows in by_rig.items():
        rows.sort(key=lambda a: a["from_ts"])
        for a, b in itertools.pairwise(rows):
            if b["from_ts"] < a["to_ts"]:
                raise RuntimeError(f"{rig} is on {a['well_id']} and {b['well_id']} at the same time")
