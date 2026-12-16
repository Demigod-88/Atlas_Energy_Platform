select
    n.npt_id,
    n.well_id,
    n.phase_code,
    n.drillship_id,
    n.start_ts_utc::date as event_date,
    n.start_ts_utc,
    n.end_ts_utc,
    n.hours,
    n.cause_category,
    n.equipment_id,
    w.linked_npt_id,
    n.hours
    * (
        coalesce(r.dayrate_usd, 0) / 24.0
        + coalesce(f.spread_rate_usd_day, 0) / 24.0
    ) as estimated_cost_impact_usd
from {{ ref('src_stg_npt_events') }} as n
left join {{ ref('src_stg_work_orders') }} as w on n.npt_id = w.linked_npt_id
left join {{ ref('src_stg_well_master') }} as wm on n.well_id = wm.well_id
left join {{ ref('src_stg_field_master') }} as f on wm.field_id = f.field_id
left join
    {{ ref('src_stg_rig_rate_history') }} as r
    on
        n.drillship_id = r.drillship_id
        and n.start_ts_utc::date >= r.valid_from
        and n.start_ts_utc::date < coalesce(r.valid_to, '9999-12-31'::date)
