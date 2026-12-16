{{ config(materialized='external', location=silver_location('staging','stg_field_opex'), format='parquet', options={'compression':'zstd'}) }}
select cast(field_id as varchar) as field_id, cast(month as date) as month,
       upper(trim(cast(cost_category as varchar))) as cost_category,
       cast(opex_usd as decimal(18,2)) as opex_usd
from {{ source('bronze','field_opex_monthly') }}
qualify row_number() over (partition by field_id, month, cost_category order by ingest_ts desc, batch_id desc) = 1
