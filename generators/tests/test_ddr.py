import pytest

from generators.config import load_config, load_phases
from generators.ddr import PHASE_ACTIVITIES, build_daily_reports
from generators.engines import build_engines
from generators.execution import build_execution
from generators.plans import build_plans

UNITS = {u: 128 + (u * 37) % 235 for u in range(1, 101)}
FORBIDDEN = ("efficien", "propensity", "learning", "noise", "sigma")
CAUSES = {"equipment failure", "weather", "waiting on equipment", "stuck pipe or well control",
          "service company", "other"}


@pytest.fixture(scope="module")
def built():
    cfg = load_config()
    execution = build_execution(cfg, plan_tables=build_plans(cfg), engine_tables=build_engines(cfg, unit_lengths=UNITS))
    return execution, build_daily_reports(cfg, execution=execution)["daily_operations_report"]


def test_i05_line_hours_reconcile_exactly_to_phase_hours(built):
    execution, rows = built
    hours, fail = {}, {}
    for r in rows:
        key, h = (r["well_id"], r["phase_code"]), round(r["activity_hours"] * 100)
        hours[key] = hours.get(key, 0) + h
        if r["activity_state"] == "fail":
            fail[key] = fail.get(key, 0) + h
    assert set(hours) == {(p["well_id"], p["phase_code"]) for p in execution["phase_execution"]}
    for p in execution["phase_execution"]:
        key = (p["well_id"], p["phase_code"])
        assert hours[key] == round(p["actual_hours"] * 100)
        assert fail.get(key, 0) == round(p["npt_hours"] * 100)


def test_report_days_are_continuous_and_interior_days_are_24_hours(built):
    _, rows = built
    days = {}
    for r in rows:
        days.setdefault(r["well_id"], {}).setdefault(r["report_date"], 0)
        days[r["well_id"]][r["report_date"]] += round(r["activity_hours"] * 100)
    for per_day in days.values():
        ordered = sorted(per_day)
        assert (ordered[-1] - ordered[0]).days + 1 == len(ordered)
        for d in ordered[1:-1]:
            assert per_day[d] == 2400
        assert all(h <= 2400 for h in per_day.values())


def test_lines_fall_inside_their_phase_window(built):
    execution, rows = built
    window = {(p["well_id"], p["phase_code"]): (p["actual_start_ts"].date(), p["actual_end_ts"].date())
              for p in execution["phase_execution"]}
    for r in rows:
        first, last = window[(r["well_id"], r["phase_code"])]
        assert first <= r["report_date"] <= last


def test_types_codes_and_states_are_consistent(built):
    _, rows = built
    category = {p["code"]: p["category"] for p in load_phases()}
    for r in rows:
        assert r["report_type"] == ("DDR" if category[r["phase_code"]] == "DRILLING" else "DCR")
        assert r["activity_hours"] > 0 and r["summary_text"]
        if r["activity_state"] == "fail":
            assert r["activity_code"] == "NPT" and r["state_detail"] in CAUSES
        else:
            assert r["activity_state"] == "ok" and r["state_detail"] is None
            assert r["activity_code"] in PHASE_ACTIVITIES[r["phase_code"]]


def test_depth_never_decreases_and_reaches_target(built):
    execution, rows = built
    target = {w["well_id"]: w["target_depth_m"] for w in execution["well_master"]}
    last = {}
    for r in rows:
        assert r["depth_md_m"] >= last.get(r["well_id"], 0.0)
        assert r["depth_md_m"] <= target[r["well_id"]]
        last[r["well_id"]] = r["depth_md_m"]
        if r["phase_code"].startswith("CMP"):
            assert r["depth_md_m"] == target[r["well_id"]]
    assert all(last[w] == target[w] for w in target)


def test_report_ids_unique_and_volume_is_sensible(built):
    _, rows = built
    assert len({r["report_id"] for r in rows}) == len(rows)
    assert 25000 < len(rows) < 60000


def test_daily_reports_are_deterministic(built):
    execution, rows = built
    assert build_daily_reports(load_config(), execution=execution)["daily_operations_report"] == rows


def test_no_hidden_parameters_in_daily_reports(built):
    _, rows = built
    assert not any(bad in col.lower() for col in rows[0] for bad in FORBIDDEN)