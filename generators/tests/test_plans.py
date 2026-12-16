import itertools
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal

import pyarrow.parquet as pq
import pytest

from generators.campaigns import build_campaigns
from generators.config import load_config, load_phases
from generators.plans import CATEGORIES, build_plans, planned_hours_h
from generators.reference import build_rig_rate_history
from generators.writer import write_table

FORBIDDEN = ("efficien", "propensity", "learning", "noise", "sigma")


@pytest.fixture(scope="module")
def uni():
    return build_plans()


def _by_well(plans):
    out = {}
    for p in plans:
        out.setdefault(p["well_id"], []).append(p)
    return out


def test_phase_counts_and_cmp09_only_on_injectors(uni):
    plans = uni["well_phase_plan"]
    wells = {w["well_id"]: w for w in uni["well_master"]}
    assert len(plans) == 3504
    for wid, n in Counter(p["well_id"] for p in plans).items():
        assert n == (24 if wells[wid]["well_type"] in ("WI", "GI") else 23)
    cmp09 = [p for p in plans if p["phase_code"] == "CMP-09"]
    assert len(cmp09) == 54
    assert all(wells[p["well_id"]]["well_type"] in ("WI", "GI") for p in cmp09)


def test_i03_phases_sequential_and_wells_back_to_back(uni):
    order = {p["code"]: p["sequence_no"] for p in load_phases()}
    by_well = _by_well(uni["well_phase_plan"])
    for ps in by_well.values():
        seq = [order[p["phase_code"]] for p in ps]
        assert seq == sorted(seq)
        for a, b in itertools.pairwise(ps):
            assert b["planned_start_ts"] == a["planned_end_ts"]
    ids = {}
    for w in uni["well_master"]:
        ids.setdefault(w["campaign_id"], []).append(w["well_id"])
    for well_ids in ids.values():
        for a, b in itertools.pairwise(well_ids):
            assert by_well[b][0]["planned_start_ts"] == by_well[a][-1]["planned_end_ts"]


def test_percentile_ordering_and_ratios(uni):
    category = {p["code"]: p["category"] for p in load_phases()}
    for p in uni["well_phase_plan"]:
        p50 = p["planned_hours_p50"]
        ratio = 1.40 if category[p["phase_code"]] == "DRILLING" else 1.45
        assert p["planned_hours_p10"] < p50 < p["planned_hours_p90"]
        assert abs(p["planned_hours_p10"] - 0.80 * p50) <= 0.01
        assert abs(p["planned_hours_p90"] - ratio * p50) <= 0.01


def test_zone_and_multiplier_effects():
    cfg = load_config()
    ph = {p["code"]: p for p in load_phases()}

    def hours(code, field, wtype, z):
        return planned_hours_h(cfg, ph[code], field, wtype, z) / 100

    assert hours("CMP-07", "JUBILEE_ALPHA", "OP", 1) == 96.0
    assert hours("CMP-07", "JUBILEE_ALPHA", "OP", 3) == 163.2
    assert hours("CMP-09", "JUBILEE_ALPHA", "WI", 2) == 54.0
    assert hours("DRL-09", "MANTA_DEEP", "OP", 1) == 187.5
    assert hours("CMP-05", "ORION_WEST", "GP", 2) == pytest.approx(69.696, abs=0.006)


def test_six_categories_per_well_phase(uni):
    lines = uni["afe_phase_cost"]
    assert len(lines) == 3504 * 6
    counts = Counter(line["cost_category"] for line in lines)
    assert all(counts[c] == 3504 for c in CATEGORIES)


def test_i06_totals_and_time_driven_lines_exact(uni):
    plan = {(p["well_id"], p["phase_code"]): p for p in uni["well_phase_plan"]}
    totals = {}
    for line in uni["afe_phase_cost"]:
        totals[line["well_id"]] = totals.get(line["well_id"], Decimal(0)) + line["afe_amount_usd"]
        if line["cost_category"] in ("RIG", "SPREAD"):
            hours = plan[(line["well_id"], line["phase_code"])]["planned_hours_p50"]
            assert line["planned_hours"] == hours
            assert line["afe_amount_usd"] == Decimal(round(hours * 100) * line["planned_rate_usd_hr"]).scaleb(-2)
        else:
            assert line["planned_hours"] is None and line["planned_rate_usd_hr"] is None
    heads = {h["well_id"]: h for h in uni["afe_header_revisions"]}
    assert len(heads) == 150
    for wid, h in heads.items():
        assert h["revision_type"] == "original"
        assert h["approved_amount_usd"] == totals[wid]
        assert Decimal(40000000) < totals[wid] < Decimal(200000000)


def test_contingency_is_ten_percent_of_the_rest(uni):
    others, cont = {}, {}
    for line in uni["afe_phase_cost"]:
        key = (line["well_id"], line["phase_code"])
        if line["cost_category"] == "CONTINGENCY":
            cont[key] = line["afe_amount_usd"]
        else:
            others[key] = others.get(key, Decimal(0)) + line["afe_amount_usd"]
    for key, c in cont.items():
        assert abs(c - others[key] * Decimal("0.10")) <= Decimal("0.005")


def test_planned_rate_follows_the_approval_date(uni):
    cfg = load_config()
    rate = {(r["drillship_id"], r["valid_from"].year): r["dayrate_usd"] for r in build_rig_rate_history(cfg)}
    camps = {c["campaign_id"]: c for c in build_campaigns(cfg)}
    wells = {w["well_id"]: w for w in uni["well_master"]}
    for line in uni["afe_phase_cost"]:
        if line["cost_category"] == "RIG":
            c = camps[wells[line["well_id"]]["campaign_id"]]
            year = max((c["planned_start_date"] - timedelta(days=cfg["afe"]["approval_lead_days"])).year, 2015)
            assert line["planned_rate_usd_hr"] == round(rate[(c["primary_drillship_id"], year)] / 24)


def test_campaign_dates_reconciled_and_still_i02(uni):
    cfg = load_config()
    wells = {w["well_id"]: w for w in uni["well_master"]}
    ends = {}
    for p in uni["well_phase_plan"]:
        cid = wells[p["well_id"]]["campaign_id"]
        ends[cid] = max(ends.get(cid, p["planned_end_ts"]), p["planned_end_ts"])
    gap = timedelta(days=cfg["scheduling"]["min_gap_days"])
    by_rig = {}
    for c in uni["campaign_master"]:
        assert c["planned_end_date"] == ends[c["campaign_id"]].date()
        assert c["planned_end_date"] <= date(2025, 6, 30)
        by_rig.setdefault(c["primary_drillship_id"], []).append(c)
    for items in by_rig.values():
        items.sort(key=lambda c: c["planned_start_date"])
        for a, b in itertools.pairwise(items):
            assert b["planned_start_date"] >= a["planned_end_date"] + gap


def test_planned_first_rate_dates(uni):
    lag = load_config()["afe"]["planned_tie_in_lag_days"]
    last_end = {wid: ps[-1]["planned_end_ts"] for wid, ps in _by_well(uni["well_phase_plan"]).items()}
    for w in uni["well_master"]:
        days = lag["injector" if w["well_type"] in ("WI", "GI") else "producer"]
        assert w["planned_first_rate_date"] == (last_end[w["well_id"]] + timedelta(days=days)).date()


def test_plans_are_deterministic(uni):
    assert build_plans() == uni


def test_no_hidden_parameters_in_plan_tables(uni):
    for name, rows in uni.items():
        for col in rows[0]:
            assert not any(bad in col.lower() for bad in FORBIDDEN), (name, col)


def test_tables_write_to_parquet_with_null_columns(uni, tmp_path):
    table = pq.read_table(write_table("campaign_master", uni["campaign_master"], out_dir=tmp_path))
    assert table.num_rows == 14
    assert table.column("actual_start_date").null_count == 14
    afe = pq.read_table(write_table("afe_phase_cost", uni["afe_phase_cost"], out_dir=tmp_path))
    assert afe.num_rows == 3504 * 6