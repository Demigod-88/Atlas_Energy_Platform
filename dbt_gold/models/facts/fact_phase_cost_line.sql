with afe as (
    select *
    from {{ ref('src_stg_afe_phase_cost') }}
),

wce_max as (
    select
        well_id,
        phase_code,
        cost_category,
        max(snapshot_seq) as snapshot_seq
    from {{ ref('src_stg_wce_snapshots') }}
    group by 1, 2, 3
),

wce as (
    select
        s.well_id,
        s.phase_code,
        s.cost_category,
        s.wce_amount_usd
    from {{ ref('src_stg_wce_snapshots') }} as s
    inner join
        wce_max
        on
            s.well_id = wce_max.well_id
            and s.phase_code = wce_max.phase_code
            and s.cost_category = wce_max.cost_category
            and s.snapshot_seq = wce_max.snapshot_seq
),

spend as (
    select
        well_id,
        phase_code,
        cost_category,
        sum(amount_usd) as actual_usd
    from {{ ref('src_stg_actual_spend') }}
    group by 1, 2, 3
),

v as (
    select *
    from {{ ref('src_stg_cost_variance_decomposition') }}
),

rig as (
    select
        well_id,
        phase_code,
        drillship_id
    from {{ ref('fact_phase_performance') }}
)

select
    a.well_id,
    a.phase_code,
    a.cost_category,
    r.drillship_id,
    a.afe_amount_usd,
    w.wce_amount_usd as wce_latest_usd,
    v.actual_minus_afe_usd,
    v.time_effect_usd,
    v.rate_effect_usd,
    v.other_effect_usd,
    md5(a.well_id || '|' || a.phase_code || '|' || a.cost_category)
        as phase_cost_key,
    coalesce(s.actual_usd, 0) as actual_usd
from afe as a
left join
    wce as w
    on
        a.well_id = w.well_id
        and a.phase_code = w.phase_code
        and a.cost_category = w.cost_category
left join
    spend as s
    on
        a.well_id = s.well_id
        and a.phase_code = s.phase_code
        and a.cost_category = s.cost_category
left join
    v
    on
        a.well_id = v.well_id
        and a.phase_code = v.phase_code
        and a.cost_category = v.cost_category
left join
    rig as r
    on
        a.well_id = r.well_id
        and a.phase_code = r.phase_code
