{{ config(materialized='external', location=silver_location('staging','stg_well_rig_assignment'), format='parquet', options={'compression':'zstd'}) }}
select cast(well_id as varchar) as well_id, cast(drillship_id as varchar) as drillship_id,
       cast(from_ts as timestamp) as from_ts_utc, cast(to_ts as timestamp) as to_ts_utc,
       lower(trim(cast(reason as varchar))) as reason
from {{ source('bronze','well_rig_assignment') }}
qualify row_number() over (partition by well_id, from_ts order by ingest_ts desc, batch_id desc) = 1
