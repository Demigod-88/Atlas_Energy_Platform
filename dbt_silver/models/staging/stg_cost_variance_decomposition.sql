{{ config(materialized='external', location=silver_location('staging','stg_cost_variance_decomposition'), format='parquet', options={'compression':'zstd'}) }}
select cast(well_id as varchar) as well_id, upper(trim(cast(phase_code as varchar))) as phase_code,
       upper(trim(cast(cost_category as varchar))) as cost_category,
       cast(actual_minus_afe_usd as decimal(18,2)) as actual_minus_afe_usd,
       cast(time_effect_usd as decimal(18,2)) as time_effect_usd,
       cast(rate_effect_usd as decimal(18,2)) as rate_effect_usd,
       cast(other_effect_usd as decimal(18,2)) as other_effect_usd
from {{ source('bronze','cost_variance_decomposition') }}
qualify row_number() over (partition by well_id, phase_code, cost_category order by ingest_ts desc, batch_id desc) = 1
