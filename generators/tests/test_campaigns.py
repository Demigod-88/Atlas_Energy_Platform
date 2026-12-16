import copy
import itertools
from datetime import date, timedelta

import pytest

from generators.campaigns import build_campaigns
from generators.config import load_config, validate_config


def test_fourteen_campaigns_with_ordered_ids():
    c = build_campaigns()
    assert len(c) == 14
    assert [x["campaign_id"] for x in c] == [f"C{i:02d}" for i in range(1, 15)]
    starts = [x["planned_start_date"] for x in c]
    assert starts == sorted(starts)


def test_well_counts_per_field():
    totals = {}
    for x in build_campaigns():
        totals[x["field_id"]] = totals.get(x["field_id"], 0) + x["planned_well_count"]
        assert 10 <= x["planned_well_count"] <= 12
    assert totals == {"JA": 56, "MD": 44, "OW": 50}


def test_i02_planned_no_rig_overlap():
    gap = timedelta(days=load_config()["scheduling"]["min_gap_days"])
    by_rig = {}
    for x in build_campaigns():
        by_rig.setdefault(x["primary_drillship_id"], []).append(x)
    for rig, items in by_rig.items():
        items.sort(key=lambda x: x["planned_start_date"])
        for a, b in itertools.pairwise(items):
            assert b["planned_start_date"] >= a["planned_end_date"] + gap, rig


def test_rigs_are_comparable_across_fields():
    fields_by_rig = {}
    for x in build_campaigns():
        fields_by_rig.setdefault(x["primary_drillship_id"], set()).add(x["field_id"])
    assert all(len(v) >= 2 for v in fields_by_rig.values())
    assert fields_by_rig["DS-03"] == {"JA", "MD", "OW"}


def test_campaigns_fit_the_history_window():
    for x in build_campaigns():
        assert x["planned_start_date"] >= date(2015, 1, 1)
        assert x["planned_end_date"] <= date(2025, 6, 30)   # leaves room for overruns and tie-in


def test_schedule_is_deterministic():
    assert build_campaigns() == build_campaigns()


def test_plan_with_wrong_campaign_count_is_rejected():
    cfg = copy.deepcopy(load_config())
    cfg["campaign_plan"].pop()
    with pytest.raises(ValueError):
        validate_config(cfg)