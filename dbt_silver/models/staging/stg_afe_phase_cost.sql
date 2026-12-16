{{ config(materialized='external', location=silver_location('staging','stg_afe_phase_cost'), format='parquet', options={'compression':'zstd'}) }}
select cast(afe_id as varchar) as afe_id, cast(well_id as varchar) as well_id,
       upper(trim(cast(phase_code as varchar))) as phase_code,
       upper(trim(cast(cost_category as varchar))) as cost_category,
       cast(afe_amount_usd as decimal(18,2)) as afe_amount_usd,
       try_cast(planned_hours as decimal(12,2)) as planned_hours,
       try_cast(planned_rate_usd_hr as decimal(12,2)) as planned_rate_usd_hr
from {{ source('bronze','afe_phase_cost') }}
qualify row_number() over (partition by afe_id, phase_code, cost_category order by ingest_ts desc, batch_id desc) = 1
