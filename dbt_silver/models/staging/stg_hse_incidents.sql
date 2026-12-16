{{ config(materialized='external', location=silver_location('staging','stg_hse_incidents'), format='parquet', options={'compression':'zstd'}) }}
select cast(incident_id as varchar) as incident_id, cast(field_id as varchar) as field_id,
       try_cast(well_id as varchar) as well_id, cast(drillship_id as varchar) as drillship_id,
       try_cast(phase_code as varchar) as phase_code, cast(incident_date as date) as incident_date,
       lower(trim(cast(category as varchar))) as category, cast(severity as integer) as severity,
       cast(hours_lost as decimal(12,2)) as hours_lost, cast(recordable_flag as boolean) as recordable_flag
from {{ source('bronze','hse_incidents') }}
qualify row_number() over (partition by incident_id order by ingest_ts desc, batch_id desc) = 1
