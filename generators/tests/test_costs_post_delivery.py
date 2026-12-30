from collections import defaultdict

import pytest

from generators.build_universe import build_universe
from generators.tests._raw_data import requires_raw_data


@pytest.fixture(scope="module")
def universe():
    return build_universe()


pytestmark = requires_raw_data


def test_i07_cost_variance_identity_exact_to_cent(universe):
    for row in universe["cost_variance_decomposition"]:
        assert row["actual_minus_afe_usd"] == (
            row["time_effect_usd"] + row["rate_effect_usd"] + row["other_effect_usd"]
        )


def test_i08_close_wce_equals_actual_and_approval_equals_afe(universe):
    actual = {(r["well_id"], r["phase_code"], r["cost_category"]): r["amount_usd"]
              for r in universe["actual_spend"]}
    afe = {(r["well_id"], r["phase_code"], r["cost_category"]): r["afe_amount_usd"]
           for r in universe["afe_phase_cost"]}
    snapshots = universe["wce_snapshots"]
    for row in snapshots:
        key = (row["well_id"], row["phase_code"], row["cost_category"])
        if row["snapshot_seq"] == 1:
            assert row["wce_amount_usd"] == afe[key]
        if row["snapshot_seq"] == 6:
            assert row["wce_amount_usd"] == actual[key]


def test_i14a_zone_equipment_and_injectivity_counts(universe):
    wells = universe["well_master"]
    equipment = defaultdict(int)
    tests = defaultdict(set)
    for row in universe["smart_completion_equipment"]:
        equipment[row["well_id"]] += 1
    for row in universe["injectivity_test_results"]:
        tests[row["well_id"]].add((row["zone_no"], row["step_no"]))
    for well in wells:
        assert equipment[well["well_id"]] == well["zone_count"]
        if well["well_type"] in ("WI", "GI"):
            assert len(tests[well["well_id"]]) == well["zone_count"] * 3
        else:
            assert well["well_id"] not in tests


def test_i12_rate_rows_start_after_first_rate_and_are_labeled(universe):
    first_rate = {w["well_id"]: w["actual_first_rate_date"] for w in universe["well_master"]}
    assert all(row["rate_date"] >= first_rate[row["well_id"]] for row in universe["well_rate_daily"])
    assert {row["data_origin"] for row in universe["well_rate_daily"]} == {"real", "synthetic"}
    assert len(universe["xwalk_well_source"]) == len(first_rate)


def test_i14_planted_rig_learning_field_and_npt_signals(universe):
    wells = {w["well_id"]: w for w in universe["well_master"]}
    plan = {(p["well_id"], p["phase_code"]): p for p in universe["well_phase_plan"]}
    ratios, by_sequence, planned_by_field, npt_by_field = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(float)
    for row in universe["phase_execution"]:
        p = plan[(row["well_id"], row["phase_code"])]
        w = wells[row["well_id"]]
        ratio = row["actual_hours"] / p["planned_hours_p50"]
        ratios[row["drillship_id"]].append(ratio)
        by_sequence[w["sequence_in_campaign"]].append(ratio)
        planned_by_field[w["field_id"]].append(p["planned_hours_p50"])
    for row in universe["npt_events"]:
        npt_by_field[wells[row["well_id"]]["field_id"]] += row["hours"]
    mean = lambda values: sum(values) / len(values)
    assert mean(ratios["DS-03"]) == max(mean(v) for v in ratios.values())
    assert mean(by_sequence[max(by_sequence)]) < mean(by_sequence[min(by_sequence)])
    assert mean(planned_by_field["MD"]) == max(mean(v) for v in planned_by_field.values())
    assert npt_by_field["OW"] == max(npt_by_field.values())


def test_i13_full_generated_universe_is_deterministic(universe):
    assert universe == build_universe()
