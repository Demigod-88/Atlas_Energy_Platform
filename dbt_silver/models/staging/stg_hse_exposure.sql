{{ config(materialized='external', location=silver_location('staging','stg_hse_exposure'), format='parquet', options={'compression':'zstd'}) }}
select cast(drillship_id as varchar) as drillship_id, cast(month as date) as month,
       cast(hours as decimal(14,2)) as exposure_hours
from {{ source('bronze','hse_exposure_hours') }}
qualify row_number() over (partition by drillship_id, month order by ingest_ts desc, batch_id desc) = 1
