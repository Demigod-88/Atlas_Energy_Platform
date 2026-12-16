{{ config(materialized='external', location=silver_location('staging','stg_npt_events'), format='parquet', options={'compression':'zstd'}) }}
select cast(npt_id as varchar) as npt_id, cast(well_id as varchar) as well_id,
       upper(trim(cast(phase_code as varchar))) as phase_code,
       cast(drillship_id as varchar) as drillship_id,
       cast(start_ts as timestamp) as start_ts_utc, cast(end_ts as timestamp) as end_ts_utc,
       cast(hours as decimal(12,2)) as hours, lower(trim(cast(cause_category as varchar))) as cause_category,
       cast(description as varchar) as description, try_cast(equipment_id as varchar) as equipment_id
from {{ source('bronze','npt_events') }}
qualify row_number() over (partition by npt_id order by ingest_ts desc, batch_id desc) = 1
