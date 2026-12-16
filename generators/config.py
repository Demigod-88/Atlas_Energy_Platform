"""Load and validate the Atlas generator config and phase catalogue."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.yaml"
PHASES_PATH = ROOT / "reference" / "phases.yaml"
WELL_TYPES = ("OP", "GP", "WI", "GI")


def load_config(path=CONFIG_PATH):
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    validate_config(cfg)
    return cfg


def load_phases(path=PHASES_PATH):
    with open(path, encoding="utf-8") as f:
        phases = yaml.safe_load(f)["phases"]
    validate_phases(phases)
    return phases


def validate_config(cfg):
    errors = []
    fields = cfg["fields"]

    total = 0
    for name, f in fields.items():
        if set(f["mix"]) != set(WELL_TYPES):
            errors.append(f"{name}: mix must define exactly {WELL_TYPES}")
        elif sum(f["mix"].values()) != f["wells"]:
            errors.append(f"{name}: mix sums to {sum(f['mix'].values())} but wells = {f['wells']}")
        if f["campaigns"] < 1:
            errors.append(f"{name}: needs at least one campaign")
        total += f["wells"]
    if total != cfg["n_wells"]:
        errors.append(f"field wells sum to {total} but n_wells = {cfg['n_wells']}")
    if cfg["n_wells"] < 150:
        errors.append("n_wells must be at least 150")

    for key in ("field_hours", "field_cost"):
        if set(cfg["multipliers"][key]) != set(fields):
            errors.append(f"multipliers.{key} must cover exactly the fields")
    for key in ("type_hours", "type_cost"):
        if set(cfg["multipliers"][key]) != set(WELL_TYPES):
            errors.append(f"multipliers.{key} must cover exactly {WELL_TYPES}")
    if set(cfg["spread_rate_kusd_day"]) != set(fields):
        errors.append("spread_rate_kusd_day must cover exactly the fields")

    for role, mix in cfg["completion_design_mix"].items():
        if abs(sum(mix.values()) - 1.0) > 1e-9:
            errors.append(f"completion_design_mix.{role} must sum to 1.0")

    ships = set(cfg["drillships"])
    hidden = cfg["hidden"]
    for key in ("drillship_efficiency", "drillship_npt_propensity"):
        if set(hidden[key]) != ships:
            errors.append(f"hidden.{key} must cover exactly the drillships")
    if set(hidden["field_npt_propensity"]) != set(fields):
        errors.append("hidden.field_npt_propensity must cover exactly the fields")

    window = cfg["history_window"]
    for year in range(window["start"].year, window["end"].year + 1):
        if year not in cfg["dayrate_year_multiplier"]:
            errors.append(f"dayrate_year_multiplier missing {year}")

    plan = cfg["campaign_plan"]
    for name, f in fields.items():
        n = sum(1 for c in plan if c["field"] == name)
        if n != f["campaigns"]:
            errors.append(f"{name}: campaign_plan has {n} campaigns but fields says {f['campaigns']}")
    for c in plan:
        if c["rig"] not in ships:
            errors.append(f"campaign_plan: unknown rig {c['rig']}")
        if c["field"] not in fields:
            errors.append(f"campaign_plan: unknown field {c['field']}")
    for rig in ships:
        starts = [c["earliest_start"] for c in plan if c["rig"] == rig]
        if starts != sorted(starts):
            errors.append(f"campaign_plan: {rig} campaigns must be listed in start order")

    if errors:
        raise ValueError("Invalid config:\n- " + "\n- ".join(errors))


def validate_phases(phases):
    errors = []
    if len(phases) != 24:
        errors.append(f"expected 24 phases, found {len(phases)}")
    codes = [p["code"] for p in phases]
    if len(set(codes)) != len(codes):
        errors.append("duplicate phase codes")
    if [p["sequence_no"] for p in phases] != list(range(1, len(phases) + 1)):
        errors.append("sequence_no must run 1..N in file order")
    for p in phases:
        prefix = "DRL" if p["category"] == "DRILLING" else "CMP"
        if not p["code"].startswith(prefix):
            errors.append(f"{p['code']}: code does not match category {p['category']}")
        if p["p50_hours"] <= 0:
            errors.append(f"{p['code']}: p50_hours must be positive")
        want = ["GI", "WI"] if p["code"] == "CMP-09" else sorted(WELL_TYPES)
        if sorted(p["applies_to_types"]) != want:
            errors.append(f"{p['code']}: applies_to_types should be {want}")
    if errors:
        raise ValueError("Invalid phase catalogue:\n- " + "\n- ".join(errors))


def field_id(field_key):
    """JUBILEE_ALPHA -> JA. Stable short id used as field_id everywhere."""
    return "".join(w[0] for w in field_key.split("_"))


def field_name(field_key):
    return field_key.replace("_", " ").title()