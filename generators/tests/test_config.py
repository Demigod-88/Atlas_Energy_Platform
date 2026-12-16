import copy

import pytest

from generators.config import load_config, load_phases, validate_config


def test_config_loads_and_validates():
    assert load_config()["n_wells"] >= 150


def test_field_totals_i01():
    f = load_config()["fields"]
    assert {k: v["wells"] for k, v in f.items()} == {
        "JUBILEE_ALPHA": 56, "MANTA_DEEP": 44, "ORION_WEST": 50}


def test_well_type_totals_i01():
    f = load_config()["fields"]
    totals = {t: sum(v["mix"][t] for v in f.values()) for t in ("OP", "GP", "WI", "GI")}
    assert totals == {"OP": 66, "GP": 30, "WI": 36, "GI": 18}
    assert sum(totals.values()) == 150


def test_campaign_count():
    f = load_config()["fields"]
    assert sum(v["campaigns"] for v in f.values()) == 14


def test_design_mix_sums_to_one():
    for mix in load_config()["completion_design_mix"].values():
        assert abs(sum(mix.values()) - 1.0) < 1e-9


def test_hidden_params_cover_all_drillships():
    cfg = load_config()
    assert len(cfg["drillships"]) == 5
    assert set(cfg["hidden"]["drillship_efficiency"]) == set(cfg["drillships"])


def test_phase_catalogue_totals():
    p = load_phases()
    drilling = sum(x["p50_hours"] for x in p if x["category"] == "DRILLING")
    completion = sum(x["p50_hours"] for x in p if x["category"] == "COMPLETION")
    producer_completion = sum(
        x["p50_hours"] for x in p if x["category"] == "COMPLETION" and "OP" in x["applies_to_types"])
    assert (drilling, completion, producer_completion) == (576, 378, 348)


def test_cmp09_applies_to_injectors_only():
    p = {x["code"]: x for x in load_phases()}
    assert sorted(p["CMP-09"]["applies_to_types"]) == ["GI", "WI"]


def test_bad_mix_is_rejected():
    cfg = copy.deepcopy(load_config())
    cfg["fields"]["MANTA_DEEP"]["mix"]["OP"] += 1
    with pytest.raises(ValueError):
        validate_config(cfg)