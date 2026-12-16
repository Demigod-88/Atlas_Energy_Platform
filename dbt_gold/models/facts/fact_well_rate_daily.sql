with priced as (
    select
        r.*,
        r.oil_sm3 * 6.28981 as oil_bbl,
        r.gas_sm3 * 0.0353147 as gas_mcf
    from {{ ref('src_stg_well_rate_daily') }} as r
)

select
    p.well_id,
    p.rate_date,
    p.oil_sm3,
    p.gas_sm3,
    p.water_sm3,
    p.injection_water_sm3,
    p.injection_gas_sm3,
    p.on_stream_hours,
    p.data_origin,
    p.oil_bbl + p.gas_mcf / 6.0 as boe,
    p.oil_bbl * coalesce(b.brent_usd_per_bbl - f.realisation_diff_usd_bbl, 0)
    + p.gas_mcf * 4.0 as estimated_revenue_usd
from priced as p
left join
    {{ ref('src_stg_well_master') }} as w
    on p.well_id = w.well_id
left join
    {{ ref('src_stg_field_master') }} as f
    on w.field_id = f.field_id
left join
    {{ ref('src_stg_brent_price_daily') }} as b
    on p.rate_date = b.price_date
