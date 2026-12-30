from generators.rates import build_rates
from generators.tests._raw_data import requires_raw_data


@requires_raw_data
def test_volve_rates_stay_near_planned_initial_rate():
    well = {"well_id": "W0001", "well_type": "OP", "planned_initial_rate": 3000.0,
            "planned_first_rate_date": __import__("datetime").date(2015, 1, 1)}
    cfg = {"seed": 1, "history_window": {"end": __import__("datetime").date(2026, 1, 1)}}
    rows = build_rates(cfg, plan_tables={"well_master": [well]})["well_rate_daily"]
    oil = sorted(r["oil_sm3"] for r in rows if r["oil_sm3"])
    assert oil[-1] <= 3 * well["planned_initial_rate"]
