import itertools
from datetime import timedelta

import pytest

from generators.config import load_config, load_phases
from generators.engines import build_engines
from generators.execution import build_execution
from generators.plans import build_plans

UNITS = {u: 128 + (u * 37) % 235 for u in range(1, 101)}      # fake unit lengths, as in the engine tests
FORBIDDEN = ("efficien", "propensity", "learning", "noise", "sigma")
CAUSES = {"equipment failure", "weather", "waiting on equipment", "stuck pipe or well control",
          "service company", "other"}


@pytest.fixture(scope="module")
def ex():
    cfg = load_config()
    return build_execution(cfg, plan_tables=build_plans(cfg), engine_tables=build_engines(cfg, unit_lengths=UNITS))


def _by_well(rows):
    out = {}
    for r in rows:
        out.setdefault(r["well_id"], []).append(r)
    return out


def test_every_well_phase_executed_once(ex):
    cfg = load_config()
    planned = {(p["well_id"], p["phase_code"]) for p in build_plans(cfg)["well_phase_plan"]}
    rows = ex["phase_execution"]
    assert len(rows) == 3504
    assert {(r["well_id"], r["phase_code"]) for r in rows} == planned
    assert len({r["phase_execution_id"] for r in rows}) == 3504
    assert all(r["status"] == "complete" for r in rows)


def test_i03_actual_phases_sequential_and_wells_back_to_back(ex):
    order = {p["code"]: p["sequence_no"] for p in load_phases()}
    by_well = _by_well(ex["phase_execution"])
    for rows in by_well.values():
        assert [order[r["phase_code"]] for r in rows] == sorted(order[r["phase_code"]] for r in rows)
        for a, b in itertools.pairwise(rows):
            assert b["actual_start_ts"] == a["actual_end_ts"]
    ids = {}
    for w in ex["well_master"]:
        ids.setdefault(w["campaign_id"], []).append(w["well_id"])
    for well_ids in ids.values():
        for a, b in itertools.pairwise(well_ids):
            assert by_well[b][0]["actual_start_ts"] == by_well[a][-1]["actual_end_ts"]


def test_i10_and_npt_events_sit_inside_their_phase(ex):
    npt = {}
    for e in ex["npt_events"]:
        npt.setdefault((e["well_id"], e["phase_code"]), []).append(e)
    for p in ex["phase_execution"]:
        events = sorted(npt.get((p["well_id"], p["phase_code"]), []), key=lambda e: e["start_ts"])
        assert p["npt_hours"] <= p["actual_hours"]
        assert round(sum(e["hours"] for e in events) * 100) == round(p["npt_hours"] * 100)
        for e in events:
            assert e["hours"] > 0
            assert p["actual_start_ts"] <= e["start_ts"] < e["end_ts"] <= p["actual_end_ts"]
        for a, b in itertools.pairwise(events):
            assert a["end_ts"] <= b["start_ts"]


def test_i02_actual_no_rig_on_two_wells_at_once(ex):
    assign = ex["well_rig_assignment"]
    assert len(assign) == 150 and len({a["well_id"] for a in assign}) == 150
    by_rig, phases = {}, _by_well(ex["phase_execution"])
    for a in assign:
        by_rig.setdefault(a["drillship_id"], []).append(a)
        rows = phases[a["well_id"]]
        assert a["from_ts"] == rows[0]["actual_start_ts"] and a["to_ts"] == rows[-1]["actual_end_ts"]
        assert all(r["drillship_id"] == a["drillship_id"] for r in rows)
    for rows in by_rig.values():
        rows.sort(key=lambda a: a["from_ts"])
        for a, b in itertools.pairwise(rows):
            assert b["from_ts"] >= a["to_ts"]
    reasons = {a["reason"] for a in assign}
    assert reasons <= {"primary", "swap"}
    assert 1 <= sum(a["reason"] == "swap" for a in assign) <= 20


def test_campaign_actual_dates(ex):
    gap = timedelta(days=load_config()["scheduling"]["min_gap_days"])
    by_well = _by_well(ex["phase_execution"])
    wells = {}
    for w in ex["well_master"]:
        wells.setdefault(w["campaign_id"], []).append(w["well_id"])
    by_rig = {}
    for c in ex["campaign_master"]:
        ids = wells[c["campaign_id"]]
        assert c["status"] == "complete"
        assert c["actual_start_date"] >= c["planned_start_date"]
        assert c["actual_start_date"] == by_well[ids[0]][0]["actual_start_ts"].date()
        assert c["actual_end_date"] == by_well[ids[-1]][-1]["actual_end_ts"].date()
        by_rig.setdefault(c["primary_drillship_id"], []).append(c)
    for rows in by_rig.values():
        rows.sort(key=lambda c: c["actual_start_date"])
        for a, b in itertools.pairwise(rows):
            assert b["actual_start_date"] - a["actual_end_date"] >= gap


def test_engine_failure_events_are_linked_to_their_rig(ex):
    forced = [e for e in ex["npt_events"] if e["equipment_id"]]
    assert 40 < len(forced) < 250
    for e in forced:
        assert e["cause_category"] == "equipment failure"
        assert e["drillship_id"] == e["equipment_id"].rsplit("-ENG", 1)[0]
        assert e["description"].startswith("Main engine failure")


def test_npt_share_is_sane(ex):
    share = sum(p["npt_hours"] for p in ex["phase_execution"]) / sum(p["actual_hours"] for p in ex["phase_execution"])
    assert 0.03 < share < 0.25


def test_npt_causes_and_ids(ex):
    events = ex["npt_events"]
    assert {e["cause_category"] for e in events} == CAUSES
    assert [e["npt_id"] for e in events] == [f"NPT-{i:05d}" for i in range(1, len(events) + 1)]


def test_hours_are_whole_hundredths(ex):
    for p in ex["phase_execution"]:
        for key in ("actual_hours", "npt_hours"):
            assert abs(p[key] * 100 - round(p[key] * 100)) < 1e-6


def test_wells_are_delivered_with_an_assignment(ex):
    assert all(w["status"] == "delivered" for w in ex["well_master"])
    assert {w["well_id"] for w in ex["well_master"]} == {a["well_id"] for a in ex["well_rig_assignment"]}
    assert all(w["planned_first_rate_date"] is not None for w in ex["well_master"])


def test_execution_is_deterministic(ex):
    cfg = load_config()
    again = build_execution(cfg, plan_tables=build_plans(cfg), engine_tables=build_engines(cfg, unit_lengths=UNITS))
    assert again == ex


def test_no_hidden_parameters_in_execution_tables(ex):
    for name, rows in ex.items():
        for col in rows[0]:
            assert not any(bad in col.lower() for bad in FORBIDDEN), (name, col)