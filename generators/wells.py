"""Step 5: wells master (D02). Seeded and deterministic."""
import random

from generators.campaigns import build_campaigns
from generators.config import WELL_TYPES, field_id, load_config

PRODUCER_TYPES = ("OP", "GP")
INJECTOR_TYPES = ("WI", "GI")
RATE_UNITS = {"OP": "oil_sm3_d", "GP": "gas_sm3_d", "WI": "water_inj_sm3_d", "GI": "gas_inj_sm3_d"}


def largest_remainder(shares, total):
    """Split `total` into integer counts that follow `shares` as closely as possible."""
    raw = {k: v * total for k, v in shares.items()}
    counts = {k: int(x) for k, x in raw.items()}
    short = total - sum(counts.values())
    for k in sorted(raw, key=lambda k: raw[k] - counts[k], reverse=True)[:short]:
        counts[k] += 1
    return counts


def build_wells(cfg=None, campaigns=None):
    cfg = cfg or load_config()
    campaigns = campaigns or build_campaigns(cfg)
    rng = random.Random(f"{cfg['seed']}:wells")
    attrs = cfg["well_attributes"]
    key_of = {field_id(k): k for k in cfg["fields"]}

    # 1. Deal each field's shuffled well types into its campaigns, in campaign order.
    slots = []
    for key, f in cfg["fields"].items():
        types = [t for t in WELL_TYPES for _ in range(f["mix"][t])]
        rng.shuffle(types)
        i = 0
        for c in (c for c in campaigns if c["field_id"] == field_id(key)):
            for seq in range(1, c["planned_well_count"] + 1):
                slots.append((c, seq, types[i]))
                i += 1
        assert i == len(types), f"{key}: campaign well counts do not match the mix"
    slots.sort(key=lambda s: (s[0]["campaign_id"], s[1]))

    # 2. Completion designs: exact counts across the universe, shuffled onto wells.
    designs = {}
    for role, types_ in (("producers", PRODUCER_TYPES), ("injectors", INJECTOR_TYPES)):
        n = sum(1 for _, _, t in slots if t in types_)
        counts = largest_remainder(cfg["completion_design_mix"][role], n)
        pool = [d for d, k in counts.items() for _ in range(k)]
        rng.shuffle(pool)
        designs[role] = iter(pool)

    # 3. Build the rows in well_id order so random draws are stable.
    wells, per_field = [], {}
    for n, (c, seq, wtype) in enumerate(slots, start=1):
        fid = c["field_id"]
        key = key_of[fid]
        per_field[fid] = per_field.get(fid, 0) + 1
        design = next(designs["producers" if wtype in PRODUCER_TYPES else "injectors"])

        mean, sd = attrs["target_depth_m"][key]
        depth = min(max(rng.gauss(mean, sd), mean - 2 * sd), mean + 2 * sd)

        spec = attrs["planned_initial_rate"][wtype]
        sigma = spec["sigma"]
        rate = spec["mean"] * attrs["field_rate_mult"][key] * rng.lognormvariate(-0.5 * sigma ** 2, sigma)

        wells.append({
            "well_id": f"W{n:04d}",
            "field_id": fid,
            "campaign_id": c["campaign_id"],
            "sequence_in_campaign": seq,
            "well_name": f"{fid}-{per_field[fid]:03d}",
            "well_type": wtype,
            "completion_design": design,
            "zone_count": int(design[1]),
            "target_depth_m": int(round(depth, -1)),
            "planned_first_rate_date": None,      # filled in Step 7 from the planned well close
            "planned_initial_rate": int(round(rate, -1)),
            "rate_unit": RATE_UNITS[wtype],
            "status": "planned",
        })
    return wells