# Atlas Energy Platform — Project Charter (v3: Offshore Well Delivery Campaign Platform)

> **Status:** v3. Supersedes v1 and v2. Atlas is now an enterprise-scale well delivery platform: 150+ wells, 3 fields, campaigns on different drillships, and planned-vs-actual tracking of time and cost for every drilling and completion phase. Built locally first (PostgreSQL, DuckDB, Kafka, Airflow, dbt); the dashboard is Power BI. Cloud redo (Fabric, Databricks, Google Cloud) comes later.

## Document set

| File | Purpose |
| --- | --- |
| `PROJECT_CHARTER.md` | Why Atlas exists, scope, principles, success criteria (this file) |
| `BRD.md` | Business questions, requirements, KPI definitions, traceability matrix |
| `ARCHITECTURE.md` | Local architecture, layers, streaming, orchestration, observability, Power BI, cloud mapping |
| `DATA_DICTIONARY.md` | The 24 datasets, glossary, simulation clock, crosswalks, Gold star schema |
| `SYNTHETIC_DATA_SPEC.md` | Generator rules: well mix, campaigns, drillships, phase baselines, cost model, invariants |
| `BUILD_PLAN.md` | Milestones M0–M6 with deliverables and exit criteria |
| `BUILD_LOG.md` | Running log (update every session) |

---

## 1. Vision

Atlas gives an offshore operator one trusted view of how its wells are delivered: how long each drilling and completion phase took against plan, what it cost against the AFE and the current WCE, which drillship and campaign performed best, and what the delivered wells then produce or inject. It covers the full chain from campaign plan to first oil, with an observability layer that tells you whether the numbers can be trusted.

## 2. The company (fictional)

**Atlas Energy** operates three offshore fields and delivers new wells through campaigns. All names, wells, rigs and costs are fictional or synthetic.

| Field | Character | Wells | Mix (OP / GP / WI / GI) | Data personality |
| --- | --- | --- | --- | --- |
| **Jubilee Alpha** | Mature oil field under waterflood | 56 | 30 / 2 / 22 / 2 | Best instrumented, cleanest data, most repeatable wells |
| **Manta Deep** | Deepwater, high pressure, gas cap | 44 | 22 / 8 / 8 / 6 | Hardest wells: longer durations, higher cost, flow-assurance events |
| **Orion West** | Older gas-heavy field | 50 | 14 / 20 / 6 / 10 | **Deliberate wrinkle:** weakest instrumentation, feed gaps, late records, most NPT |

OP = oil producer, GP = gas producer, WI = water injector, GI = gas injector. Total: 150 wells (66 / 30 / 36 / 18). The generator scales to more than 150 by parameter.

**Completion designs:** six, modelled on your well schematics (Atlas uses its own generic versions): 1-, 2- and 3-zone producers, and 1-, 2- and 3-zone injectors. Zone count drives completion time and cost.

**Campaigns:** 14 campaigns (5 on Jubilee Alpha, 4 on Manta Deep, 5 on Orion West). Each campaign has one primary drillship, which can differ from campaign to campaign, and delivers roughly 10–12 wells in sequence. **Drillships:** a fleet of 5 fictional vessels with different dayrates and efficiency profiles; a drillship can only be on one campaign at a time.

## 3. Problem statement

1. **Cost and time overruns are found late.** Phase overruns show up in monthly reports, long after the rig has moved on.
2. **AFE, WCE and actual spend live in different systems** and are reconciled by hand.
3. **Nobody can compare rigs, campaigns and fields fairly.** Raw averages hide differences in well type, field difficulty and sequence in the campaign.
4. **Delivery is disconnected from value.** The cost of a late well is not translated into delayed production and revenue at the current oil price.
5. **Low trust in the numbers.** There is no systematic freshness, completeness or reconciliation checking.

## 4. Objectives

| # | Objective | Measured by |
| --- | --- | --- |
| O1 | Model 150+ wells, 3 fields, 14 campaigns, 5 drillships as a coherent, rule-driven dataset | Generator invariants all pass (see `SYNTHETIC_DATA_SPEC.md`) |
| O2 | Track planned vs actual **time** for all 24 drilling and completion phases | `fact_phase_performance` for every well × phase |
| O3 | Track **AFE vs WCE vs actual** cost by phase and cost category, with an exact variance decomposition | `fact_phase_cost_line`, `fact_wce_snapshot`, decomposition test passes |
| O4 | Compare rigs, campaigns and fields fairly | Rig and campaign performance rollups normalised for well type and field |
| O5 | Detect trouble as it happens | Live campaign tracker alerts and well/rig-engine streaming alerts |
| O6 | Make data trust visible and prove incident handling | `obs` schema populated; INCIDENT_001 caught by the freshness monitor and written up |
| O7 | Deliver a Power BI executive command center | Ten main report pages and three drill-through pages over a Postgres star schema; no RLS roles in the single-user portfolio report |

## 5. Scope

**In scope:** synthetic campaign universe, batch ingestion, streaming replay, CDC from operational Postgres (well operations and maintenance), a lake of Parquet files processed with DuckDB, a Postgres warehouse built with dbt, Airflow orchestration, observability, CI, one incident exercise (second as stretch), one query-optimisation exercise, Power BI dashboard, full documentation.

**Out of scope for the local build:** any cloud platform, schema registry and Avro (introduced in Fallowmesh), trained ML models (simple health-index and threshold logic only), real company data of any kind.

## 6. Principles

1. **Understand first.** Every step is explained as it is done; `BUILD_LOG.md` records what was built and why.
2. **Raw always lands first.** Nothing is written straight to Gold. Bronze is immutable and replayable.
3. **Real-world coherence.** Every design choice traces to a business question in the BRD.
4. **Honest provenance.** Real public datasets are attributed. Synthetic data is labelled. **No proprietary or employer data is used anywhere in this project**, including cost, rate, rig or well data. Phase names and industry terms are generic.
5. **Rules, not randomness.** Synthetic data follows documented causal rules (rig efficiency, field difficulty, learning curve) so that analysis questions have real answers.
6. **Portable choices.** Tools map to Fabric, Databricks and Google Cloud equivalents.

## 7. Data provenance

| Dataset | Origin |
| --- | --- |
| Volve production (D16) and Volve daily drilling reports (D09, vocabulary and comment text only) | **Real** — Equinor Volve open data (attribute Equinor; the Equinor Open Data Licence applies and the data is not redistributed) |
| Well sensor events (D18) | **Real** — Petrobras 3W (real WELL-* instances only; the dataset's simulated and hand-drawn files are labelled and not counted as real) |
| Rig engine sensor cycles (D20) | **Real** — NASA C-MAPSS, repurposed as drillship engine health |
| Brent price (D23) | **Real** — public daily spot series |
| Everything else (19 datasets), including all planning, cost and campaign data | **Synthetic** |

Gas producers and gas injectors have no real source data; their rate profiles are synthetic and labelled as such.

## 8. Success criteria

- 150+ wells, 14 campaigns and 5 drillships generated with all invariants passing.
- All 24 phases tracked per applicable well, with planned and actual hours, AFE, WCE and actual cost, and an exact time/rate/other variance decomposition.
- Any campaign can be traced from plan to actual, phase by phase, and cost line by cost line.
- A live campaign replay shows phase progress and raises a behind-plan alert when a phase passes its P90 plan.
- INCIDENT_001 is caught by the freshness monitor, not by eye, with a postmortem.
- CI runs lint, unit tests, DAG integrity and `dbt build` on every push.
- The Power BI report (committed as a `.pbip` project plus a PDF export) answers every business question, and the project is fully understandable from GitHub alone.

## 9. Risks

| Risk | Mitigation |
| --- | --- |
| Synthetic data feels random and gives no real insight | `SYNTHETIC_DATA_SPEC.md` defines causal rules and invariants; tests prove them |
| Real datasets differ from what the docs assume | Run `scripts/inventory_datasets.py` in M0 and reconcile the dictionary |
| Well schematics and equipment list not yet in the project | D15 and the design catalogue use a minimal placeholder until they are uploaded |
| Remaining phase assumptions are wrong (injectivity tests on injectors only; same phases for all designs) | Open assumptions A-01 and A-05 in `DATA_DICTIONARY.md`; confirm and adjust |
| Laptop resources | Compose profiles; DuckDB for batch; Spark used only for streaming |
| Power BI Desktop is Windows-only and publishing needs a licence | Build in Desktop with Import mode; commit `.pbip` and a PDF export; publishing is optional |
| Scope | Cut line: M5 extras and M6 polish go first; M0–M4 are the core |
| Rig and vessel names may match real vessels | Names are fictional; check before publishing publicly |

## 10. Interview story

"I built a well delivery platform for a fictional offshore operator: 150 wells, 3 fields, 14 campaigns on 5 drillships. For every drilling and completion phase it compares planned and actual time, and AFE against WCE against actual spend, with an exact decomposition of cost variance into time, rate and scope effects. It has a live campaign tracker fed by CDC, an observability layer that caught a silent feed failure, and a Power BI command center on a tested star schema. I can tell you which rig is genuinely best once you control for well type and field, and exactly how I know."
