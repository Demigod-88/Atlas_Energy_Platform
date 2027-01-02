# Atlas Energy Platform — Data Dictionary (v3.1)

> Real-dataset columns are based on the published formats; **verify against your files** with `scripts/inventory_datasets.py` in M0 and correct this file where they differ. Generator parameters (rig efficiency, NPT propensity, field difficulty) are deliberately **not stored in any dataset**: the analysis has to discover them.

## 1. Source systems

| ID | System | Datasets |
| --- | --- | --- |
| S1 | Well Planning & Scheduling | D01, D02, D04, D05, D06, D15 |
| S2 | Well Operations Reporting (WellOps, OLTP Postgres) | D08, D09, D10, D17 |
| S3 | Cost Control, ERP & Market Data | D11, D12, D13, D14, D23, D24 |
| S4 | Rig & Contract Management | D03, D07 |
| S5 | Production Accounting | D16 |
| S6 | SCADA / Historian | D18, D20 |
| S7 | CMMS (OLTP Postgres) | D21 |
| S8 | HSE & Integrity Management | D19, D22 |

## 2. The 24 datasets

| ID | Dataset | Source | Origin | Grain | Pattern |
| --- | --- | --- | --- | --- | --- |
| D01 | `field_master` | S1 | Synthetic | field | Batch |
| D02 | `well_master` | S1 | Synthetic | well | Batch, SCD2 in Silver |
| D03 | `drillship_master` (+ `rig_rate_history`) | S4 | Synthetic | drillship; rate period | Batch, SCD2 |
| D04 | `campaign_master` | S1 | Synthetic | campaign | Batch |
| D05 | `phase_catalog` (+ `completion_design_catalog`) | S1 | Synthetic (reference); designs from your well schematics | phase (24 rows); design (6 rows) | Batch |
| D06 | `well_phase_plan` | S1 | Synthetic | well × phase | Batch |
| D07 | `well_rig_assignment` | S4 | Synthetic | well × rig period | Batch |
| D08 | `phase_execution` | S2 | Synthetic | well × phase | **CDC** |
| D09 | `daily_operations_report` | S2 | Synthetic (vocabulary and narratives sampled from the Volve daily drilling reports, 1,759 XML files; completion wording supplemented by the generator). Covers drilling and completion days. | well × day × activity | CDC + batch history |
| D10 | `npt_events` | S2 | Synthetic | NPT event | **CDC** |
| D11 | `afe_phase_cost` | S3 | Synthetic | well × phase × cost category | Batch |
| D12 | `wce_snapshots` | S3 | Synthetic | well × phase × category × snapshot | Batch |
| D13 | `actual_spend` | S3 | Synthetic | cost posting | Batch |
| D14 | `afe_header_revisions` | S3 | Synthetic | well × AFE revision | Batch |
| D15 | `smart_completion_equipment` | S1 | Built from your well schematics and equipment list (placeholder until then) | design × zone × component, expanded per well | Batch |
| D16 | `well_rate_daily` | S5 | **Real** (Volve) for OP and WI; synthetic for GP and GI | well × day | Batch |
| D17 | `injectivity_test_results` | S2 | Synthetic | well × test step | Batch |
| D18 | `well_sensor_readings` | S6 | **Real** (Petrobras 3W; WELL-* instances only, the SIMULATED and DRAWN files are labelled non-real) | well × timestamp | Batch history + stream replay |
| D19 | `well_integrity_inspections` | S8 | Synthetic | inspection | Batch |
| D20 | `rig_engine_sensor_cycles` | S6 | **Real** (NASA C-MAPSS, repurposed) | engine × cycle | Batch history + stream replay |
| D21 | `work_orders` (+ `technicians`, `fault_codes`) | S7 | Synthetic | work order | **CDC** |
| D22 | `hse_incidents` (+ `hse_exposure_hours`) | S8 | Synthetic | incident; rig × month | Batch |
| D23 | `brent_price_daily` | S3 | **Real** (public series) | day | Batch |
| D24 | `field_opex_monthly` | S3 | Synthetic | field × month × category | Batch |

## 3. Simulation clock, crosswalks, assumptions

**Atlas calendar.** History window 2015-01-01 to 2025-12-31 (confirmed: the Brent file covers 1987-05-20 to 2026-07-27). Re-dating rules:

- **Volve (D16):** each valid source series is shifted to the fictional well's first-rate date and scaled to its planned initial rate. Oil producers use oil, gas, and produced-water streams. Water injectors use the injection-water stream only; WI-labelled source series without positive injection volume are excluded.
- **3W (D18):** each source instance is shifted into the window; the shift is stored per instance. Only the 40 real WELL-* instances count as real; they are reused across Atlas wells and each reuse is recorded in `xwalk_well_source`.
- **C-MAPSS (D20):** one cycle = one operating day, anchored at the engine's commissioning or overhaul date. Only `train_FD001` (100 run-to-failure units) is used; RUL = last cycle of the unit minus current cycle.
- **Brent (D23):** original dates (so revenue uses real prices at the Atlas dates).
- **Replay:** records stream in simulation-time order at a configurable speed factor.

**Crosswalks:** `xwalk_well_source` (well_id ↔ Volve well code and/or 3W instance, date shift, rate scale) and `xwalk_equipment_source` (one row per engine run: equipment_id, drillship_id, C-MAPSS subset and unit, run_no, valid_from, valid_to, unit_cycles, cycles_used, ends_in_failure). Runs are separated by a 14-day overhaul; engines on rigs built before the window start their first run before it, so they are not in step; units are reused and every reuse is recorded here. Reuse of a source series for several fictional wells is allowed if recorded.

**Assumptions:**

| ID | Status | Assumption |
| --- | --- | --- |
| A-01 | Open | Well injectivity tests (CMP-09) apply only to water and gas injectors; producers skip that phase |
| A-02 | Resolved | Tubing type follows the well schematic for each completion design (production tubing on producers, injection tubing on injectors) |
| A-03 | Resolved | The plug previously labelled GT/GTV is the **bridge plug**: set in DRL-11, recovered in CMP-03 |
| A-04 | Resolved | "Hop/pull BOP" (DRL-12) is a single phase |
| A-05 | Open | The same drilling and completion phases apply to all six completion designs, with zone effects on CMP-05, 06, 07 and 09 |

## 4. Glossary

| Term | Meaning |
| --- | --- |
| AFE | Authorisation for Expenditure: the approved cost baseline (original AFE; supplements tracked separately) |
| WCE | Well Cost Estimate: latest estimate of final cost (actual to date plus estimate to go) |
| Actual spend | Costs posted to date |
| OP / GP / WI / GI | Oil producer / gas producer / water injector / gas injector |
| Campaign | A sequence of wells delivered by a primary drillship in one field |
| Drillship | Offshore drilling vessel; has a dayrate; spread cost covers support vessels and marine services |
| NPT | Non-productive time |
| P10 / P50 / P90 | Planned-duration percentiles; P50 is the plan baseline |
| BOP | Blowout preventer |
| SHZ | Safe Handling Zone (as used in your phase list) |
| TCP | Tubing-conveyed perforating |
| CBP | Composite bridge plug |
| PBTD | Plug-back total depth |
| Bridge plug | Plug set at DRL-11 and recovered at CMP-03 (shorthand in the original phase list: GT/GTV plug) |
| Completion design | One of six well designs: P3Z, P2Z, P1Z, I3Z, I2Z, I1Z |
| Zone | A producing or injection interval isolated and controlled separately in a multi-zone completion |
| Smart completion | Completion with remotely controllable downhole valves and gauges |
| Injectivity test | Test of injection rate against pressure to assess an injector's capacity |
| SCD2 | Slowly changing dimension, type 2: full history of attribute changes |

## 5. Dataset details (key columns)

**D01 `field_master`:** `field_id` PK, `field_name`, `field_type`, `water_depth_m`, `first_oil_date`, `realisation_diff_usd_bbl`, `spread_rate_usd_day`.

**D02 `well_master`:** `well_id` PK, `field_id`, `campaign_id`, `sequence_in_campaign`, `well_name`, `well_type` (OP/GP/WI/GI), `completion_design` (P3Z/P2Z/P1Z/I3Z/I2Z/I1Z), `zone_count`,`target_depth_m`,`planned_first_rate_date`,`actual_first_rate_date` (filled after execution),`planned_initial_rate`,`rate_unit`,`status`.

**D03 `drillship_master`:** `drillship_id` PK, `name`, `build_year`, `water_depth_rating_m`, `contractor`. **`rig_rate_history`:** `drillship_id`, `valid_from`, `valid_to`, `dayrate_usd`.

**D04 `campaign_master`:** `campaign_id` PK, `campaign_name`, `field_id`, `primary_drillship_id`, `planned_start_date`, `planned_end_date`, `actual_start_date`, `actual_end_date`, `planned_well_count`, `status`.

**D05 `phase_catalog`:** `phase_code` PK (DRL-01..12, CMP-01..12), `phase_name`, `category` (DRILLING/COMPLETION), `sequence_no`, `applies_to_types`(comma-separated well types, e.g. `WI,GI`). **`completion_design_catalog`:** `design_code` PK, `design_name`, `well_role` (producer/injector), `zone_count`, `tubing_type`, `design_description` (generic text written for Atlas).

**D06 `well_phase_plan`:** `well_id`, `phase_code`, `planned_hours_p10`, `planned_hours_p50`, `planned_hours_p90`, `planned_start_ts`, `planned_end_ts`, `planned_drillship_id`, `plan_version`.

**D07 `well_rig_assignment`:** `well_id`, `drillship_id` (actual), `from_ts`, `to_ts`, `reason` (primary or swap).

**D08 `phase_execution` (WellOps OLTP):** `phase_execution_id` PK, `well_id`, `phase_code`, `drillship_id`, `status` (not_started / in_progress / complete), `actual_start_ts`, `actual_end_ts`, `actual_hours`, `npt_hours`, `last_updated_ts`.

**D09 `daily_operations_report`:** `report_id` PK, `well_id`, `report_date`, `phase_code`, `report_type` (DDR or DCR, derived from the phase category), `depth_md_m`, `activity_code` (NPT lines carry `NPT`), `activity_hours`, `activity_state` (ok/fail; fail lines are NPT and `state_detail` holds the NPT cause), `state_detail`, `summary_text`. A well's report days are continuous from its first to its last working day, and line hours reconcile exactly to D08 (I-05). Wording source: Volve daily drilling report XML, `activity` rows (`dTimStart`, `dTimEnd`, `md`, `phase`, `proprietaryCode`, `state`, `stateDetailActivity`, `comments`). Only vocabulary and sampled comment text are used, with real well names and dates removed; structure, hours and well assignment are generated.

**D10 `npt_events`:** `npt_id` PK, `well_id`, `phase_code`, `drillship_id`, `start_ts`, `end_ts`, `hours`, `cause_category` (equipment failure, weather, waiting on equipment, stuck pipe or well control, service company, other), `description`, `equipment_id` (nullable; set when the event is a main-engine failure).

**D11 `afe_phase_cost`:** `afe_id`, `well_id`, `phase_code`, `cost_category` (RIG, SPREAD, SERVICES, MATERIALS, LOGISTICS, CONTINGENCY), `afe_amount_usd`, `planned_hours` (0.01 h resolution) and `planned_rate_usd_hr` (whole USD per hour = round(dayrate ÷ 24); time-driven lines only). One AFE per well: `afe_id` = `AFE-<well_id>`.

**D12 `wce_snapshots`:** `well_id`, `phase_code`, `cost_category`, `snapshot_date`, `snapshot_seq`, `wce_amount_usd`, `well_pct_complete`.

**D13 `actual_spend`:** `posting_id` PK, `well_id`, `phase_code`, `cost_category`, `posting_date`, `amount_usd`, `hours` and `rate_usd_hr` (time-driven postings only).

**D14 `afe_header_revisions`:** `afe_id`, `well_id`, `revision_no`, `revision_date`, `approved_amount_usd`, `revision_type` (original or supplement), `reason`.

**D15 `smart_completion_equipment`:** `component_id`, `design_code`, `zone_no`, `well_id` (after expansion per well), `assembly_name`, `component_type`, `description`, `quantity`, `unit_cost_usd`, `vendor`, `delivered_date`. Built from the six well schematics and your equipment list (placeholder columns until then); component costs must sum to the CMP-07 MATERIALS cost.

**D16 `well_rate_daily`:** `well_id`, `rate_date`, `oil_sm3`, `gas_sm3`, `water_sm3`, `injection_water_sm3`, `injection_gas_sm3`, `on_stream_hours`, `avg_whp`, `avg_wht`, `avg_choke_size`, `data_origin` (real/synthetic). Real source: `Volve production data.xlsx`, sheet "Daily Production Data" (15,634 rows). Mapping: `DATEPRD`→`rate_date`, `BORE_OIL_VOL`→`oil_sm3`, `BORE_GAS_VOL`→`gas_sm3`, `BORE_WAT_VOL`→`water_sm3`, `BORE_WI_VOL`→`injection_water_sm3`, `ON_STREAM_HRS`→`on_stream_hours`, `AVG_WHP_P`→`avg_whp`, `AVG_WHT_P`→`avg_wht`, `AVG_CHOKE_SIZE_P`→`avg_choke_size`. Also available, unused for now: downhole pressure and temperature, tubing and annulus pressure, `FLOW_KIND`, `WELL_TYPE`. The "Monthly Production Data" sheet is a summary and is not loaded. Volumes in Sm³.

**D17 `injectivity_test_results`:** `test_id`, `well_id`, `zone_no`, `test_date`, `step_no`, `injection_rate_sm3d`, `pressure_bar`, `injectivity_index`.

**D18 `well_sensor_readings` (3W):** `timestamp`, source instance (mapped to `well_id`), `class` and `state` labels, and 27 signals: `ABER-CKGL`, `ABER-CKP`, `ESTADO-DHSV`, `ESTADO-M1`, `ESTADO-M2`, `ESTADO-PXO`, `ESTADO-SDV-GL`, `ESTADO-SDV-P`, `ESTADO-W1`, `ESTADO-W2`, `ESTADO-XO`, `P-ANULAR`, `P-JUS-BS`, `P-JUS-CKGL`, `P-JUS-CKP`, `P-MON-CKGL`, `P-MON-CKP`, `P-MON-SDV-P`, `P-PDG`, `PT-P`, `P-TPT`, `QBS`, `QGL`, `T-JUS-CKP`, `T-MON-CKP`, `T-PDG`, `T-TPT`. Sampled at about 1 Hz (inferred from row counts). Many nulls by design.

**D19 `well_integrity_inspections`:** `inspection_id`, `well_id`, `inspection_type`, `inspection_date`, `due_date`, `result`.

**D20 `rig_engine_sensor_cycles` (C-MAPSS):** `unit` (mapped to engine `equipment_id`), `cycle`, `op_setting_1..3`, `sensor_1..21`, `rul` (derived). The source files have no header row (26 space-separated columns), so Silver assigns the names. Only `train_FD001` is used; no `RUL_*.txt` files exist or are needed. Cycle = operating day.

**D21 `work_orders` (CMMS):** `work_order_id` PK, `equipment_id`, `drillship_id`, `wo_type`, `priority`, `opened_at`, `closed_at`, `status`, `technician_id`, `fault_code_id`, `linked_npt_id` (nullable).

**D22 `hse_incidents`:** `incident_id` PK, `field_id`, `well_id` (nullable), `drillship_id`, `phase_code` (nullable), `incident_date`, `category`, `severity` (1–5), `hours_lost`, `recordable_flag`. **`hse_exposure_hours`:** `drillship_id`, `month`, `hours`.

**D23 `brent_price_daily`:** `price_date`, `brent_usd_per_bbl`; non-trading days forward-filled in Silver with a flag.

**D24 `field_opex_monthly`:** `field_id`, `month`, `cost_category`, `opex_usd`.

## 6. OLTP schemas

Atlas lives in its own Postgres database, `atlas`, on the native instance, with schemas `wellops`, `cmms`, `stg`, `gold` and `obs`. A separate database keeps these generic schema names from colliding with other projects on the shared platform.

```
wellops: campaign, well, phase_execution, daily_report, npt_event, cost_posting
cmms:    equipment(equipment_id PK, drillship_id, equipment_type, install_date, source_unit_ref)
         technicians, fault_codes
         work_orders(work_order_id PK, equipment_id FK, wo_type, priority, opened_at, closed_at,
                     status, technician_id FK, fault_code_id FK, linked_npt_id)
```

Status changes happen through real UPDATEs; Debezium captures them.

## 7. Gold star schema

**Dimensions:** `dim_date`, `dim_field`, `dim_well` (SCD2), `dim_campaign`, `dim_drillship` (SCD2 on rates), `dim_phase`, `dim_well_type`, `dim_completion_design`, `dim_cost_category`, `dim_npt_cause`, `dim_event_type`, `dim_equipment`, `dim_fault_code`, `dim_hse_category`

**Facts**

| Fact | Grain | Key measures |
| --- | --- | --- |
| `fact_phase_performance` | well × phase | planned P10/P50/P90 hours, actual hours, NPT hours, variance, overrun %, AFE, WCE latest, actual cost, cost variance, time/rate/other effects, rig, campaign, sequence in campaign |
| `fact_phase_cost_line` | well × phase × cost category | AFE, WCE latest, actual |
| `fact_wce_snapshot` | well × phase × category × snapshot | WCE amount, well % complete, WCE error against final actual |
| `fact_well_delivery` | well | planned and actual days, AFE original and current, WCE, actual total, planned vs actual first-rate date, delay days, cost of delay |
| `fact_daily_operations` | well × day × activity | hours by activity and phase |
| `fact_npt_event` | NPT event | hours, cause, cost impact, linked work order |
| `fact_injectivity_test` | well × test | injectivity index, rate, pressure |
| `fact_well_rate_daily` | well × day | volumes, boe, injection volumes, revenue |
| `fact_well_event` | well event window | class, duration, detection lead time |
| `fact_integrity_inspection` | inspection | result, overdue flag |
| `fact_rig_engine_health` | engine × day | health index, predicted RUL, alert level |
| `fact_work_order` | work order | type, duration, backlog flag |
| `fact_hse_incident` | incident | severity, hours lost, recordable flag, rig, phase |
| `fact_field_opex` | field × month × category | opex, opex per boe |
| `fact_commodity_price_daily` | day | Brent price |

Working agreement (updated 2026-12-06): the user authorized the assistant to create the first Gold schema draft. The implementation is now in `dbt_gold/models`; the fact grains and calculation assumptions are documented in `ARCHITECTURE.md` Section 9 and verified in `BUILD_LOG.md` Session 7.

## 8. Data quality rules (starter set)

- Keys not null and unique on dimensions; relationships on every fact foreign key.
- All invariants I-01 to I-14 in `SYNTHETIC_DATA_SPEC.md`, enforced in generators (tests) and checked downstream in dbt.
- D08 vs D09: phase hours reconcile; D13 vs D11 totals roll up to campaign totals.
- D16: volumes ≥ 0; on-stream hours 0–24; rates only after first-rate date.
- D18: timestamps monotonic per well; gaps larger than the expected interval flagged (Orion West expected to fail).
- D20: cycle strictly increasing per engine.
- D23: no zero or negative prices; coverage for the whole Atlas window.
- Cross-layer: row counts reconcile Bronze → Silver (plus quarantine) → Gold.

## 9. Assumptions and limitations

- A-01 (injectivity testing): the synthetic universe applies injectivity tests to injector wells only. This is a modelling assumption for the portfolio dataset, not a claim about every operator's operating procedure.
- A-05 (phase applicability): the Atlas simulation uses a common phase catalogue across well types, with applicability represented in the phase catalogue. This is a deliberate simplification of the fictional operating model.
- D15 smart-completion equipment is a generic Atlas representation. It is not reconstructed from proprietary schematics or an employer equipment list.
- Volve production and daily drilling report source material is used only for attributed public-data-derived rate series and vocabulary; Atlas operational identities, records and dates are synthetic.
