{{ config(materialized='external', location=silver_location('staging','stg_drillship_master'), format='parquet', options={'compression':'zstd'}) }}
select cast(drillship_id as varchar) as drillship_id, cast(name as varchar) as drillship_name,
       cast(build_year as integer) as build_year, cast(water_depth_rating_m as integer) as water_depth_rating_m,
       cast(contractor as varchar) as contractor
from {{ source('bronze','drillship_master') }}
qualify row_number() over (partition by drillship_id order by ingest_ts desc, batch_id desc) = 1
