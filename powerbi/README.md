# Power BI M3 semantic model

The M3 semantic model is saved as `Atlas Energy.pbix` and is connected to PostgreSQL `atlas.gold` in **Import** mode. The live model was inspected and queried through the Power BI Authoring MCP; validation evidence is in `docs/evidence/M3_POWERBI_READINESS.md`.

## Import tables

Dimensions: `dim_date`, `dim_field`, `dim_well`, `dim_campaign`, `dim_drillship`, `dim_phase`, `dim_well_type`, `dim_completion_design`, `dim_cost_category`, `dim_npt_cause`, `dim_event_type`, `dim_equipment`, `dim_fault_code`, `dim_hse_category`.

Facts: all `fact_*` tables. Keep `fact_well_event` import optional if memory becomes an issue (1,892,923 rows).

The warehouse creates 14 dimensions and 15 facts. The model adds `dim_drillship_rate` for rig-rate history and `_Measures` for 40 DAX measures.

## Relationship setup

Use single-direction, one-to-many relationships from dimensions to facts. The model retains natural keys for compatibility with the warehouse. For SCD2 entities use the active/current dimension row for well-level reporting; detailed phase performance is already resolved to the well version effective at planned phase start. For `dim_drillship`, use `drillship_id` for rig-level comparisons and `valid_from`/`valid_to` for rate history analysis. Date relationships use the relevant date column, with one active relationship per fact and inactive role-playing date relationships where multiple dates are needed.

| Dimension | Fact key | Notes |
| --- | --- | --- |
| `dim_well` | `well_id` | SCD2; use current well row for delivery/rate facts, phase fact resolves planned-start version |
| `dim_field` | `field_id` | Field rollups |
| `dim_campaign` | `campaign_id` | Campaign rollups |
| `dim_phase` | `phase_code` | Phase performance and operations |
| `dim_cost_category` | `cost_category` | Cost facts |
| `dim_date` | date columns | Mark `date_day` as the date table; configure role-playing dates as needed |
| `dim_npt_cause` | `cause_category` | NPT events |
| `dim_hse_category` | `hse_category` | HSE events |
| `dim_equipment` | `equipment_id` | Equipment health and work orders |
| `dim_fault_code` | `fault_code_id` | Work orders |

## Measures (DAX)

```DAX
Planned Hours = SUM(fact_phase_performance[planned_hours_p50])
Actual Hours = SUM(fact_phase_performance[actual_hours])
Time Variance Hours = [Actual Hours] - [Planned Hours]
Actual Cost = SUM(fact_phase_performance[actual_cost_usd])
AFE Cost = SUM(fact_phase_performance[afe_usd])
Cost Variance = [Actual Cost] - [AFE Cost]
Time Effect = SUM(fact_phase_performance[time_effect_usd])
Rate Effect = SUM(fact_phase_performance[rate_effect_usd])
Other Effect = SUM(fact_phase_performance[other_effect_usd])
Cost Variance Reconciliation = [Cost Variance] - [Time Effect] - [Rate Effect] - [Other Effect]
WCE Absolute Error = SUMX(fact_wce_snapshot, ABS(fact_wce_snapshot[wce_error_usd]))
NPT Hours = SUM(fact_npt_event[hours])
