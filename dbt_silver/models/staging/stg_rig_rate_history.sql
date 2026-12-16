{{ config(materialized='external', location=silver_location('staging','stg_rig_rate_history'), format='parquet', options={'compression':'zstd'}) }}
select cast(drillship_id as varchar) as drillship_id, cast(valid_from as date) as valid_from,
       cast(valid_to as date) as valid_to, cast(dayrate_usd as decimal(18,2)) as dayrate_usd
from {{ source('bronze','rig_rate_history') }}
qualify row_number() over (partition by drillship_id, valid_from order by ingest_ts desc, batch_id desc) = 1
