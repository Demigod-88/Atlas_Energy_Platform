# Atlas Energy Platform — Synthetic Data Specification (v3)

> All numbers are **indicative, fictional starting parameters**, to be tuned during M1. What matters is the structure: causal rules that give the analysis real answers, and invariants that tests enforce. No real company, rig, rate or well data is used.

## 1. Universe parameters

| Parameter | Default |
| --- | --- |
| `SEED` | fixed integer; same seed → identical output |
| `N_WELLS` | 150 (generator scales upward; never below 150) |
| Fields | Jubilee Alpha 56, Manta Deep 44, Orion West 50 |
| Well mix (OP / GP / WI / GI) | JA 30/2/22/2, MD 22/8/8/6, OW 14/20/6/10 (total 66/30/36/18) |
| Campaigns | 14: JA 5, MD 4, OW 5, about 10–12 wells each |
| Drillships | 5 (Section 3) |
| Atlas history window | 2015-01-01 to 2025-12-31 (confirm Brent coverage in the inventory) |
| Rig swap rate | about 5% of wells executed by a rig other than the campaign's primary |

## 2. Build order

1. Fields, drillships, phase catalogue (reference seeds)
2. Wells (type, field, planned initial rate) and campaigns (primary rig, sequence)
3. Campaign schedule on the calendar, respecting rig availability
4. Well phase plans (P10/P50/P90) and AFE (header, lines)
5. Execution: actual phase times, daily reports, NPT events
6. Costs: actual spend postings and WCE snapshots, AFE supplements
7. Post-delivery: first-rate dates, production and injection rates, injectivity tests
8. Cross-links: rig engine health → equipment NPT and work orders; HSE incidents; opex

## 3. Drillships (fictional)

| ID | Name | Dayrate (base $k/day) | Efficiency factor | NPT propensity | Note |
| --- | --- | --- | --- | --- | --- |
| DS-01 | Cobalt Voyager | 480 | 0.93 | 0.9 | Premium, fast |
| DS-02 | Tidewalker | 420 | 1.00 | 1.0 | Baseline |
| DS-03 | Aurora Pioneer | 360 | 1.10 | 1.4 | Older, cheaper, slower, more failures |
| DS-04 | Seastrider | 440 | 0.97 | 1.0 | Solid |
| DS-05 | Northern Quest | 510 | 0.95 | 0.8 | Newest, premium |

Efficiency factor multiplies actual hours (below 1 = faster). Dayrates move with the market: a year multiplier applies (about 1.0 in 2015, 0.75–0.85 for 2016–2020, 0.9 in 2021, 1.15–1.3 for 2022–2025). Spread cost (support vessels and marine services) is $180–240k/day depending on field (Manta Deep highest). Four engines per drillship map to C-MAPSS units (20 units).

## 4. Phase catalogue

P10 = 0.80 × P50 and P90 = 1.40 × P50 (drilling), 1.45 × P50 (completion) unless tuned.

**Drilling**

| Code | Phase | P50 h | Non-time baseline $k (Services / Materials / Logistics) |
| --- | --- | --- | --- |
| DRL-01 | Moving in | 48 | 150 / 0 / 250 |
| DRL-02 | Running conductor | 14 | 120 / 600 / 60 |
| DRL-03 | Jetting conductor | 20 | 80 / 0 / 40 |
| DRL-04 | Drill surface hole | 40 | 500 / 250 / 120 |
| DRL-05 | Run surface casing | 30 | 400 / 1,800 / 100 |
| DRL-06 | Run BOP | 48 | 200 / 0 / 100 |
| DRL-07 | Drill 16" hole | 90 | 1,100 / 450 / 200 |
| DRL-08 | Run 13-3/8" casing | 36 | 450 / 2,000 / 100 |
| DRL-09 | Drill 12-1/4" hole | 150 | 2,000 / 700 / 300 |
| DRL-10 | Run 9-5/8" casing | 48 | 600 / 2,200 / 120 |
| DRL-11 | Set bridge plug | 16 | 250 / 300 / 40 |
| DRL-12 | Hop/pull BOP | 36 | 150 / 0 / 120 |

**Completion**

| Code | Phase | P50 h | Non-time baseline $k (S / M / L) |
| --- | --- | --- | --- |
| CMP-01 | Install subsea Christmas tree | 24 | 600 / 7,500 / 200 |
| CMP-02 | Move rig from SHZ, land and latch BOP | 36 | 200 / 0 / 200 |
| CMP-03 | Recover shallow bridge plug | 12 | 200 / 0 / 40 |
| CMP-04 | Wellbore cleanup to PBTD | 40 | 600 / 300 / 80 |
| CMP-05 | TCP shoot and pull | 36 | 900 / 500 / 80 |
| CMP-06 | Post-perforating drift run / CBP recovery | 30 | 350 / 100 / 60 |
| CMP-07 | Run smart completion assemblies and tubing | 96 | 1,200 / 6,500 / 150 |
| CMP-08 | Install, run and test tubing hanger | 24 | 300 / 900 / 60 |
| CMP-09 | Well injectivity tests (injectors only) | 30 | 700 / 0 / 80 |
| CMP-10 | Well suspension | 14 | 200 / 250 / 40 |
| CMP-11 | Unlatch BOP | 12 | 80 / 0 / 40 |
| CMP-12 | Move back to SHZ | 24 | 100 / 0 / 150 |

Baseline well = a **1-zone** design (all phases): about 576 h drilling + 378 h completion. Producers skip CMP-09 (348 h completion). Indicative baseline AFE: about $69M including 10% contingency. Multi-zone designs scale the completion phases (see Completion designs). The bridge plug set in DRL-11 is the one recovered in CMP-03.

**Multipliers (apply to P50 hours and non-time cost):**

| Factor | Hours | Cost |
| --- | --- | --- |
| Field: Jubilee Alpha / Manta Deep / Orion West | 1.00 / 1.25 / 1.10 | 1.00 / 1.20 / 1.05 |
| Well type: OP / GP / WI / GI | 1.00 / 1.10 / 0.90 / 0.95 | 1.00 / 1.05 / 0.92 / 0.95 |

The **plan** knows field, well type and completion design. It does not know the rig's efficiency, the learning curve beyond a mild assumption, or luck.

### Completion designs (from your well schematics)

Six designs. Atlas's own generic versions of the schematics (the originals stay private) are the source of truth for equipment and tubing type (production tubing on producers, injection tubing on injectors); the zone rules below are indicative until they are applied.

| Code | Design | Role | Zones |
| --- | --- | --- | --- |
| P3Z | 3-zone producer | OP, GP | 3 |
| P2Z | 2-zone producer | OP, GP | 2 |
| P1Z | 1-zone producer | OP, GP | 1 |
| I3Z | 3-zone injector | WI, GI | 3 |
| I1Z | 1-zone injector | WI, GI | 1 |
| I2Z | 2-zone injector | WI, GI | 2 |

Default mix (parameters): producers P3Z 30%, P2Z 40%, P1Z 30%; injectors I3Z 30%, I2Z 30%, I1Z 40%.

Zone effects relative to the 1-zone baseline, with z = number of zones (hours and the matching services or materials cost):

| Phase | Effect |
| --- | --- |
| CMP-05 TCP shoot and pull | × (1 + 0.60 × (z − 1)) |
| CMP-06 Drift run / CBP recovery | × (1 + 0.40 × (z − 1)) |
| CMP-07 Smart completion assemblies and tubing | hours × (1 + 0.35 × (z − 1)); materials × (1 + 0.60 × (z − 1)) |
| CMP-09 Injectivity tests (injectors) | hours and services × z (one test per zone) |
| All other phases | unchanged |

## 5. Execution model

- **Actual hours** = plan P50 × rig efficiency × learning factor × noise + NPT hours, where noise is lognormal (σ ≈ 0.18 drilling, 0.22 completion).
- **Learning factor** = max(0.82, 1 − 0.03 × (sequence in campaign − 1)); the plan assumes only 0.98.
- **NPT**: independent Poisson counts per cause and phase: 1.2 events per 100 productive hours × field propensity (Orion West 1.4) × rig propensity × cause share (equipment failure 25%, weather 20%, service company 18%, waiting on equipment 15%, stuck pipe or well control 12%, other 10%). Duration lognormal, mean about 8 h. The equipment-failure rate is multiplied by 1 + 3 × wear², where wear is the rig's mean fraction of engine run elapsed (D20 run schedule). Each engine failure that falls inside a working phase adds a forced equipment-failure event (mean 36 h, equipment_id set) and later spawns a corrective work order (D21).
- **Daily reports** split each phase's hours across calendar days with activity lines; phase start and end timestamps are consistent with them.
- **Injectivity tests** (injectors): one test per zone; rate-pressure points, injectivity index with field-dependent mean and noise.
- **Post-delivery**: first-rate date = well close + tie-in lag (producers 20–90 days, injectors 30–120). OP and WI rates reuse time-shifted Volve series scaled to the well's planned initial rate; GP and GI are synthetic (exponential decline, near-constant injection, noise). A planned first-rate date exists so cost of delay can be computed.

## 6. Cost model

- **Cost categories** (6): RIG, SPREAD (both time-driven), SERVICES, MATERIALS, LOGISTICS, CONTINGENCY.
- **AFE per well × phase × category:** RIG = planned hours ÷ 24 × planned dayrate; SPREAD = planned hours ÷ 24 × planned spread rate; SERVICES, MATERIALS, LOGISTICS = baseline × cost multipliers; CONTINGENCY = 10% of the other categories.
- **Planned rate** = rig dayrate at AFE approval (one approval per campaign, 180 days before its planned start; dates before the history window use the first year's rate), expressed in whole USD per hour = round(dayrate ÷ 24); **actual rate** = rate at execution date, same rounding. Spread rates are flat per field, so rate variance comes from the rig dayrate only. Hours are kept to 0.01 h, so every time-driven line is exact to the cent. A rising market creates real rate variance.
- **Actual spend:** time-driven lines = actual hours ÷ 24 × actual rate; other lines = AFE × (1 + noise, plus a share of NPT cost impact); CONTINGENCY actual = 0 (consumed into other lines). Postings carry dates with a lag of up to about 90 days after phase end.
- **WCE snapshots:** at AFE approval (WCE = AFE), at about 20/40/60/80% of the well timeline, and at well close (WCE = actual). For completed phases WCE = actual; for open or future phases WCE = AFE × (1 + cumulative overrun ratio seen so far × 0.7) plus noise that shrinks as the well progresses.
- **AFE supplements:** issued with some probability when WCE exceeds AFE by more than 10%; original AFE stays the variance baseline.
- **Smart completions equipment (D15):** a bill of materials per completion design, built from your well schematics and equipment list (one set of zone components per zone). Until it is built, a minimal placeholder is used. Component costs must sum to the CMP-07 MATERIALS cost.

## 7. Cross-links

- **Rig engines (D20):** C-MAPSS units mapped to drillship engines; one cycle = one operating day. Engine failure at end of a series triggers equipment-failure NPT and a corrective work order; the engine is then overhauled and remapped to a new unit.
- **HSE (D22):** incidents are Poisson in rig exposure hours, with higher rates in heavy-lift and marine phases (BOP handling, tree installation, moves); each links to rig and phase.
- **Opex (D24):** monthly per field = fixed cost + cost per producing well.

## 8. Invariants (automated tests)

| ID | Invariant |
| --- | --- |
| I-01 | Each well has exactly one field, type and campaign; counts match the configured mix |
| I-02 | No drillship is on two campaigns or wells at overlapping times |
| I-03 | Phases per well are sequential, with no overlaps and correct order |
| I-04 | CMP-09 exists only for WI and GI |
| I-05 | Sum of daily report hours per well × phase = phase actual hours (tolerance 0.5 h) |
| I-06 | AFE total per well = sum of its lines; time-driven AFE lines = planned hours × planned rate |
| I-07 | Cost identity: actual − AFE = time effect + rate effect + other effect, exact to the cent |
| I-08 | Final WCE snapshot equals actual for every line; first snapshot equals AFE |
| I-09 | No actual spend before phase start or more than about 90 days after well close |
| I-10 | NPT hours ≤ phase actual hours |
| I-11 | Campaign totals equal the sum of their wells |
| I-12 | Rates exist only after first-rate date; Brent has a price for every needed date |
| I-13 | Same seed gives byte-identical output |
| I-14a | Zone count matches the design; injectivity tests and zone-level equipment counts equal the zone count |
| I-14 | **Recoverable signals:** DS-03 shows the worst normalised performance, the learning curve slope is negative, Manta Deep is hardest, Orion West has the most NPT. The analysis (BQ-03, BQ-07, BQ-02, BQ-04) must rediscover these. |

## 9. Outputs

Generators write Parquet to `datasets/synthetic/` (reference and history) and load the WellOps and CMMS OLTP schemas. The campaign simulator can replay any campaign day by day into the OLTP for the live tracker.
