{{ config(materialized='external', location=silver_location('staging','stg_well_rate_daily'), format='parquet', options={'compression':'zstd'}) }}
select cast(r.well_id as varchar) as well_id, cast(r.rate_date as date) as rate_date,
       try_cast(r.oil_sm3 as decimal(18,4)) as oil_sm3,
       try_cast(r.gas_sm3 as decimal(18,4)) as gas_sm3,
       try_cast(r.water_sm3 as decimal(18,4)) as water_sm3,
       try_cast(r.injection_water_sm3 as decimal(18,4)) as injection_water_sm3,
       try_cast(r.injection_gas_sm3 as decimal(18,4)) as injection_gas_sm3,
       try_cast(r.on_stream_hours as decimal(6,2)) as on_stream_hours,
       try_cast(r.avg_whp as decimal(18,4)) as avg_whp,
       try_cast(r.avg_wht as decimal(18,4)) as avg_wht,
       try_cast(r.avg_choke_size as decimal(18,4)) as avg_choke_size,
       lower(trim(cast(r.data_origin as varchar))) as data_origin
from {{ source('bronze','well_rate_daily') }} r
join {{ ref('stg_well_master') }} w using (well_id)
where cast(r.rate_date as date) >= w.actual_first_rate_date
qualify row_number() over (partition by r.well_id, r.rate_date order by r.ingest_ts desc, r.batch_id desc) = 1
