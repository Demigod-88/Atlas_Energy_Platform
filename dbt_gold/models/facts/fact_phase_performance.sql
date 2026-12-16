with plan as (select * from {{ ref('src_stg_well_phase_plan') }}),

execution as (select * from {{ ref('src_stg_phase_execution') }}),

actual as (
    select
        well_id,
        phase_code,
        actual_hours,
        npt_hours,
        actual_start_ts_utc,
        actual_end_ts_utc,
        drillship_id
    from execution
),

afe as (
    select
        well_id,
        phase_code,
        sum(afe_amount_usd) as afe_usd
    from {{ ref('src_stg_afe_phase_cost') }}
    group by 1, 2
),

wce as (
    select
        well_id,
        phase_code,
        sum(wce_amount_usd) as wce_latest_usd
    from {{ ref('src_stg_wce_snapshots') }}
    where snapshot_seq = 6
    group by 1, 2
),

spend as (
    select
        well_id,
        phase_code,
        sum(amount_usd) as actual_cost_usd
    from {{ ref('src_stg_actual_spend') }}
    group by 1, 2
),

variance as (
    select
        well_id,
        phase_code,
        sum(actual_minus_afe_usd) as cost_variance_usd,
        sum(time_effect_usd) as time_effect_usd,
        sum(rate_effect_usd) as rate_effect_usd,
        sum(other_effect_usd) as other_effect_usd
    from {{ ref('src_stg_cost_variance_decomposition') }}
    group by 1, 2
),

base as (
    select
        w.well_version_id,
        p.well_id,
        p.phase_code,
        w.field_id,
        w.campaign_id,
        w.well_type,
        w.completion_design,
        w.sequence_in_campaign,
        p.planned_start_ts_utc::date as planned_start_date,
        p.planned_end_ts_utc::date as planned_end_date,
        p.planned_hours_p10,
        p.planned_hours_p50,
        p.planned_hours_p90,
        a.actual_hours,
        a.npt_hours,
        a.actual_start_ts_utc,
        a.actual_end_ts_utc,
        v.cost_variance_usd,
        v.time_effect_usd,
        v.rate_effect_usd,
        v.other_effect_usd,
        coalesce(a.drillship_id, p.planned_drillship_id) as drillship_id,
        coalesce(afe.afe_usd, 0) as afe_usd,
        coalesce(wce.wce_latest_usd, 0) as wce_latest_usd,
        coalesce(s.actual_cost_usd, 0) as actual_cost_usd
    from plan as p
    inner join
        {{ ref('dim_well') }} as w
        on
            p.well_id = w.well_id
            and p.planned_start_ts_utc >= w.valid_from_ts
            and (p.planned_start_ts_utc < w.valid_to_ts or w.is_current)
    left join
        actual as a
        on p.well_id = a.well_id and p.phase_code = a.phase_code
    left join
        afe
        on p.well_id = afe.well_id and p.phase_code = afe.phase_code
    left join
        wce
        on p.well_id = wce.well_id and p.phase_code = wce.phase_code
    left join
        spend as s
        on p.well_id = s.well_id and p.phase_code = s.phase_code
    left join
        variance as v
        on p.well_id = v.well_id and p.phase_code = v.phase_code
)

select
    *,
    actual_hours - planned_hours_p50 as time_variance_hours,
    100.0
    * (actual_hours - planned_hours_p50)
    / nullif(planned_hours_p50, 0) as time_overrun_pct,
    actual_cost_usd - afe_usd as actual_minus_afe_usd
from base
