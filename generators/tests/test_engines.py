import itertools
from collections import Counter
from datetime import date, timedelta

import pytest

from generators.config import load_config
from generators.engines import (
    RAW_DIR,
    build_engines,
    load_unit_lengths,
    make_wear_lookup,
)

UNITS = {u: 128 + (u * 37) % 235 for u in range(1, 101)}      # 100 fake units, lengths 128..362
FORBIDDEN = ("efficien", "propensity", "learning", "noise", "sigma")


@pytest.fixture(scope="module")
def built():
    return build_engines(unit_lengths=UNITS)


def _by_engine(runs):
    out = {}
    for r in runs:
        out.setdefault(r["equipment_id"], []).append(r)
    for rs in out.values():
        rs.sort(key=lambda r: r["run_no"])
    return out


def test_twenty_engines_four_per_rig(built):
    eq = built["equipment"]
    ids = [e["equipment_id"] for e in eq]
    assert len(eq) == 20 and len(set(ids)) == 20
    assert Counter(e["drillship_id"] for e in eq) == {f"DS-0{i}": 4 for i in range(1, 6)}
    build_year = {"DS-01": 2012, "DS-02": 2010, "DS-03": 2005, "DS-04": 2011, "DS-05": 2019}
    assert all(e["install_date"] == date(build_year[e["drillship_id"]], 1, 1) for e in eq)


def test_runs_are_contiguous_with_overhaul_gaps(built):
    overhaul = load_config()["engines"]["overhaul_days"]
    for runs in _by_engine(built["xwalk_equipment_source"]).values():
        assert [r["run_no"] for r in runs] == list(range(1, len(runs) + 1))
        for r in runs:
            assert r["cycles_used"] == (r["valid_to"] - r["valid_from"]).days + 1 <= r["unit_cycles"]
        for a, b in itertools.pairwise(runs):
            assert a["ends_in_failure"] and a["cycles_used"] == a["unit_cycles"]
            assert b["valid_from"] == a["valid_to"] + timedelta(days=overhaul + 1)


def test_first_runs_cover_window_start_except_the_new_rig(built):
    start = load_config()["history_window"]["start"]
    for runs in _by_engine(built["xwalk_equipment_source"]).values():
        first = runs[0]
        if first["drillship_id"] == "DS-05":
            assert first["valid_from"] == date(2019, 1, 1)
        else:
            assert first["valid_from"] <= start <= first["valid_to"]


def test_last_run_reaches_window_end_or_ends_in_failure(built):
    cfg = load_config()
    end, overhaul = cfg["history_window"]["end"], cfg["engines"]["overhaul_days"]
    for runs in _by_engine(built["xwalk_equipment_source"]).values():
        last = runs[-1]
        assert last["valid_to"] == end or (
            last["ends_in_failure"] and last["valid_to"] + timedelta(days=overhaul + 1) > end)


def test_units_are_reused_and_recorded(built):
    runs = built["xwalk_equipment_source"]
    assert 150 < len(runs) < 600
    assert all(r["source_unit"] in UNITS for r in runs)
    assert Counter(r["source_unit"] for r in runs).most_common(1)[0][1] > 1


def test_wear_lookup_is_the_mean_over_a_rigs_engines():
    runs = [
        {"equipment_id": "X-ENG1", "drillship_id": "X", "valid_from": date(2020, 1, 1),
         "valid_to": date(2020, 1, 10), "unit_cycles": 10},
        {"equipment_id": "X-ENG2", "drillship_id": "X", "valid_from": date(2020, 1, 6),
         "valid_to": date(2020, 1, 15), "unit_cycles": 10},
    ]
    wear = make_wear_lookup(runs, date(2020, 1, 1), date(2020, 1, 15))
    assert wear[("X", date(2020, 1, 3))] == pytest.approx(0.15)
    assert wear[("X", date(2020, 1, 6))] == pytest.approx(0.35)
    assert wear[("X", date(2020, 1, 10))] == pytest.approx(0.75)


def test_wear_values_stay_between_zero_and_one(built):
    window = load_config()["history_window"]
    wear = make_wear_lookup(built["xwalk_equipment_source"], window["start"], window["end"])
    assert wear and all(0 < v <= 1 for v in wear.values())


def test_engines_are_deterministic(built):
    assert build_engines(unit_lengths=UNITS) == built


def test_no_hidden_parameters_in_engine_tables(built):
    for name, rows in built.items():
        for col in rows[0]:
            assert not any(bad in col.lower() for bad in FORBIDDEN), (name, col)


@pytest.mark.skipif(not list(RAW_DIR.rglob("train_FD001.txt")),
                    reason="C-MAPSS raw file not present (datasets/raw is gitignored)")
def test_real_unit_lengths():
    lengths = load_unit_lengths()
    assert len(lengths) == 100 and max(lengths.values()) == 362 and sum(lengths.values()) == 20631