"""Step 10: daily operations reports (D09). Splits every executed phase into dated activity lines.

Everything is held in units of 0.01 h (36 s) so line hours reconcile exactly to phase hours (I-05).
"""
import random
from datetime import datetime, timedelta

from generators.config import load_config, load_phases
from generators.execution import build_execution

EPOCH = datetime(2000, 1, 1)
UNIT = 36                    # seconds per 0.01 h
DAY = 2400                   # units per day

ACTIVITIES = {
    "MOV": "Vessel positioning and preparation for {p}.",
    "DRL": "Drilled ahead during {p}; parameters within limits.",
    "TRP": "Tripped string during {p}.",
    "CIR": "Circulated and conditioned hole during {p}.",
    "TUB": "Ran and landed tubulars during {p}.",
    "CMT": "Pumped and displaced cement during {p}.",
    "BOP": "BOP and wellhead operations during {p}.",
    "TST": "Pressure and function tests during {p}.",
    "PRF": "Perforating and wireline operations during {p}.",
    "CMP": "Smart completion and tubing operations during {p}.",
    "INJ": "Injection test operations during {p}.",
    "SRV": "Routine rig service during {p}.",
}
PHASE_ACTIVITIES = {
    "DRL-01": ["MOV", "SRV"], "DRL-02": ["TUB", "MOV"], "DRL-03": ["DRL", "TRP"],
    "DRL-04": ["DRL", "TRP", "CIR"], "DRL-05": ["TUB", "CMT", "TST"], "DRL-06": ["BOP", "TST"],
    "DRL-07": ["DRL", "TRP", "CIR"], "DRL-08": ["TUB", "CMT", "TST"], "DRL-09": ["DRL", "TRP", "CIR"],
    "DRL-10": ["TUB", "CMT", "TST"], "DRL-11": ["TRP", "TST"], "DRL-12": ["BOP", "MOV"],
    "CMP-01": ["BOP", "TST"], "CMP-02": ["MOV", "BOP"], "CMP-03": ["TRP", "BOP"], "CMP-04": ["TRP", "CIR"],
    "CMP-05": ["PRF", "TRP"], "CMP-06": ["TRP", "PRF"], "CMP-07": ["CMP", "TRP", "TST"],
    "CMP-08": ["CMP", "TST"], "CMP-09": ["INJ", "TST"], "CMP-10": ["TST", "CIR"],
    "CMP-11": ["BOP", "MOV"], "CMP-12": ["MOV", "SRV"],
}
# Share of target depth reached at the end of each phase; phases not listed keep the previous value.
DEPTH_END = {"DRL-01": 0.0, "DRL-02": 0.02, "DRL-03": 0.04, "DRL-04": 0.12, "DRL-05": 0.12,
             "DRL-06": 0.12, "DRL-07": 0.35, "DRL-08": 0.35, "DRL-09": 1.0}


def _u(ts):
    return int((ts - EPOCH).total_seconds()) // UNIT


def _ts(u):
    return EPOCH + timedelta(seconds=u * UNIT)


def _chunks(rng, a, b):
    """Split [a, b) into stretches of 3 to 8 hours (the last one may be shorter)."""
    while b - a > 800:
        n = rng.randrange(300, 801)
        yield a, a + n
        a += n
    yield a, b


def build_daily_reports(cfg=None, phases=None, execution=None):
    cfg = cfg or load_config()
    phases = phases or load_phases()
    execution = execution or build_execution(cfg)
    rng = random.Random(f"{cfg['seed']}:ddr")
    info = {p["code"]: p for p in phases}
    target = {w["well_id"]: w["target_depth_m"] for w in execution["well_master"]}

    npt = {}
    for e in execution["npt_events"]:
        npt.setdefault((e["well_id"], e["phase_code"]), []).append(e)

    rows, per_day, prev_frac = [], {}, {}
    for p in execution["phase_execution"]:
        well, code = p["well_id"], p["phase_code"]
        start, end = _u(p["actual_start_ts"]), _u(p["actual_end_ts"])
        f0 = prev_frac.get(well, 0.0)
        f1 = DEPTH_END.get(code, f0)
        name = info[code]["name"].lower()
        report_type = "DDR" if info[code]["category"] == "DRILLING" else "DCR"
        codes = PHASE_ACTIVITIES[code]
        weights = [0.55] + [0.45 / (len(codes) - 1)] * (len(codes) - 1) if len(codes) > 1 else [1.0]

        # Cut the phase at its NPT events, then at midnight, then chop productive stretches.
        segments, cursor = [], start
        for e in sorted(npt.get((well, code), []), key=lambda e: e["start_ts"]):
            s, t = _u(e["start_ts"]), _u(e["end_ts"])
            if s > cursor:
                segments.append((cursor, s, None))
            segments.append((s, t, e))
            cursor = t
        if cursor < end:
            segments.append((cursor, end, None))

        lines = []
        for a, b, event in segments:
            while a < b:
                c = min(b, (a // DAY + 1) * DAY)
                if event is None:
                    lines += [(x, y, None) for x, y in _chunks(rng, a, c)]
                else:
                    lines.append((a, c, event))
                a = c

        for x, y, event in lines:
            day = _ts(x).date()
            per_day[(well, day)] = n = per_day.get((well, day), 0) + 1
            frac = f0 + (f1 - f0) * ((y - start) / (end - start))
            act = None if event else rng.choices(codes, weights=weights)[0]
            rows.append({
                "report_id": f"{well}-{day:%Y%m%d}-{n:03d}",
                "well_id": well, "report_date": day, "phase_code": code, "report_type": report_type,
                "depth_md_m": round(target[well] * frac, 1),
                "activity_code": "NPT" if event else act,
                "activity_hours": (y - x) / 100,
                "activity_state": "fail" if event else "ok",
                "state_detail": event["cause_category"] if event else None,
                "summary_text": event["description"] if event else ACTIVITIES[act].format(p=name),
            })
        prev_frac[well] = f1
    return {"daily_operations_report": rows}