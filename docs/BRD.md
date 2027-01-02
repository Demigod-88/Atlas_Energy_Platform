# Atlas Energy Platform — Business Requirements Document (v3)

## 1. Purpose

Defines what the platform must do and why. Every requirement traces to a business question (Section 3) and a milestone in `BUILD_PLAN.md`. If it is not here, it is not built.

## 2. Stakeholders (nine departments)

| Department | Primary concern |
| --- | --- |
| Well Delivery Planning | Campaign plans, phase time plans (P10/P50/P90), AFE basis |
| Drilling Operations | Drilling phase performance, NPT |
| Completions Operations | Completion phase performance, injectivity results |
| Cost Control | AFE vs WCE vs actual, variance and forecast accuracy |
| Rig & Contracts | Drillship dayrates, rig performance, rig of choice per campaign |
| Production & Injection | Delivered wells: production and injection vs plan |
| Reliability & Integrity | Rig engine health, work orders, well flow events, inspections |
| HSE | Incidents by campaign, rig and phase |
| Executive | One trusted portfolio view across fields and campaigns |

## 3. Business questions

| ID | Question | Dept |
| --- | --- | --- |
| BQ-01 | For each campaign, how did actual duration and cost compare with plan (time, AFE, WCE, actual), in total and per well? | Planning, Cost Control |
| BQ-02 | Across the 24 drilling and completion phases, where do we lose the most time and money, by well type and field? | Drilling, Completions |
| BQ-03 | Which drillship performs best and worst against plan once well type, field and campaign sequence are controlled for? | Rig & Contracts |
| BQ-04 | How many NPT hours and dollars, from which causes, by phase, rig and field? Does rig engine degradation precede equipment-failure NPT? | Drilling, Reliability |
| BQ-05 | How does WCE evolve against AFE as a well progresses, and how accurate is it at 25%, 50% and 75% complete? | Cost Control |
| BQ-06 | How much of each cost variance is a time effect, a rate effect, or a scope/material effect? | Cost Control |
| BQ-07 | Do wells get faster and cheaper as a campaign progresses (learning curve)? | Planning, Rig & Contracts |
| BQ-08 | What is the drilling vs completion split of time and cost by well type (OP, GP, WI, GI), completion design (zones) and field? | Planning |
| BQ-09 | How do injector injectivity test results compare across fields and wells? | Completions |
| BQ-10 | How do delivered wells perform against planned initial rates, and how long from delivery to first production or injection? | Production & Injection |
| BQ-11 | Which wells show abnormal flow behaviour, and which integrity inspections are overdue or failed? | Reliability & Integrity |
| BQ-12 | What is the cost of delay (late first oil × Brent), and capex per well versus the value it delivers? | Cost Control, Executive |
| BQ-13 | What is the incident profile by campaign, rig, phase and field? | HSE |
| BQ-14 | What is the portfolio view: campaigns, fields, rigs, cost, time, production, HSE, with drill-down to well and phase? | Executive |
| BQ-15 | Can we trust the numbers? (freshness, completeness, reconciliation, per source and field) | All |

## 4. Functional requirements

**Data universe**

- FR-01 Generate 150+ wells across 3 fields with the well mix in the charter (OP, GP, WI, GI), six completion designs (1-, 2- and 3-zone producers; 1-, 2- and 3-zone injectors), 14 campaigns, and 5 drillships; the generator scales by parameter.
- FR-02 Each campaign has one primary drillship; a drillship is never on two campaigns at once; the rig that actually executed each well is recorded.
- FR-03 All generator invariants in `SYNTHETIC_DATA_SPEC.md` pass as automated tests.

**Ingestion**

- FR-04 Land every batch source in Bronze unmodified with `ingest_ts`, `source_file`, `batch_id`.
- FR-05 Ingestion is idempotent.
- FR-06 A campaign simulator writes day-by-day operational updates (daily reports, phase status, NPT) into the WellOps OLTP at a configurable speed.
- FR-07 CDC captures WellOps and CMMS tables into Kafka and Bronze.
- FR-08 A replay producer streams 3W well sensors and rig engine sensors, with gap and out-of-order toggles.
- FR-09 A generic Atlas smart-completions equipment representation (D15) is generated and linked to the materials cost of the smart-completion phase; no proprietary schematics or equipment lists are required.

**Transformation (Silver)**

- FR-10 Standardise units, timestamps (UTC), codes and names.
- FR-11 Conform identifiers through crosswalks; SCD Type 2 for wells, drillships (rates) and equipment.
- FR-12 De-duplicate on declared business keys; quarantine invalid rows with reason codes.
- FR-13 Derive phase actuals from daily reports and reconcile with `phase_execution`.
- FR-14 Derive 3W event windows and a rig-engine health index with predicted RUL.

**Warehouse (Gold)**

- FR-15 Publish the star schema in `DATA_DICTIONARY.md` Section 6.
- FR-16 Planned vs actual time per well × phase, with variance and percent overrun, versus the P50 plan; also record attainment against P10 and P90.
- FR-17 AFE vs WCE (latest) vs actual cost per well × phase × cost category.
- FR-18 Exact cost variance decomposition: time effect + rate effect + other effect = actual − AFE.
- FR-19 WCE accuracy by completion bucket from WCE snapshots.
- FR-20 Campaign, rig and field rollups, normalised for well type, field and sequence.
- FR-21 Learning-curve measure (hours and cost by sequence within campaign).
- FR-22 Cost of delay and revenue using Brent and field realisation differentials.
- FR-23 Post-delivery performance versus planned initial rate; time from delivery to first rate.
- FR-24 Reconciliations: phase hours vs daily reports; actual spend roll-ups vs campaign totals; final WCE equals actual at well close.
- FR-25 Every key and relationship tested in dbt; docs generated.

**Streaming and CDC**

- FR-26 Live campaign tracker: phase progress per well from CDC, with a behind-plan alert when a phase exceeds its P90 plan.
- FR-27 Live NPT alerts from CDC.
- FR-28 Well anomaly alerts from 3W replay, with detection lead time measured against labels.
- FR-29 Rig engine RUL alerts (warning and critical).
- FR-30 All alerts persisted to `obs.alerts`.

**Observability and incident response**

- FR-31 Freshness per source (`obs.freshness`); FR-32 DQ results (`obs.dq_results`); FR-33 pipeline run history (`obs.pipeline_runs`); FR-34 failure and SLA-miss callbacks on every DAG; FR-35 cross-layer row-count reconciliation.
- FR-36 INCIDENT_001: silent feed drop at Orion West injected, detected by the freshness monitor, resolved, and written up (time-to-detect and time-to-resolve in `obs.incidents`).
- FR-37 Stretch: INCIDENT_002: the campaign tracker stalls (CDC lag or connector stall) during a live replay.

**Power BI**

- FR-38 Power BI semantic model on the Postgres Gold star schema, Import mode, documented DAX measures.
- FR-39 Ten main report pages (Section 7) plus three drill-through pages from portfolio to campaign to well to phase.
- FR-40 Report committed as a `.pbip` project plus PDF export and screenshots.

**Engineering**

- FR-42 CI on every push: lint, unit tests, DAG integrity, `dbt build` on sample data.
- FR-43 One command to start and stop each compose profile.
- FR-44 Runbooks per alert type.
- FR-45 Query-optimisation exercise documented with `EXPLAIN ANALYZE` before and after.

## 5. Non-functional requirements

| ID | Requirement |
| --- | --- |
| NFR-01 | Any layer rebuilds from raw with no manual steps |
| NFR-02 | No secrets in the repo; credentials from a gitignored `.env` |
| NFR-03 | Runs on one laptop using compose profiles |
| NFR-04 | Scale floor: 150 wells, about 3,500 well-phase records, 100,000+ cost lines including WCE snapshots, multi-million-row sensor history |
| NFR-05 | Power BI interactions respond in a few seconds in Import mode |
| NFR-06 | Every Gold table and column is documented |
| NFR-07 | Real data attributed; synthetic data labelled; no proprietary data |

## 6. KPI definitions (v1, tune during build)

| KPI | Definition |
| --- | --- |
| Planned hours | P50 hours from the well phase plan (P10 and P90 stored too) |
| Hours variance / overrun % | actual − planned; (actual − planned) ÷ planned |
| P50 / P90 attainment | share of phases finished at or under the P50 / P90 plan |
| NPT hours / NPT % | hours of non-productive time; NPT ÷ actual hours |
| AFE | Approved baseline cost (original AFE; supplements tracked separately) |
| WCE | Latest estimate of final cost: actual to date plus estimate to go |
| Actual spend | Cost posted so far |
| Cost variance | actual − AFE (also WCE − AFE for forecast variance) |
| Time effect | (actual hours − planned hours) × planned time-driven rate per hour |
| Rate effect | (actual rate − planned rate) × actual hours |
| Other effect | actual non-time cost − AFE non-time cost |
| Identity | cost variance = time effect + rate effect + other effect (must hold exactly) |
| Time-driven rate | (rig dayrate + spread cost) ÷ 24 per hour |
| Rig performance index | actual hours ÷ planned hours, normalised for well type, field and sequence |
| WCE accuracy | absolute % error of the WCE snapshot against final actual, by completion bucket (0–25, 25–50, 50–75, 75–100%) |
| Learning curve | change in hours (and cost) per well against sequence number within the campaign |
| Cost of delay | delay days × expected daily production value (producers only) |
| Revenue | oil volume × (Brent − field realisation differential); gas valued at a constant documented price |
| Injectivity index | injection rate ÷ pressure differential from the injectivity test |
| Unit conversions | 1 Sm³ oil = 6.2898 bbl; 1 Sm³ gas = 35.3147 scf; 1 boe = 6 Mscf gas |
| RUL warning / critical | predicted RUL < 30 / < 10 cycles (configurable) |
| TRIR | recordable incidents × 200,000 ÷ exposure hours |

## 7. Power BI report pages

1. Executive Portfolio 2. Campaign Performance 3. Phase Analysis (drilling and completion) 4. Rig Performance 5. Cost: AFE, WCE and Actual 6. NPT and Reliability 7. Production and Injection 8. Well Integrity and Events 9. HSE 10. Data Trust

## 8. Traceability matrix

| BQ | Requirements | Datasets | Gold objects | Page | Milestone |
| --- | --- | --- | --- | --- | --- |
| BQ-01 | FR-01,13,16,17,20 | D02, D04, D06, D08, D11–D14 | fact_well_delivery, fact_phase_performance, dim_campaign | 2 | M3 |
| BQ-02 | FR-16,17 | D05, D06, D08, D11, D13 | fact_phase_performance, dim_phase | 3 | M3 |
| BQ-03 | FR-02,20 | D03, D07, D08 | fact_phase_performance, dim_drillship | 4 | M3 |
| BQ-04 | FR-14,27,29 | D10, D20, D21 | fact_npt_event, fact_rig_engine_health, fact_work_order | 6 | M3, M4 |
| BQ-05 | FR-17,19 | D11, D12, D13, D14 | fact_wce_snapshot | 5 | M3 |
| BQ-06 | FR-18 | D06, D08, D11, D13, D03 | fact_phase_performance, fact_phase_cost_line | 5 | M3 |
| BQ-07 | FR-21 | D04, D08 | fact_phase_performance (sequence) | 2, 4 | M3 |
| BQ-08 | FR-15 | D02, D08, D13 | fact_phase_performance, dim_well | 3 | M3 |
| BQ-09 | FR-15 | D17 | fact_injectivity_test | 3 | M3 |
| BQ-10 | FR-23 | D02, D16 | fact_well_delivery, fact_well_rate_daily | 7 | M3 |
| BQ-11 | FR-08,28 | D18, D19 | fact_well_event, fact_integrity_inspection | 8 | M2–M4 |
| BQ-12 | FR-22 | D16, D23, D13, D24 | fact_well_delivery, fact_well_rate_daily, fact_commodity_price_daily | 1, 5 | M3 |
| BQ-13 | FR-15 | D22 | fact_hse_incident | 9 | M3 |
| BQ-14 | FR-39,40 | all | all marts | 1 | M6 |
| BQ-15 | FR-24,31–37 | all | obs.* | 10 | M5 |

## 9. Assumptions

- Phase lists, completion designs, zone effects and phase hour baselines are defined in `SYNTHETIC_DATA_SPEC.md`; open assumptions A-01 and A-05 are in `DATA_DICTIONARY.md`.
- Gas is valued at a constant documented price; only oil uses the live Brent series.
- Predicted RUL comes from a simple, explainable health-index method, not a trained model.
- All real datasets are re-dated onto the Atlas calendar (see `DATA_DICTIONARY.md` Section 3).


## 10. Validation findings (local Gold snapshot, 2027-01-01)

These are observed values from the local PostgreSQL `gold` schema. They are validation evidence, not permanent KPI targets. Re-run after a Gold rebuild or source-data change.

| Business question | Observed result | Interpretation / follow-up |
| --- | --- | --- |
| BQ-04: engine health and equipment-failure NPT | 999 equipment-failure NPT events total 11,696.9 hours. Only 124 events (20 distinct equipment IDs) had a matching engine-health record in the prior 30 days. All 124 latest prior records were `normal`; mean health index was 0.953. The other 875 events had no equipment ID or no prior health record. | The current data does not demonstrate that engine degradation precedes equipment-failure NPT. Treat this as a coverage limitation, not evidence of no relationship. Improve equipment-ID coverage and ensure health history is available before testing lead/lag or predictive association. |
| BQ-05: WCE against AFE as work progresses | Mean absolute WCE error by completion bucket: 17.6% (0-25%), 15.0% (25-50%), 12.0% (50-75%), 4.5% (75-100%). Across 21,024 phase-cost rows, AFE totals $11.916bn; latest WCE and actual each total $10.979bn. | WCE accuracy improves as completion progresses in this snapshot. Show the bucket-level error alongside WCE and final actual; do not present the average snapshot WCE as a portfolio total without selecting the latest snapshot grain. |
| BQ-10: delivered wells against planned initial rates | All 150 wells have rate records. Comparing each well's first 30 daily observations from its first non-zero rate date, average actual versus plan is: GI 1,130,984 vs 1,130,799 Sm3/d (+0.0%); GP 1,357,234 vs 1,362,341 Sm3/d (-0.4%); OP 1,655 vs 2,018 Sm3/d (-18.7%); WI 2,554 vs 4,947 Sm3/d (-49.1%). | Compare within well type and native rate unit. The current `actual_first_rate_date` window includes zero-rate days for some wells; use the first non-zero date for this initial-rate comparison and separately validate the delivery-date definition. |
| BQ-13: incidents by campaign | 73 incidents map to the 14 campaigns. Highest counts: Jubilee Alpha Campaign 2 (9), Jubilee Alpha Campaign 5 (8), Manta Deep Campaign 4 (7). 16 incidents are recordable; total lost time is 432.6 hours. | Campaign mapping is complete for this snapshot. Retain severity, recordable status and lost hours in the drill-down rather than ranking campaigns by count alone. |

### Financial sanity checks

The local Gold snapshot sums to $30.732bn estimated revenue and $101.001m cost of delay. Delivery records contain 113 early wells (negative 3,217 aggregate delay days) with zero delay cost and 37 late wells with $101.001m delay cost. These values do not reconcile to the previously observed report cards of approximately $559bn revenue and $11bn cost of delay. The model/report cache and visual measure context must be refreshed and checked before those cards are treated as valid. Do not infer a currency-unit correction from the difference alone.
