import itertools
from datetime import date, timedelta

import pyarrow.parquet as pq

from generators.reference import (
    build_all_reference,
    build_completion_design_catalog,
    build_drillship_master,
    build_field_master,
    build_phase_catalog,
    build_rig_rate_history,
)
from generators.writer import write_table

FORBIDDEN = ("efficien", "propensity", "learning", "noise", "sigma")


def test_field_master():
    rows = build_field_master()
    assert [r["field_id"] for r in rows] == ["JA", "MD", "OW"]
    assert [r["spread_rate_usd_day"] for r in rows] == [180000, 240000, 210000]
    assert all(r["first_oil_date"] < date(2015, 1, 1) for r in rows)
    assert all(r["realisation_diff_usd_bbl"] > 0 for r in rows)


def test_drillship_master_has_only_public_columns():
    rows = build_drillship_master()
    assert len(rows) == 5
    assert set(rows[0]) == {"drillship_id", "name", "build_year", "water_depth_rating_m", "contractor"}


def test_rate_history_has_no_gaps_or_overlaps():
    by_rig = {}
    for r in build_rig_rate_history():
        by_rig.setdefault(r["drillship_id"], []).append(r)
    assert set(by_rig) == {"DS-01", "DS-02", "DS-03", "DS-04", "DS-05"}
    for rig, periods in by_rig.items():
        periods.sort(key=lambda p: p["valid_from"])
        for a, b in itertools.pairwise(periods):
            assert b["valid_from"] == a["valid_to"] + timedelta(days=1), rig
        assert periods[-1]["valid_to"] == date(2025, 12, 31)


def test_rate_history_values_and_start_years():
    rows = build_rig_rate_history()
    first = {}
    for r in rows:
        first.setdefault(r["drillship_id"], r["valid_from"])
    assert first["DS-01"] == date(2015, 1, 1)
    assert first["DS-05"] == date(2019, 1, 1)           # cannot earn a rate before it is built
    rate = {(r["drillship_id"], r["valid_from"].year): r["dayrate_usd"] for r in rows}
    assert rate[("DS-03", 2015)] == 360000
    assert rate[("DS-03", 2024)] == 468000
    assert len(rows) == 4 * 11 + 7


def test_phase_catalog():
    rows = build_phase_catalog()
    assert len(rows) == 24
    assert set(rows[0]) == {"phase_code", "phase_name", "category", "sequence_no", "applies_to_types"}
    assert {r["phase_code"]: r["applies_to_types"] for r in rows}["CMP-09"] == "WI,GI"


def test_design_catalog():
    rows = {r["design_code"]: r for r in build_completion_design_catalog()}
    assert list(rows) == ["P3Z", "P2Z", "P1Z", "I3Z", "I2Z", "I1Z"]
    for code, r in rows.items():
        assert r["zone_count"] == int(code[1])
        assert r["well_role"] == ("producer" if code[0] == "P" else "injector")
        assert r["tubing_type"] == ("production tubing" if code[0] == "P" else "injection tubing")
        assert r["design_description"]


def test_no_hidden_parameters_in_reference_tables():
    for name, rows in build_all_reference().items():
        for col in rows[0]:
            assert not any(bad in col.lower() for bad in FORBIDDEN), (name, col)


def test_reference_is_deterministic():
    assert build_all_reference() == build_all_reference()


def test_writer_round_trip(tmp_path):
    rows = build_field_master()
    path = write_table("field_master", rows, out_dir=tmp_path)
    table = pq.read_table(path)
    assert table.num_rows == 3
    assert table.column("field_id").to_pylist() == ["JA", "MD", "OW"]