from collections import Counter

from generators.campaigns import build_campaigns
from generators.config import WELL_TYPES, field_id, load_config
from generators.wells import RATE_UNITS, build_wells


def test_150_wells_with_sequential_ids():
    wells = build_wells()
    assert [w["well_id"] for w in wells] == [f"W{i:04d}" for i in range(1, 151)]


def test_i01_field_type_mix_matches_config():
    expected = {(field_id(k), t): n for k, f in load_config()["fields"].items() for t, n in f["mix"].items()}
    actual = Counter((w["field_id"], w["well_type"]) for w in build_wells())
    assert dict(actual) == expected


def test_every_well_sits_in_one_campaign_of_its_own_field():
    camps = {c["campaign_id"]: c for c in build_campaigns()}
    by_campaign = {}
    for w in build_wells():
        by_campaign.setdefault(w["campaign_id"], []).append(w)
    assert set(by_campaign) == set(camps)
    for cid, ws in by_campaign.items():
        assert len(ws) == camps[cid]["planned_well_count"]
        assert [w["sequence_in_campaign"] for w in ws] == list(range(1, len(ws) + 1))
        assert all(w["field_id"] == camps[cid]["field_id"] for w in ws)


def test_design_matches_role_and_zone_count():
    for w in build_wells():
        role_letter = "P" if w["well_type"] in ("OP", "GP") else "I"
        assert w["completion_design"][0] == role_letter
        assert w["zone_count"] == int(w["completion_design"][1])


def test_design_counts_are_exact():
    counts = Counter(w["completion_design"] for w in build_wells())
    assert dict(counts) == {"P3Z": 29, "P2Z": 38, "P1Z": 29, "I3Z": 16, "I2Z": 16, "I1Z": 22}


def test_rate_units_and_positive_rates():
    for w in build_wells():
        assert w["rate_unit"] == RATE_UNITS[w["well_type"]]
        assert w["planned_initial_rate"] > 0
        assert w["target_depth_m"] > 0


def test_well_names_unique():
    names = [w["well_name"] for w in build_wells()]
    assert len(set(names)) == len(names)


def test_wells_deterministic():
    assert build_wells() == build_wells()


def test_well_attributes_cover_fields_and_types():
    cfg = load_config()
    a = cfg["well_attributes"]
    assert set(a["target_depth_m"]) == set(cfg["fields"])
    assert set(a["field_rate_mult"]) == set(cfg["fields"])
    assert set(a["planned_initial_rate"]) == set(WELL_TYPES)