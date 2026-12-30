with dates as (
    select
        well_id,
        min(actual_start_ts_utc)::date as actual_first_work_date,
        max(actual_end_ts_utc)::date as actual_delivery_date
    from {{ ref('src_stg_phase_execution') }}
    group by 1
),

costs as (
    select
        well_id,
        sum(afe_amount_usd) as original_afe_usd
    from {{ ref('src_stg_afe_phase_cost') }}
    group by 1
),

wce_latest as (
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
        sum(s.wce_amount_usd) as latest_wce_usd
    from {{ ref('src_stg_wce_snapshots') }} as s
    inner join
        wce_latest as m
        on
            s.well_id = m.well_id
            and s.phase_code = m.phase_code
            and s.cost_category = m.cost_category
            and s.snapshot_seq = m.snapshot_seq
    group by 1
),

spend as (
    select
        well_id,
        sum(amount_usd) as actual_total_usd
    from {{ ref('src_stg_actual_spend') }}
    group by 1
)

select
    w.well_id,
    w.field_id,
    w.campaign_id,
    w.sequence_in_campaign,
    w.planned_first_rate_date,
    w.actual_first_rate_date,
    d.actual_first_work_date,
    d.actual_delivery_date,
    c.original_afe_usd,
    x.latest_wce_usd,
    s.actual_total_usd,
    (d.actual_delivery_date - d.actual_first_work_date) as actual_delivery_days,
    (w.actual_first_rate_date - w.planned_first_rate_date) as delay_days,
    case
        when
            w.well_type in ('OP', 'GP')
            then
                greatest(
                    0,
                    (
                        w.actual_first_rate_date - w.planned_first_rate_date
                    )::numeric
                    * coalesce(w.planned_initial_rate, 0)
                    * case
                        when w.well_type = 'OP'
                            then 6.28981 * coalesce(
                                b.brent_usd_per_bbl
                                - f.realisation_diff_usd_bbl,
                                0
                            )
                        else 0.0353147 * 4.0
                    end
                )
        else 0
    end as cost_of_delay_usd
from {{ ref('dim_well') }} as w
left join dates as d on w.well_id = d.well_id
left join costs as c on w.well_id = c.well_id
left join wce as x on w.well_id = x.well_id
left join spend as s on w.well_id = s.well_id
left join
    {{ ref('src_stg_field_master') }} as f
    on w.field_id = f.field_id
left join
    {{ ref('src_stg_brent_price_daily') }} as b
    on w.planned_first_rate_date = b.price_date
where w.is_current
