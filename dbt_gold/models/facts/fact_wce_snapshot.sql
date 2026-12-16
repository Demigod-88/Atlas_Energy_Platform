with final as (
    select
        well_id,
        phase_code,
        cost_category,
        sum(amount_usd) as final_actual_usd
    from {{ ref('src_stg_actual_spend') }}
    group by 1, 2, 3
)

select
    s.well_id,
    s.phase_code,
    s.cost_category,
    s.snapshot_date,
    s.snapshot_seq,
    s.wce_amount_usd,
    s.well_pct_complete,
    f.final_actual_usd,
    md5(
        s.well_id
        || '|'
        || s.phase_code
        || '|'
        || s.cost_category
        || '|'
        || s.snapshot_seq::text
    ) as wce_snapshot_key,
    case
        when s.well_pct_complete < 25 then '0-25%' when
            s.well_pct_complete < 50
            then '25-50%'
        when s.well_pct_complete < 75 then '50-75%' else '75-100%'
    end as completion_bucket,
    s.wce_amount_usd - f.final_actual_usd as wce_error_usd,
    abs(s.wce_amount_usd - f.final_actual_usd)
    / nullif(abs(f.final_actual_usd), 0)
        as wce_absolute_pct_error
from {{ ref('src_stg_wce_snapshots') }} as s
left join
    final as f
    on
        s.well_id = f.well_id
        and s.phase_code = f.phase_code
        and s.cost_category = f.cost_category
